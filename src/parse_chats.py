"""e-ICON chat parser (reuses /workspace/eicon_chat/src/01_parse.py logic and its PRIVATE name tables).
Reads the user's attachment folder, detects team per file, dedupes identical files by md5,
writes pseudonymized messages to ../data and the private key to ../private (never share)."""
import sys, hashlib, re, html, unicodedata
from bs4 import BeautifulSoup
from pathlib import Path
sys.path.insert(0, "/workspace/eicon_chat/src")
from config import PEOPLE, STUDENT_ALIASES, DISPLAY_MERGE, OTHER_NAMES, CASE_SENSITIVE, SURNAMES, FLAG_TEAMS
ROOT = Path(__file__).resolve().parents[1]
RAW = Path("/home/box/agent-data/agents/ef343f0e-3bb1-4d0f-9ebb-fceb97793bae/attachments")
DATA, RES = ROOT / "private", ROOT / "private"
ATTACHED = """2261e7facb39852cbd1923b096ddda9facdf2dcf51ad3ae0e060ebaff635e13a.html 77c472f353eb7f3b44b40f6916a0e69095c6f11df9487e5d447f412b1671af4c.html
2d1a8797c0228bc2c7971df1ecf3d7eea4d8a958ac8c55754e9499e5880c117e.txt 64ac560c7f1e900208e64b4da624cf71b9b137d0c2c2faaf376fef2de744d34a.txt
538b7296719701d0ffd9c03ec0ee23b3891fac84a10a7ac7079417628f21804f.txt 540d96c60f7de580039b0df47d3934f4a0c9b5e1dc032dc6905ad77a5e6d98d9.txt
1e069f45c0e0ab69efb6639774d9022814305fc57dcb561414fdf99a79529f3d.txt b5083275bcdaebd752d4f124e9ff774e2144bd8fb33f41d9d624abd618ab1279.txt
d1870f872c2890b6148ba8b5fb20e0644429fffa81816fa63f725e4f04be5cbe.txt 31cc1066dcc8667a71ff1874484cb86628fc3d981df6b463297e1f5b17fc4833.txt
4a61ed15020f7c5b2c8986782de9d619ca262199dbe04e207a4aa96afa36d049.txt fb40a6337408c4eaaca5c2b2097f661aeb26646b3fe79b8199abe4eccf2f0e72.txt
15afbedfbac22c8bc6d75d9fcff0ff3ae96968775e293906f4b94063ea35a9ff.txt""".split()
def detect(p):
    head = p.read_text(encoding="utf-8", errors="ignore")[:3000]
    m = re.search(r"\b([HM]\d{1,2})\b", re.sub(r"<[^>]+>", " ", head))
    return m.group(1), ("telegram" if p.suffix == ".html" else "whatsapp")
FILES, seen, log = [], {}, []
for f in ATTACHED:
    p = RAW / f
    h = hashlib.md5(p.read_bytes()).hexdigest()
    team, plat = detect(p)
    if h in seen: log.append((f[:8], team, plat, "duplicate of " + seen[h])); continue
    seen[h] = f[:8]; FILES.append((f, team, plat)); log.append((f[:8], team, plat, "used"))
# also scan the whole folder for other exports with identical content (duplicates under other hashes)
for p in sorted(RAW.glob("*.txt")) + sorted(RAW.glob("*.html")):
    if p.name in ATTACHED: continue
    h = hashlib.md5(p.read_bytes()).hexdigest()
    if h in seen: log.append((p.name[:8], "-", "-", "same content as " + seen[h] + " (ignored)"))
import pandas as pd
pd.DataFrame(log, columns=["file", "team", "platform", "status"]).to_csv(ROOT / "results" / "file_dedup_log.csv", index=False)


WA_LINE = re.compile(r"^\u200e?\[(\d{1,2}/\d{1,2}/\d{2}), (\d{1,2}:\d{2}:\d{2})[\s\u202f\u00a0]?([AP]M)\] (.+?): (.*)$")
SYS_PAT = re.compile(r"(end-to-end encrypted|created (this )?group|created group|\badded\b|joined using|joined group|\bleft$|\bremoved\b|"
                     r"changed (the|this group|their)|changed to|security code|invite link|pinned a message|now an admin|"
                     r"invited|turned on|turned off)", re.I)
MEDIA_PAT = re.compile(r"(omitted|<attached: |^\u200e?(image|video|audio|sticker|GIF|document) omitted)", re.I)
DELETED_PAT = re.compile(r"(This message was deleted|You deleted this message|can't be displayed here|message was deleted)", re.I)

def clean_name(s):
    s = s.replace("\u202f", " ").replace("\u00a0", " ").replace("\u200e", "").strip()
    return s[2:].strip() if s.startswith("~ ") else s.lstrip("~").strip()

def parse_whatsapp(path, team):
    rows, cur = [], None
    title = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = WA_LINE.match(line)
        if m:
            if cur: rows.append(cur)
            d, t, ap, sender, msg = m.groups()
            ts = pd.to_datetime(f"{d} {t} {ap}", format="%m/%d/%y %I:%M:%S %p")
            sender = clean_name(sender)
            if title is None: title = sender  # first line is always the encryption notice from the chat title
            cur = dict(team=team, platform="whatsapp", timestamp=ts, display=sender, raw=msg, title=title)
        elif cur is not None:
            cur["raw"] += "\n" + line
    if cur: rows.append(cur)
    out = []
    for r in rows:
        raw = r["raw"]
        txt = re.sub(r"\s*\u200e?<This message was edited>", "", raw).strip()
        if r["display"] == r["title"]: kind = "system"
        elif DELETED_PAT.search(txt): kind = "deleted"
        elif raw.startswith("\u200e") and SYS_PAT.search(txt): kind = "system"
        elif MEDIA_PAT.search(txt): kind = "media"
        elif raw.startswith("\u200e"): kind = "system"
        else: kind = "text"
        if kind == "media":  # keep the file name (useful evidence, e.g. *.apk), drop the marker
            txt = re.sub(r"\u200e?<attached: [^>]*>", "", txt)
            txt = re.sub(r"\u200e?(image|video|audio|sticker|GIF|document|Contact card) omitted", "", txt, flags=re.I)
            txt = re.sub(r"•\s*\u200e?\d+ pages?", "", txt).replace("\u200e", "").strip()
        txt = txt.replace("\u200e", "")
        out.append(dict(team=r["team"], platform="whatsapp", timestamp=r["timestamp"], display=r["display"], text=txt, kind=kind))
    return out

def parse_telegram(path, team):
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "lxml")
    out, last = [], None
    for m in soup.select("div.history > div.message"):
        cls = m.get("class", [])
        if "service" in cls:
            t = m.get_text(" ", strip=True)
            if re.match(r"^\d{1,2} \w+ \d{4}$", t): continue  # date separator
            out.append(dict(team=team, platform="telegram", timestamp=pd.NaT, display="", text=t, kind="system")); continue
        body = m.select_one(":scope > .body")
        fn = body.select_one(":scope > .from_name")
        if fn:
            last = fn.get_text(" ", strip=True)
        ts = pd.to_datetime(body.select_one(".date.details")["title"][:19], format="%d.%m.%Y %H:%M:%S")  # UTC+09:00 = KST
        tdiv = body.select_one(":scope > .text")
        if tdiv is not None:
            for br in tdiv.find_all("br"): br.replace_with("\n")
            txt, kind = tdiv.get_text().strip(), "text"
        else:
            med = body.select_one(".media_wrap")
            txt = med.get_text(" ", strip=True) if med else ""
            kind = "media"
        out.append(dict(team=team, platform="telegram", timestamp=ts, display=last, text=txt, kind=kind))
    # service rows: inherit previous timestamp
    df = pd.DataFrame(out); df["timestamp"] = df["timestamp"].ffill().bfill()
    return df.to_dict("records")

# ------------------------------------------------------------------ load all
rows = []
for f, team, plat in FILES:
    rows += parse_whatsapp(RAW / f, team) if plat == "whatsapp" else parse_telegram(RAW / f, team)
df = pd.DataFrame(rows)
df["display"] = [DISPLAY_MERGE.get((t, d), d) for t, d in zip(df.team, df.display)]

# ------------------------------------------------------------------ roles & pseudonyms
disp2person = {}
role_of, mentor_id_of = {}, {}
for key, role, mid, disps, al, ev in PEOPLE:
    for d in disps: disp2person[d] = key
    role_of[key], mentor_id_of[key] = role, mid
df["person"] = [disp2person.get(d, d) for d in df.display]
df["role"] = [role_of.get(p, "student") if p else "system" for p in df.person]
df.loc[df.kind == "system", "role"] = "system"
unknown = df[(df.role == "student") & (df.kind != "system")]
known_students = {(t, s) for t, d in STUDENT_ALIASES.items() for s in d}
miss = {(t, p) for t, p in zip(unknown.team, unknown.person)} - known_students
if miss: print("WARNING: unmapped senders treated as students:", len(miss))

first_ts = df[df.kind != "system"].groupby(["team", "person"]).timestamp.min().reset_index().sort_values(["team", "timestamp"])
pseudo = {}
for team, g in first_ts.groupby("team"):
    s = t = 0
    for p in g.person:
        r = role_of.get(p, "student")
        if r == "student": s += 1; pseudo[(team, p)] = f"{team}_S{s}"
        elif r == "teacher": t += 1; pseudo[(team, p)] = f"{team}_T{t}"
        else: pseudo[(team, p)] = mentor_id_of[p]
df["sender"] = [pseudo.get((t, p), "SYSTEM") if k != "system" else "SYSTEM" for t, p, k in zip(df.team, df.person, df.kind)]
df["is_mentor"] = df.role.str.startswith("mentor")

# ------------------------------------------------------------------ name scrubbing
def alias_table(team):
    tab = []
    for key, role, mid, disps, al, ev in PEOPLE:
        ps = pseudo.get((team, key), mid or "[ADULT]")
        for a in disps + al: tab.append((a, ps))
    for disp, al in STUDENT_ALIASES.get(team, {}).items():
        ps = pseudo.get((team, disp), "[STUDENT]")
        for a in [disp] + al: tab.append((a, ps))
        # name parts of multi-word latin names
        for part in re.split(r"[\s().]+", disp):
            if len(part) >= 4 and re.match(r"^[A-Za-z]+$", part): tab.append((part, ps))
    # other teams' students (cross-team mentions) -> [STUDENT]
    for t2, d in STUDENT_ALIASES.items():
        if t2 == team: continue
        for disp, al in d.items():
            for a in [disp] + al: tab.append((a, "[STUDENT]"))
    for a in OTHER_NAMES: tab.append((a, "[NAME]"))
    seen, out = set(), []
    for a, ps in sorted(tab, key=lambda x: -len(x[0])):
        if a in seen or len(a) < 2 or a == ".": continue
        seen.add(a); out.append((a, ps))
    return out

TABLES = {t: alias_table(t) for t in df.team.unique()}
def scrub(text, team):
    if not isinstance(text, str) or not text: return text
    text = re.sub(r"https?://\S+|www\.\S+|\b\S+\.(?:com|net|org|io|so|gg|me)/\S*", lambda m: "[URL:" + re.sub(r"^https?://", "", m.group(0)).split("/")[0] + "]", text)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", text)
    text = re.sub(r"@\u2068?\d{6,}\u2069?", "@[MENTION] ", text)
    text = re.sub(r"\+?\d[\d\s-]{8,}\d", "[PHONE]", text)
    for a, ps in TABLES[team]:
        if re.search(r"[\uac00-\ud7a3]", a) and not re.search(r"[A-Za-z]", a):
            text = text.replace(a, ps)
        else:
            flags = 0 if a in CASE_SENSITIVE else re.I
            text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(a) + r"(?![A-Za-z0-9])", ps, text, flags=flags)
    tok = r"(?:[A-Z]{1,3}\d{0,2}_[ST]\d|LM0\d|TM0\d|\[NAME\]|\[STUDENT\]|\[ADULT\])"
    text = re.sub(r"(" + tok + r")[ ,]+(?:" + SURNAMES + r")\b", r"\1", text)
    text = re.sub(r"\b(?:" + SURNAMES + r")[ ,]+(" + tok + r")", r"\1", text)
    text = re.sub(r"\b(Mr|Ms|Mrs|Miss|Prof|Professor)\.? (?:" + SURNAMES + r"|[A-Z][a-z]+)\b", r"\1 [NAME]", text)
    return text
df["text"] = [scrub(x, t) for x, t in zip(df.text, df.team)]

# ------------------------------------------------------------------ H6 cross-platform de-dup
def norm(s): return re.sub(r"\W+", "", str(s).lower())[:200]
df = df.sort_values(["team", "timestamp"]).reset_index(drop=True)
df["dup_of_other_platform"] = False
for team in df.team.unique():
    g = df[(df.team == team) & (df.kind == "text")]
    if g.platform.nunique() < 2: continue
    wa, tg = g[g.platform == "whatsapp"], g[g.platform == "telegram"]
    for i, r in tg.iterrows():
        cand = wa[(wa.person == r.person) & ((wa.timestamp - r.timestamp).abs() <= pd.Timedelta("3min"))]
        if any(norm(c) == norm(r.text) for c in cand.text): df.loc[i, "dup_of_other_platform"] = True
print("cross-platform duplicates removed:", int(df.dup_of_other_platform.sum()))
df = df[~df.dup_of_other_platform]

# ------------------------------------------------------------------ language & tokens
def lang(s):
    ko = len(re.findall(r"[\uac00-\ud7a3]", s)); en = len(re.findall(r"[A-Za-z]", s)); ru = len(re.findall(r"[\u0400-\u04FF]", s))
    tot = ko + en + ru
    if tot == 0: return "none"
    if ru / tot > .5: return "other"
    if ko / tot > .8: return "ko"
    if en / tot > .8: return "en"
    return "mixed"
def toks(s): return re.findall(r"[\uac00-\ud7a3]+|[A-Za-z']+|[\u0400-\u04FF]+|\d+", s or "")
df["lang"] = [lang(s) if k == "text" else "" for s, k in zip(df.text.fillna(""), df.kind)]
df["n_tokens"] = [len(toks(s)) if k == "text" else 0 for s, k in zip(df.text.fillna(""), df.kind)]
# bilingual posts (mentors often post EN + KO in one message)
df["n_ko_chars"] = df.text.fillna("").str.count(r"[\uac00-\ud7a3]")
df["n_en_chars"] = df.text.fillna("").str.count(r"[A-Za-z]")
df["is_system"] = df.kind == "system"
df["flag_team"] = df.team.map(FLAG_TEAMS).fillna("")
df["msg_id"] = range(len(df))
cols = ["msg_id", "team", "platform", "timestamp", "sender", "role", "is_mentor", "kind", "is_system", "text", "lang", "n_tokens", "n_ko_chars", "n_en_chars", "flag_team"]
df[cols].to_csv(DATA / "messages_all.csv", index=False)
clean = df[(df.kind == "text") & (df.text.str.strip() != "")][cols].reset_index(drop=True)
clean.to_csv(DATA / "messages.csv", index=False); clean.to_parquet(DATA / "messages.parquet", index=False)
# private key (do NOT share): pseudonym <-> display name
key = pd.DataFrame([(t, p, ps, role_of.get(p, "student")) for (t, p), ps in pseudo.items()], columns=["team", "person_display", "pseudonym", "role"])
key.to_csv(DATA / "PRIVATE_pseudonym_key.csv", index=False)
# role guesses for confirmation (pseudonymized)
# evidence strings mention real names -> scrub every known alias before writing (same rule as the notebook)
_ALL = sorted({(x, mid_ or "[ADULT]") for k_, r_, mid_, ds_, al_, e_ in PEOPLE for x in ds_ + al_ if len(x) > 1} |
              {(x, "[STUDENT]") for d_ in STUDENT_ALIASES.values() for disp_, al_ in d_.items() for x in [disp_] + al_ if len(x) > 1} |
              {(x, "[NAME]") for x in OTHER_NAMES if len(x) > 1}, key=lambda x: -len(x[0]))
def _scrub_ev(s):
    for x, ps in _ALL:
        s = s.replace(x, ps) if not re.search(r"[A-Za-z]", x) else re.sub(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])", ps, s)
    return s
def _rid(mid, ev):
    if mid: return mid
    mt = re.search(r"\(H\d+", ev); return f"teacher ({mt.group(0)[1:]})" if mt else "teacher"
rg = [(_rid(mid, ev), role, _scrub_ev(ev)) for key_, role, mid, d, a, ev in PEOPLE]

print(clean.groupby(["team", "platform"]).size())
print("kinds:", df.kind.value_counts().to_dict())

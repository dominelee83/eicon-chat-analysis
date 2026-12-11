# 비공개 원천(private/messages.parquet)에서 가명 자료 data/eicon_messages_pseudo.csv를 만들고 실명 문자열이 없는지 검사한다.
# 노트북은 이 CSV만 읽는다. 이 스크립트만 비공개 이름표(이전 e-ICON 작업의 config)를 읽는다.
import re, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
m = pd.read_parquet(ROOT / "private" / "messages.parquet").rename(columns={"sender": "speaker", "text": "message"})
m["role"] = m.role.replace({"mentor_lang": "mentor", "mentor_tech": "mentor", "staff": "mentor"})
m = m[["team", "platform", "timestamp", "speaker", "role", "message", "lang", "n_tokens"]].sort_values(["team", "timestamp"])
sys.path.insert(0, "/workspace/eicon_chat/src"); from config import PEOPLE, STUDENT_ALIASES, OTHER_NAMES
names = {x for _, _, _, d, a, _ in PEOPLE for x in d + a} | {x for d in STUDENT_ALIASES.values() for k, v in d.items() for x in [k] + v} | set(OTHER_NAMES)
names = {n for n in names if len(n) >= 4}
# 이전 가명화는 대소문자를 구분해 소문자로 쓴 이름 몇 개가 남았음 -> 대소문자 무시하고 [NAME]으로 한 번 더 치환
pat = re.compile(r"(?<![A-Za-z가-힣])(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")(?![A-Za-z가-힣])", re.I)
m["message"] = m.message.map(lambda t: pat.sub("[NAME]", t))
out = ROOT / "data" / "eicon_messages_pseudo.csv"; m.to_csv(out, index=False)
print(len(m), "messages ->", out)
def hits(text): return sum(bool(re.search(r"(?<![A-Za-z가-힣])" + re.escape(n) + r"(?![A-Za-z가-힣])", text, flags=re.I)) for n in names)
files = [out] + sorted((ROOT / "results").glob("*.csv")) + [ROOT / "data" / "eicon_messages_clean.csv"] + [ROOT / "분석_설명자료.md"] 
tot = 0
for f in files:
    if f.exists(): h = hits(f.read_text(encoding="utf-8", errors="ignore")); tot += h; print(f"{f.relative_to(ROOT)}: {h}")
print("name strings checked:", len(names), "| total hits:", tot)

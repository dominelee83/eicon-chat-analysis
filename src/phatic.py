"""Rule-based greeting / phatic filter (transparent regex lexicon; no model, no network).

Applied at MESSAGE level, before the 5-minute unit merge. Works line by line:
  * a phrase from the lexicon is removed when it stands at the START or END of a line (with trailing addressee words such as
    'everyone', 'guys', 'team', a pseudonym code, [NAME]/[MENTION], and trailing punctuation/emoji), repeatedly until nothing more matches;
  * a line that consists only of lexicon phrases disappears;
  * a message with no content left after stripping is REMOVED; a message with content left is KEPT in stripped form;
  * a message the lexicon never matches is kept unchanged (URL-only, mention-only, numbers... are never phatic).
Variants
  F1 'greetings only' : hello/hi/hey, good morning/afternoon/evening/night, welcome..., bye/see you, nice to meet you, how are you, ...
  F2 'greetings + phatic/backchannel' : F1 + thanks, ok/yes/sure/noted/got it, congrats/good luck, sorry, laughter/emoticons,
     interjections (oh/ah/hmm), emoji- or punctuation-only lines, and stand-alone evaluations (good/great/perfect/...).
Languages: English (also what DeepL produced), Korean, a few Russian / Indonesian / Spanish / French / Turkish forms.
"""
import re
FL = re.I
# ---- addressee words that may follow a phrase ('Hi everyone', 'thanks guys', 'hello LM02')
_ADDR_W = (r"(?:team\s+gaia|everyone|everybody|all\s+of\s+you|all|guys|guy|team|teams|friends|folks|there|y'?all|mentors?|teachers?|sir|madam|ma'?am|miss|coach|"
           r"students?|members?|participants?|dear|\[name\]|@?\[mention\]|(?:lm|tm)\d{2}|h\d+_[st]\d+|m5_s\d+|"
           r"여러분|멘토님|선생님|팀원분들|팀원들|모두들?|학생분들|참가자분들|всем)")
ADDR = rf"(?:\s*[,.]?\s*{_ADDR_W}(?!\w))*"
# ---- F1: greetings
GREET = [
    r"(?:hello+|hell?o+|helo+|hi+|hii+|hey+|hiya|howdy|greetings|salam|assalam\w*)",
    r"good\s*(?:morning|afternoon|evening|night|day)",
    r"(?:morning|evening|afternoon)(?=\s*[,!.]|\s+(?:everyone|all|guys|team)\b|\s*$)",
    r"how\s+are\s+(?:you|u)(?:\s+(?:all|guys|doing|today|everyone))*\s*\??",
    r"how(?:'s|\s+is)\s+(?:it\s+going(?!\s+for\b)|everyone|everything|your\s+day)\s*\??",
    r"how\s+have\s+you\s+been\s*\??",
    r"(?:i\s+)?hope\s+(?:you(?:'re|\s+are|\s+all\s+are|\s+guys\s+are)?|everyone(?:\s+is)?|all(?:\s+of\s+you)?(?:\s+are)?)\s*(?:all\s+)?(?:doing\s+)?(?:well|good|great|fine|ok(?:ay)?)(?:\s+(?:today|and\s+healthy|and\s+safe))?",
    r"(?:it(?:'s|\s+is)\s+)?(?:a\s+)?(?:nice|good|great|lovely|pleased|glad|happy|pleasure)\s+to\s+(?:meet|see)\s+(?:you|u|y'?all)(?:\s+(?:all|guys|everyone|too|here|again|today))*",
    r"(?:happy|merry)\s+(?:new\s+year|birthday|holidays?|christmas|chuseok|weekend|friday)",
    r"dear(?:\s+(?:everyone|all|team|mentors?|teachers?|students?|participants?|\[name\]|(?:lm|tm)\d{2}))+",
    r"(?:good\s*)?bye+(?:\s*bye+)?|goodbye",
    r"see\s+(?:you|ya)(?!(?:\s+(?:all|guys|everyone))?\s+(?:at|in|by|on|after|before|around|during|from)\b)(?:\s+(?:all|guys|everyone))?(?:\s+(?:soon|later|tomorrow|then|there|again|next\s+(?:time|week)))?",
    r"talk\s+to\s+you\s+(?:soon|later|tomorrow)",
    r"take\s+care",
    r"have\s+a\s+(?:good|nice|great|wonderful|lovely|safe|happy|blessed)\s+(?:day|night|weekend|evening|one|trip|flight|sleep|rest|week|time)(?:\s+(?:ahead|everyone|all|guys))?",
    r"sleep\s+well|sweet\s+dreams|enjoy\s+your\s+(?:day|weekend|evening|meal|lunch|dinner|rest)|bon\s+app[eé]tit",
    # Korean
    r"안녕(?:하세요|하세여|하세용|하십니까|하셨어요|하신가요)?",
    r"반갑(?:습니다|워요|네요|습니당)",
    r"좋은\s*(?:아침|하루|밤|저녁|주말)\s*(?:입니다|이에요|되세요|보내세요|되십시오)?",
    r"잘\s*부탁\s*(?:드립니다|드려요|드립니당|해요|합니다)",
    r"처음\s*뵙겠습니다",
    r"안녕히\s*(?:계세요|가세요|주무세요)|또\s*(?:봬요|뵙겠습니다|만나요)|다음에\s*(?:봬요|뵙겠습니다)|편히\s*쉬세요|푹\s*쉬세요|잘\s*지내(?:세요|셨어요|시죠)",
    # Russian / other
    r"привет(?:ствую)?|здравствуй(?:те)?|добрый\s+(?:день|вечер)|доброе\s+утро|доброй\s+ночи|пока|до\s+свидания",
    r"halo|selamat\s+(?:pagi|siang|sore|malam)|hola|bonjour|namaste|merhaba|ciao|hallo|buenos\s+d[ií]as",
]
# greeting formulas that run to the end of the sentence; only recognised at the START of a line
LEAD_ONLY = [r"welcome\b[^.!?\n]*", r"환영(?:합니다|해요|합니당)[^.!?\n]*"]
# ---- F2: thanks, acknowledgements, congratulations, apologies, laughter, interjections
_TEMPER = r"(?:(?!\s+(?:and|but|so|we|i|i'll|please|can|could|will)\b)(?:[^.!?\n,;]|\.(?=\w)|(?<=[ap]\.m)\.)){0,60}(?=\s*(?:[.!?,;]|$))"
THANKS = [
    rf"thank(?:s|\s*you|\s*u)?(?:\s+(?:so|very|a)\s+(?:much|lot|many))?(?:\s+(?:all|guys|everyone|again|too|sir|ma'?am|in\s+advance))*(?:\s+for{_TEMPER}|(?!\s+for\b))",
    r"thx|thnx|thanx|tysm|ty|many\s+thanks|much\s+appreciated|(?:i\s+)?(?:really\s+)?appreciate\s+(?:it|that)|cheers",
    r"감사(?:합니다|해요|드립니다|드려요|합니당|해용|함다)?|고맙(?:습니다|워요|다|습니당)|고마워(?:요)?|ㄳ|수고(?:하셨(?:습니다|어요)|하세요|많으셨습니다|하십니다|했어요)|고생(?:하셨(?:습니다|어요)|많으셨(?:습니다|어요))",
    r"спасибо(?:\s+большое)?|благодарю|terima\s+kasih|makasih|gracias|merci|danke",
]
ACK = [
    r"ok+(?:ay+|ey+|i+e*|ie)?|okk+|oki+|okie|okey+|kk+|alright|all\s+right|aight",
    r"sure(?:\s+thing)?|of\s+course|yes+(?:\s+(?:sir|ma'?am))?|yeah+|yea+|yep+|yup+|yap|uh-?huh",
    r"roger(?:\s+that)?|noted|well\s+noted|duly\s+noted|got\s+it|i\s+got\s+it|gotcha|understood|i\s+understand|i\s+see|copy(?:\s+that)?|will\s+do",
    r"sounds\s+(?:good|great|fine|perfect)|no\s+problem|no\s+worries|not\s+a\s+problem|np|no\s+prob",
    r"that(?:'s|\s+is|s)\s+(?:ok(?:ay)?|fine|alright|great|good)|it(?:'s|\s+is)\s+(?:ok(?:ay)?|fine|alright)|you(?:'re|\s+are)\s+welcome|my\s+pleasure",
    r"넵+|네+|넹+|예+|옙|넴|ㅇㅋ|ㅇㅇ|오키|오케이|알겠(?:습니다|어요|습니당|어용|음)|확인(?:했습니다|했어요|하였습니다|했습니당)|이해(?:했습니다|했어요)|좋아요|좋습니다",
    r"да|ага|хорошо|ладно|окей|ок|ясно|понятно|oke(?:y)?|siap",
]
CONGRATS = [
    rf"(?:congrat(?:s|ulations?)|congratz)(?:\s+(?:everyone|all|guys|team|to|on|for){_TEMPER})?|well\s+done|(?:great|good|nice|awesome|excellent|amazing|fantastic|wonderful)\s+(?:job|work|effort)(?:\s+(?:everyone|all|guys|team))*(?:\s+(?:on|for){_TEMPER})?",
    r"good\s+luck|best\s+of\s+luck|best\s+wishes|all\s+the\s+best|fighting|hwaiting|화이팅|파이팅|축하(?:합니다|해요|드립니다|해용|드려요)|поздравляю|удачи",
]
APOL = [
    r"(?:(?:i(?:'m|\s+am)|we(?:'re|\s+are)|so|very|really|terribly|extremely)\s+)*sorry(?:\s+(?:about\s+that|guys|everyone|all|again|sir|ma'?am))*(?:\s+for\s+(?:the\s+|my\s+)?(?:late|delay\w*|inconvenience|confusion|mistake|trouble)(?:\s+(?:reply|response|answer|message|replying|responding))?)?",
    r"(?:i\s+)?apologi[sz]e(?:\s+for\s+(?:the\s+|my\s+)?(?:late|delay\w*|inconvenience|confusion|mistake)(?:\s+(?:reply|response|answer|message))?)?|apologies|excuse\s+me|pardon",
    r"죄송(?:합니다|해요|해용|합니당)|미안(?:해요|합니다|해|해용)|извините|простите|maaf",
]
LAUGH = [r"ha(?:ha)+h?|haa+h*|he(?:he)+h?|hehe+|lol+|lmao|rofl|xd+|ㅋ+|ㅎ+|ㅠ+|ㅜ+|ㅡㅡ",
         r"[:;]-?[)dDpP(]|\^\^|\^_\^|t_t|;_;|<3"]
INTERJ = [r"oh+|ah+|aha+|ahh+|oho+|hmm+|um+|uh+|wow|oops|yay|yippee"]
# stand-alone only (the whole line must consist of one of these)
ALONE = (r"(?:good|great|nice|perfect|awesome|cool|excellent|wonderful|amazing|lovely|brilliant|fantastic|super|right|fine|exactly|true|agreed|same|"
         r"me\s+too|likewise|indeed|really|okay\s+then|nice\s+one|good\s+one)")
CATS = {"greeting": GREET, "lead_greeting": LEAD_ONLY, "thanks": THANKS, "ack": ACK, "congrats": CONGRATS, "apology": APOL, "laughter": LAUGH, "interjection": INTERJ}
F2_CATS = ["thanks", "ack", "congrats", "apology", "laughter", "interjection"]
_PUNC = r"[^\w\s\[\]@]"
_MENT = r"((?:\s*@?\[mention\]\s*)*)"

def _core(patterns): return "(?:" + "|".join(f"(?:{p})" for p in patterns) + ")"

class Filter:
    def __init__(self, variant):
        assert variant in ("f1", "f2"); self.variant = variant
        cats = ["greeting"] + (F2_CATS if variant == "f2" else [])
        self.cats = cats
        self.cat_re = {}
        for c in cats + ["lead_greeting"]:
            core = _core(CATS[c])
            la = r"(?=\s*(?:[^\w\s\[\]@]|$|(?:thanks?|thank|thx|ty|yes|ok|okay|sure|noted|good|great|nice|perfect|sorry)\b))" if c not in ("greeting", "lead_greeting", "laughter") else ""   # 인사말·웃음 외에는 뒤에 문장부호/줄 끝이 있어야 제거
            lead = re.compile(rf"^{_MENT}[^\w\[@]*(?<!\w){core}(?!\w){ADDR}{la}(?:{_PUNC}|\s)*", FL)
            if c == "lead_greeting": trail = None
            elif c == "laughter": trail = re.compile(rf"[\s,;:\-–—]*(?<!\w){core}(?!\w){ADDR}(?:{_PUNC}|\s)*$", FL)
            else: trail = re.compile(rf"(?:(?<=[^\w\s])|^)\s*(?<!\w){core}(?!\w){ADDR}(?:{_PUNC}|\s)*$", FL)   # 줄 끝 표현은 앞에 문장부호가 있을 때만
            self.cat_re[c] = (lead, trail)
        self.alone = re.compile(rf"^[^\w\[@]*{ALONE}(?!\w)(?:{_PUNC}|\s)*$", FL)
        self.nolex = re.compile(r"^(?:[^\w\[@]|\s)*$")      # emoji / punctuation only
        self.ph = re.compile(r"@?\[(?:mention|name)\]|\b(?:LM|TM)\d{2}\b|\b(?:H\d+|M5)_[ST]\d+\b", FL)

    def has_content(self, s):
        return bool(re.search(r"\w", self.ph.sub(" ", s)))

    def strip_line(self, line, whole=True):
        hits, cur = [], line
        for _ in range(10):
            changed = False
            for c in self.cats + ["lead_greeting"]:
                lead, trail = self.cat_re[c]
                new = lead.sub(lambda m: m.group(1), cur, count=1)
                if new != cur: hits.append(c); cur, changed = new.lstrip(" ,;:-–—"), True; continue
                if trail is not None:
                    new = trail.sub("", cur, count=1)
                    if new != cur: hits.append(c); cur, changed = new.rstrip(" ,;:-–—"), True
            if self.variant == "f2" and whole and cur.strip() and self.alone.match(cur): hits.append("ack"); cur, changed = "", True
            if not changed: break
        if hits and not self.has_content(cur): cur = ""            # only addressee words / emoji / punctuation left
        return cur, hits

    def apply(self, text):
        """-> (new_text, status, categories); status: kept | stripped | removed"""
        text = "" if text is None else str(text)
        out, cats = [], []
        for ln in text.split("\n"):
            if not ln.strip(): out.append(ln); continue
            new, h = self.strip_line(ln, whole=sum(1 for x in text.split("\n") if x.strip()) == 1); cats += h
            if new.strip(): out.append(new)
        new_text = "\n".join(out).strip("\n").strip()
        if not cats:
            if self.variant == "f2" and text.strip() and self.nolex.match(text): return "", "removed", ["emoji_punct"]   # 메시지 전체가 이모지·문장부호뿐일 때만
            return text, "kept", []
        if not self.has_content(new_text) and not re.search(r"\[URL", new_text, FL): return "", "removed", sorted(set(cats))
        return new_text, ("stripped" if new_text != text else "kept"), sorted(set(cats))

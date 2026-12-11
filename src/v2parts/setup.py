# %%
import re, itertools, warnings, os, hashlib
from pathlib import Path
from collections import Counter
import numpy as np, pandas as pd, matplotlib.pyplot as plt, networkx as nx
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
warnings.filterwarnings("ignore")
ROOT = Path.cwd()                                         # 이 노트북이 있는 폴더(eicon_analysis)에서 실행
FIG, RES, DATA = ROOT / "figures", ROOT / "results", ROOT / "data"
CACHE = DATA / "emb_cache"                                # 임베딩 캐시(선택). 없으면 다시 계산
for d in (FIG, RES, CACHE): d.mkdir(exist_ok=True)
plt.rcParams["figure.dpi"] = 100
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]  # 토픽 단어에 한글이 섞여 있어 한글 글꼴 지정
plt.rcParams["axes.unicode_minus"] = False
RNG = np.random.default_rng(42)
def save(name):
    plt.tight_layout(); plt.savefig(FIG / f"{name}.png", dpi=130); plt.show()

H = [f"H{i}" for i in range(1, 11)]
TEAMS = H + ["M5"]
# 공식 수상 결과 (2026-12-11 접속 확인)
#  - 고등부 수상 목록: https://e-icon.or.kr/ko/15회-대회/ (고등부 수상팀 목록 이미지)
#  - 본선 팀 코드 공지: https://e-icon.or.kr/en/공지사항-old/?mod=document&uid=572
FINAL = {"H4": 1, "H3": 1, "H10": 1, "H2": 1}           # 고등부 결선 4팀
AWARD = {"H4": 3, "H3": 2, "H10": 1, "H2": 1}           # 1등=3, 2등=2, 3등=1, 그 외 0
PHASES = ["P0", "P1", "P2", "P3", "P4", "P5"]
BOUNDS = pd.to_datetime(["2025-07-07", "2025-07-14", "2025-07-21", "2025-08-04", "2025-08-08"])
CUTOFF = pd.Timestamp("2025-08-08 12:00")                # 결선 발표 공지 이전 (RQ3 비교에 사용)
PASTE_MAX = 1000                                          # 1,000토큰 이상 발화 단위 = 붙여넣은 로그로 보고 주분석에서 제외
MIN_Z = 5                                                 # 기준선 z를 계산할 단계 셀의 최소 발화 단위 수
N_PERM = 200                                              # 기준선 순열 횟수
def phase6(ts): return PHASES[int(np.searchsorted(BOUNDS, ts, side="right"))]
def phase_io(ts):
    d = ts.normalize()
    if d < pd.Timestamp("2025-07-07"): return "pre"
    if d <= pd.Timestamp("2025-08-01"): return "online"
    if d < pd.Timestamp("2025-08-04"): return "gap"
    if d <= pd.Timestamp("2025-08-08"): return "offline"
    return "post"
def style(team):  # 결선팀 = 실선, 비결선팀 = 점선 (색은 기본 색 순환)
    return "-" if FINAL.get(team) else ":"

# %% [markdown]
# ## 1. 자료 정리
# - 입력: 가명 처리된 메시지 파일 `data/eicon_messages_pseudo.csv` 하나만 읽습니다 (상대 경로). 실명은 없습니다.
#   - 이 파일은 원본 WhatsApp `.txt` 11개와 Telegram `.html` 2개를 파싱·가명화해 만든 것입니다 (`src/parse_chats.py` → `src/make_pseudo_data.py`, 비공개 이름표가 필요하므로 이 노트북 밖에서 한 번만 실행).
#   - 같은 내용의 파일이 다른 해시 이름으로 여러 번 들어 있어 md5로 중복을 제거했습니다 (`results/file_dedup_log.csv`).
#   - 412바이트 파일(64ac…)은 **내용이 없는 H2 WhatsApp 내보내기**(방 개설 안내 3줄)입니다. H2의 실제 대화는 Telegram에 있습니다.
#   - 시스템 메시지·미디어·삭제 메시지는 뺐고, 본문 안의 이름·URL·이메일·전화번호는 가명이나 자리표시(`[NAME]`, `[URL:도메인]`, `[MENTION]`)로 바꿨습니다.
# - 시간 구분: 연구계획서의 6단계(P0–P5)와 온라인/오프라인 구분(pre, online 7/7–8/1, gap 8/2–3, offline 8/4–8/8, post).
# - **역할 미확정 1명**: H1의 다섯 번째 참여자(`H1_S5`)는 학생인지 교사인지 자료만으로 정할 수 없습니다. 주분석은 학생으로 두고, §9-3에서 교사로 둔 결과를 함께 보고합니다.

# %%
print(pd.read_csv(RES / "file_dedup_log.csv").to_string(index=False))
raw = pd.read_csv(DATA / "eicon_messages_pseudo.csv", parse_dates=["timestamp"])
def prep(m, h1s5_role="student"):
    m = m.copy()
    m.loc[m.speaker == "H1_S5", "role"] = h1s5_role
    m["league"] = np.where(m.team == "M5", "Middle", "High")
    m["finalist"] = m.team.map(FINAL).fillna(0).astype(int)
    m["award_level"] = m.team.map(AWARD).fillna(0).astype(int)
    m["phase6"] = m.timestamp.map(phase6); m["phase"] = m.timestamp.map(phase_io)
    m["week"] = ((m.timestamp - pd.Timestamp("2025-07-07")).dt.days // 7 + 1).clip(0, 6)
    m["date"] = m.timestamp.dt.normalize()
    m["link_only"] = m.message.str.fullmatch(r"\s*((\[URL:[^\]]*\]|@?\[MENTION\])\s*)+")
    return m.sort_values(["team", "timestamp"]).reset_index(drop=True)
msg = prep(raw)
cols = ["team", "league", "platform", "timestamp", "date", "week", "phase", "phase6", "speaker", "role", "message", "lang", "n_tokens", "finalist", "award_level"]
msg[cols].to_csv(DATA / "eicon_messages_clean.csv", index=False)
print(len(msg), "messages;", msg.speaker.nunique(), "speakers; link-only (URL/mention only):", int(msg.link_only.sum()))
print(msg.groupby(["team"]).agg(messages=("message", "size"), speakers=("speaker", "nunique"), first=("date", "min"), last=("date", "max")).to_string())
print(pd.crosstab(msg.team, msg.role))

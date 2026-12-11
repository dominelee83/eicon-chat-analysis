# %% [markdown]
# # e-ICON 팀 채팅 통시적 임베딩·수렴 분석
# 연구계획서 「국제 학생 앱 개발 대회 팀 채팅의 통시적 문장 임베딩 분석」의 분석 절차를 그대로 따라가는 노트북입니다.
#
# | 연구 문제 | 이 노트북의 절 |
# |---|---|
# | RQ1 단계별 담화의 의미 변화 | §4 임베딩 지도, §5 단계 drift·궤적·토픽 |
# | RQ2 학생–멘토 관계 | §3 참여(멘토 비중), §6 학생–멘토 의미 거리 |
# | RQ3 결선 진출 팀 vs 비진출 팀 | §3 참여 균형, §3-B 화자 네트워크, §7 수렴·정렬·담화 다양성, §8 비교 검정 |
# | RQ4 지표의 타당도·강건성 | §9 영 기준선, 길이 통제, 민감도, 휴리스틱 코딩 |
#
# - 그래프는 matplotlib 기본 설정만 씁니다. 그래프 안의 글자는 글꼴 문제를 피하려고 영어로 적었습니다.
# - 모든 화자는 가명(`H3_S1` = H3팀 학생 1, `LM01`·`TM01` = 언어·기술 멘토, `H4_T1` = 학교 지도교사)으로만 나옵니다.
# - 팀이 10개(고등부)뿐이므로 모든 검정은 **탐색적**입니다. p값보다 효과크기와 그림을 먼저 봐 주세요.
# - **v2 (2026-12-11)**: 단독 실행(상대 경로, 가명 자료 파일 하나만 읽음), 팀 비교를 기준선 z로, 멘토 그룹 블록 순열 p 병기, 사전 지정 주지표 5개, 붙여넣은 로그 제외·링크 전용 메시지·H1_S5 역할 민감도를 반영했습니다. `eicon_analysis` 폴더에서 실행하세요.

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

# %% [markdown]
# ### 1-B. 발화 단위 만들기
# - 계획서대로 **같은 화자가 5분 안에 연달아 보낸 메시지를 하나의 발화 단위**로 합칩니다.
# - **붙여넣은 로그**: 1,000토큰 이상인 단위는 대화가 아니라 다른 문서·로그를 붙여넣은 것이므로 주분석에서 뺍니다. 포함한 결과는 §9-3 민감도에 있습니다.

# %%
def make_units(m, minutes=5):
    m = m.sort_values(["team", "timestamp"]).copy()
    new = (m.speaker != m.speaker.shift()) | (m.team != m.team.shift()) | (m.timestamp.diff() > pd.Timedelta(minutes=minutes))
    m["uid"] = new.cumsum()
    u = m.groupby("uid").agg(team=("team", "first"), speaker=("speaker", "first"), role=("role", "first"),
                             timestamp=("timestamp", "first"), text=("message", "\n".join), n_tokens=("n_tokens", "sum"),
                             n_msgs=("message", "size"), lang=("lang", "first"))
    u["phase6"] = u.timestamp.map(phase6); u["phase"] = u.timestamp.map(phase_io)
    u["week"] = ((u.timestamp - pd.Timestamp("2025-07-07")).dt.days // 7 + 1).clip(0, 6)
    u["finalist"] = u.team.map(FINAL).fillna(0).astype(int)
    return u.reset_index(drop=True)
units_all = make_units(msg)
pasted = units_all[units_all.n_tokens >= PASTE_MAX]
print("pasted-log units (>= %d tokens):" % PASTE_MAX, len(pasted), pasted.groupby(["team", "role"]).size().to_dict())
units = units_all[units_all.n_tokens < PASTE_MAX].reset_index(drop=True)
print(len(msg), "messages ->", len(units_all), "units ->", len(units), "units after removing pasted logs")
print(units.groupby(["team", "role"]).size().unstack(fill_value=0))

# %% [markdown]
# ### 1-C. 기준선 z·소표본 보정 함수 (v2에서 추가)
# - **drift z, 두 가지 기준선** (팀×인접 단계 셀, 양쪽 단계 모두 5단위 이상)
#   - (a) **팀 전체 섞기**: 그 팀의 모든 발화에 단계 레이블을 섞은 뒤 같은 전이의 거리를 다시 잽니다.
#   - (b) **인접 두 단계 풀링**: 두 단계의 발화만 모아 섞어 다시 나눕니다 (v1에서 쓴 기준선).
#   - z = (관측 − 순열 평균) / 순열 표준편차, 순열 200회.
# - **수렴 z**: 팀×단계 셀 안에서 학생 화자 레이블을 섞은 분포 대비 z (그 단계에 3단위 이상 말한 학생 2명 이상).
# - **소표본 보정 Gini**: 관측 Gini − "그 발화 수를 학생들이 완전히 똑같은 확률로 나눠 말했을 때의 기대 Gini". 발화가 적으면 균등 참여여도 Gini가 커지는 편향을 뺍니다.

# %%
def centroid(v):
    c = v.mean(0); return c / np.linalg.norm(c)
def cosd(a, b): return 1 - float(a @ b)
def gini(x):
    x = np.sort(np.asarray(x, float))
    if len(x) < 2 or x.sum() == 0: return np.nan
    n = len(x); return (2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum())
_EXP = {}
def gini_expected(n, k, n_sim=1000):
    if (n, k) not in _EXP:
        r = np.random.default_rng(n * 100 + k); _EXP[(n, k)] = np.mean([gini(r.multinomial(n, [1 / k] * k)) for _ in range(n_sim)])
    return _EXP[(n, k)]
def gini_excess(counts):
    c = np.asarray(counts); return np.nan if len(c) < 2 or c.sum() == 0 else gini(c) - gini_expected(int(c.sum()), len(c))
def drift_cells(lab, Em, min_n=MIN_Z):
    C = {k: centroid(Em[g.index]) for k, g in lab.groupby(["team", "phase6"]) if len(g) >= min_n}
    nxt = lambda a: PHASES[PHASES.index(a) + 1]
    return {(t, a): cosd(C[(t, a)], C[(t, nxt(a))]) for (t, a) in C if a != "P5" and (t, nxt(a)) in C}
def drift_z(u, Em, min_n=MIN_Z, n_perm=N_PERM, seed=0):
    rng = np.random.default_rng(seed); lab = u[["team", "phase6"]]
    obs = drift_cells(lab, Em, min_n); nt = {k: [] for k in obs}; rows = []
    for _ in range(n_perm):
        l2 = lab.copy(); l2["phase6"] = lab.groupby("team").phase6.transform(lambda s: rng.permutation(s.values))
        d = drift_cells(l2, Em, min_n)
        for k in obs:
            if k in d: nt[k].append(d[k])
    for (t, a), v in obs.items():
        b = PHASES[PHASES.index(a) + 1]; ia, ib = lab.index[(lab.team == t) & (lab.phase6 == a)].values, lab.index[(lab.team == t) & (lab.phase6 == b)].values
        both = np.r_[ia, ib]; npair = []
        for _ in range(n_perm):
            x = rng.permutation(both); npair.append(cosd(centroid(Em[x[:len(ia)]]), centroid(Em[x[len(ia):]])))
        a1, a2 = np.array(nt[(t, a)]), np.array(npair)
        rows.append(dict(team=t, transition=f"{a}->{b}", obs=v, n_a=len(ia), n_b=len(ib),
                         z_team=(v - a1.mean()) / a1.std(), z_pair=(v - a2.mean()) / a2.std(),
                         p975_team=v > np.percentile(a1, 97.5), p975_pair=v > np.percentile(a2, 97.5)))
    return pd.DataFrame(rows)
def conv_value(g, Em, min_n):
    cs = [centroid(Em[h.index]) for _, h in g.groupby("speaker") if len(h) >= min_n]
    return np.mean([a @ b for a, b in itertools.combinations(cs, 2)]) if len(cs) >= 2 else np.nan
def conv_z(u, Em, min_n=3, n_perm=N_PERM, seed=0):
    rng = np.random.default_rng(seed); rows = []
    for (t, p), g in u[u.role == "student"].groupby(["team", "phase6"]):
        o = conv_value(g, Em, min_n)
        if np.isnan(o): continue
        null = []
        for _ in range(n_perm):
            g2 = g[["speaker"]].copy(); g2["speaker"] = rng.permutation(g.speaker.values); null.append(conv_value(g2, Em, min_n))
        null = np.array([x for x in null if not np.isnan(x)])
        if len(null) < 20 or null.std() == 0: continue
        rows.append(dict(team=t, phase6=p, obs=o, null_mean=null.mean(), z=(o - null.mean()) / null.std(), n_units=len(g)))
    return pd.DataFrame(rows)

# %% [markdown]
# ## 2. 기술 통계: 언제, 얼마나, 누가 말했나

# %%
daily = msg.pivot_table(index="team", columns="date", values="message", aggfunc="size", fill_value=0)
days = pd.date_range("2025-07-01", "2025-08-15")
daily = daily.reindex(index=TEAMS, columns=days, fill_value=0)
plt.figure(figsize=(13, 4.5))
plt.imshow(np.log1p(daily.values), aspect="auto", cmap="viridis")
plt.yticks(range(len(TEAMS)), [t + (" *" if FINAL.get(t) else "") for t in TEAMS])
xt = range(0, len(days), 3); plt.xticks(xt, [days[i].strftime("%m-%d") for i in xt], rotation=90)
for d in ["2025-07-07", "2025-08-04", "2025-08-08"]:
    plt.axvline(days.get_loc(pd.Timestamp(d)) - .5, color="red", lw=1)
plt.colorbar(label="log(1 + messages)")
plt.title("Fig 1. Daily messages per team (* = finalist; red lines: online start 7/7, offline 8/4, finals 8/8)")
save("fig01_daily_heatmap")

# %%
plt.figure(figsize=(10, 5))
for t in TEAMS:
    s = msg[msg.team == t].set_index("timestamp").message.resample("D").size().cumsum()
    plt.plot(s.index, s / s.iloc[-1], style(t), label=t)
for d in ["2025-07-07", "2025-08-04", "2025-08-08"]: plt.axvline(pd.Timestamp(d), color="gray", lw=.8)
plt.ylabel("cumulative share of team messages"); plt.legend(ncol=2, fontsize=8)
plt.title("Fig 2. Cumulative message share over time (solid = finalist, dotted = other)")
save("fig02_cumulative_share")

# %%
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
pd.crosstab(msg.team, msg.phase6).reindex(TEAMS).plot(kind="bar", stacked=True, ax=ax[0])
ax[0].set_title("Fig 3a. Messages per contest phase"); ax[0].set_ylabel("messages")
pd.crosstab(msg.team, msg.phase).reindex(TEAMS)[["pre", "online", "gap", "offline", "post"]].pipe(lambda d: d.div(d.sum(1), axis=0)).plot(kind="bar", stacked=True, ax=ax[1])
ax[1].set_title("Fig 3b. Share of messages: online vs offline"); ax[1].legend(fontsize=8)
save("fig03_phase_volume")

# %%
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
pd.crosstab(msg.team, msg.role, normalize="index").reindex(TEAMS).plot(kind="bar", stacked=True, ax=ax[0])
ax[0].set_title("Fig 4a. Message share by role")
for f, g in msg[msg.league == "High"].groupby("finalist"):
    ax[1].hist(g.timestamp.dt.hour, bins=24, range=(0, 24), alpha=.5, density=True, label="finalist" if f else "other")
ax[1].legend(); ax[1].set_xlabel("hour (KST)"); ax[1].set_title("Fig 4b. Hour of day (High league)")
pd.crosstab(msg.team, msg.lang, normalize="index").reindex(TEAMS).plot(kind="bar", stacked=True, ax=ax[2])
ax[2].set_title("Fig 4c. Language of messages")
save("fig04_roles_hours_language")

# %% [markdown]
# ## 3. 참여도와 참여 균형 (RQ2, RQ3)
# - **Gini**: 학생별 발화 단위 수의 불평등 (0 = 완전 균등). 채팅에 한 번도 쓰지 않은 학생은 명단이 없어 셀 수 없으므로, 실제 불균형은 이보다 클 수 있습니다.
# - **정규화 엔트로피**: H/log(n), 1에 가까울수록 고르게 참여.
# - **멘토 비중**: 전체 발화 단위 중 멘토(언어·기술) 발화의 비율.

# %%
def gini(x):
    x = np.sort(np.asarray(x, float))
    if len(x) < 2 or x.sum() == 0: return np.nan
    n = len(x); return (2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum())
def norm_entropy(x):
    p = np.asarray(x, float); p = p[p > 0] / p.sum()
    return np.nan if len(p) < 2 else -(p * np.log(p)).sum() / np.log(len(p))
stu = units[units.role == "student"]
part = pd.DataFrame({
    "n_units": units.groupby("team").size(),
    "n_students": stu.groupby("team").speaker.nunique(),
    "student_units": stu.groupby("team").size(),
    "gini": stu.groupby("team").speaker.value_counts().groupby(level=0).apply(gini),
    "entropy": stu.groupby("team").speaker.value_counts().groupby(level=0).apply(norm_entropy),
    "mentor_share": units.groupby("team").role.apply(lambda r: (r == "mentor").mean()),
}).reindex(TEAMS)
part["finalist"] = part.index.map(FINAL).fillna(0).astype(int)
print(part.round(3).to_string())
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
for a, c in zip(ax, ["gini", "entropy", "mentor_share"]):
    a.bar(part.index, part[c], color=["C1" if f else "C0" for f in part.finalist]); a.set_title(c); a.tick_params(axis="x", rotation=90)
ax[0].set_title("Fig 5a. Student Gini (orange = finalist)"); ax[1].set_title("Fig 5b. Normalized entropy"); ax[2].set_title("Fig 5c. Mentor share of units")
save("fig05_participation_balance")

# %%
plt.figure(figsize=(6, 6))
for t in TEAMS:
    x = np.sort(stu[stu.team == t].speaker.value_counts().values)
    if len(x) < 2: continue
    plt.plot(np.r_[0, np.arange(1, len(x) + 1) / len(x)], np.r_[0, np.cumsum(x) / x.sum()], style(t), marker=".", label=t)
plt.plot([0, 1], [0, 1], "k--", lw=.8); plt.xlabel("share of students"); plt.ylabel("share of student units"); plt.legend(fontsize=8)
plt.title("Fig 6. Lorenz curves of student participation")
save("fig06_lorenz")

# %%
gp = stu.groupby(["team", "phase6"]).speaker.value_counts().groupby(level=[0, 1]).apply(gini).unstack()
gx = stu.groupby(["team", "phase6"]).speaker.value_counts().groupby(level=[0, 1]).apply(lambda v: gini_excess(v.values)).unstack()
ms = units.groupby(["team", "phase6"]).role.apply(lambda r: (r == "mentor").mean()).unstack()
fig, ax = plt.subplots(1, 3, figsize=(18, 4.5))
hp = gp.reindex(H)
ax[0].plot(PHASES, hp.mean(), "o-", label="observed Gini (mean of H teams)")
ax[0].plot(PHASES, (hp - gx.reindex(H)).mean(), "s--", label="expected if students spoke equally")
ax[0].legend(); ax[0].set_title("Fig 7a. Student Gini by phase vs small-n expectation")
for t in TEAMS:
    if t in gx.index: ax[1].plot(gx.columns, gx.loc[t], style(t), marker="o", label=t)
    ax[2].plot(ms.columns, ms.loc[t], style(t), marker="o", label=t)
ax[1].axhline(0, color="k", lw=.8); ax[1].set_title("Fig 7b. Small-n corrected Gini (observed - expected)")
for f, lab in [(1, "finalist mean"), (0, "other mean")]:
    ax[2].plot(ms.columns, ms.loc[[t for t in H if FINAL.get(t, 0) == f]].mean(), "k-" if f else "k:", lw=3, label=lab)
ax[2].set_title("Fig 7c. Mentor share of units by phase (RQ2)"); ax[2].legend(ncol=2, fontsize=7); ax[1].legend(ncol=2, fontsize=7)
save("fig07_balance_by_phase")
gp.round(3).to_csv(RES / "gini_by_phase.csv"); gx.round(3).to_csv(RES / "gini_excess_by_phase.csv"); ms.round(3).to_csv(RES / "mentor_share_by_phase.csv")
msH = ms.reindex(H)
print("mentor share by phase, H-team mean (n teams):", {p: f"{msH[p].mean():.3f} ({msH[p].notna().sum()})" for p in PHASES})
print("finalist mean:", msH[[FINAL.get(t, 0) == 1 for t in H]].mean().round(3).to_dict())
print("other mean:   ", msH[[FINAL.get(t, 0) == 0 for t in H]].mean().round(3).to_dict())
print("Gini by phase (H mean): observed", hp.mean().round(3).to_dict(), "| excess", gx.reindex(H).mean().round(3).to_dict())

# %% [markdown]
# ### 3-B. 화자 네트워크
# 같은 팀에서 다른 사람의 발화 단위 뒤 30분 안에 이어진 발화를 "응답"으로 보고 방향 그래프를 만듭니다 (A→B = B가 A 다음에 말함). 노드 크기 = 발화 단위 수, 색 = 역할(파랑 학생, 빨강 멘토, 초록 교사). 실제 답장 관계(인용)를 표시한 기록이 없어 **시간 인접성으로 근사**한 것입니다.

# %%
def reply_edges(u, gap=30):
    u = u.sort_values("timestamp")
    prev = u.shift()
    ok = (u.speaker != prev.speaker) & ((u.timestamp - prev.timestamp) <= pd.Timedelta(minutes=gap))
    return pd.DataFrame({"src": prev.speaker[ok], "dst": u.speaker[ok]}).value_counts().reset_index(name="w")
def team_graph(t, u=units):
    g = nx.DiGraph(); ut = u[u.team == t]
    for s, n in ut.speaker.value_counts().items(): g.add_node(s, n=n, role=ut[ut.speaker == s].role.iloc[0])
    for _, r in reply_edges(ut).iterrows(): g.add_edge(r.src, r.dst, weight=r.w)
    return g
COL = {"student": "tab:blue", "mentor": "tab:red", "teacher": "tab:green"}
fig, axes = plt.subplots(3, 4, figsize=(16, 12)); net = []
for a, t in zip(axes.flat, TEAMS):
    g = team_graph(t); pos = nx.spring_layout(g, seed=1, weight="weight")
    w = np.array([d["weight"] for *_, d in g.edges(data=True)])
    nx.draw_networkx(g, pos, ax=a, node_size=[20 + 4 * g.nodes[n]["n"] for n in g], node_color=[COL.get(g.nodes[n]["role"], "gray") for n in g],
                     width=0.3 + 3 * w / w.max(), font_size=7, arrows=False, alpha=.85)
    a.set_title(t + (" (finalist)" if FINAL.get(t) else "")); a.axis("off")
    ug = g.to_undirected(); deg = np.array([d for _, d in ug.degree()]); n = len(ug)
    s_nodes = [x for x in g if g.nodes[x]["role"] == "student"]
    ss = sum(d["weight"] for a_, b_, d in g.edges(data=True) if a_ in s_nodes and b_ in s_nodes)
    net.append(dict(team=t, nodes=n, density=nx.density(ug), reciprocity=nx.reciprocity(g) if g.number_of_edges() else np.nan,
                    centralization=((deg.max() - deg).sum() / ((n - 1) * (n - 2))) if n > 2 else np.nan,
                    student_student_share=ss / w.sum() if len(w) else np.nan))
axes.flat[-1].axis("off"); fig.suptitle("Fig 8. Reply-adjacency networks (blue student, red mentor, green teacher)")
save("fig08_networks")
net = pd.DataFrame(net).set_index("team"); print(net.round(3).to_string()); net.to_csv(RES / "network_metrics.csv")

# %%
fig, ax = plt.subplots(1, 4, figsize=(16, 3.8))
for a, c in zip(ax, ["density", "reciprocity", "centralization", "student_student_share"]):
    a.bar(net.index, net[c], color=["C1" if FINAL.get(t) else "C0" for t in net.index]); a.set_title(c); a.tick_params(axis="x", rotation=90)
fig.suptitle("Fig 9. Network metrics (orange = finalist)")
save("fig09_network_metrics")

# %% [markdown]
# ## 4. 문장 임베딩
# - 모델: 계획서대로 `intfloat/multilingual-e5-base` (로컬 실행, "query: " 접두어, L2 정규화). 민감도 분석용으로 `paraphrase-multilingual-MiniLM-L12-v2`도 씁니다.
# - **캐시(선택)**: `data/emb_cache/<모델>.npz`에 발화 본문 해시별 벡터를 저장합니다. 파일이 없거나 새 발화가 있으면 그 부분만 다시 계산합니다. 모델 파일 위치는 `HF_HOME` 환경변수로 정합니다.
# - **평균 중심화**: e5 임베딩은 서로 무관한 문장도 코사인이 높게 나오는 비등방성이 있어(Ethayarajh, 2019) 전체 평균 벡터를 빼고 다시 정규화합니다. 그래서 코사인이 음수일 수 있습니다.
# - 임베딩은 이 컴퓨터에서만 계산했고 외부로 보내지 않았습니다.

# %%
def embed(texts, model="intfloat/multilingual-e5-base"):
    f = CACHE / (model.split("/")[-1] + ".npz")
    keys = [hashlib.md5(t.encode()).hexdigest() for t in texts]
    store = {}
    if f.exists():
        d = np.load(f); store = dict(zip(d["h"], d["v"]))
    todo = sorted({k: t for k, t in zip(keys, texts) if k not in store}.items())
    if todo:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer(model, device="cpu"); pre = "query: " if "e5" in model else ""
        vecs = m.encode([pre + t[:2000] for _, t in todo], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        store.update({k: v for (k, _), v in zip(todo, vecs)})
        np.savez(f, h=np.array(list(store)), v=np.stack(list(store.values())))
    print(f"{model}: {len(texts)} texts, {len(todo)} newly embedded")
    return np.stack([store[k] for k in keys])
def center(e):
    c = e - e.mean(0); return c / np.linalg.norm(c, axis=1, keepdims=True)
E_raw = embed(units.text.tolist())
E = center(E_raw)
print(E.shape, "| mean raw cosine between random units:", round(float((E_raw[RNG.choice(len(E), 500)] * E_raw[RNG.choice(len(E), 500)]).sum(1).mean()), 3),
      "| after centering:", round(float((E[RNG.choice(len(E), 500)] * E[RNG.choice(len(E), 500)]).sum(1).mean()), 3))

# %%
xy = TSNE(n_components=2, random_state=0, perplexity=30, init="pca").fit_transform(E)
fig, ax = plt.subplots(1, 2, figsize=(14, 6))
for p in PHASES:
    k = units.phase6 == p; ax[0].scatter(xy[k, 0], xy[k, 1], s=5, label=p)
ax[0].legend(markerscale=3); ax[0].set_title("Fig 10a. t-SNE of utterance units by phase")
for r in ["student", "mentor", "teacher"]:
    k = units.role == r; ax[1].scatter(xy[k, 0], xy[k, 1], s=5, label=r, c=COL[r])
ax[1].legend(markerscale=3); ax[1].set_title("Fig 10b. t-SNE by role")
save("fig10_tsne")

# %% [markdown]
# ## 5. RQ1: 단계에 따른 의미 변화
# - **단계 중심점(centroid)**: 팀×단계의 발화 단위 벡터 평균 (발화 3단위 이상인 경우만).
# - **drift** = 인접 단계 centroid 간 코사인 거리 (1 − cos).
# - **목표 접근도**: 각 주의 중심점과 그 팀 최종 산출 시기(P4 오프라인 캠프) 중심점의 코사인. 팀 담화가 최종 결과물의 주제로 점점 다가가는지 봅니다.

# %%
def centroid(v):
    c = v.mean(0); return c / np.linalg.norm(c)
def cosd(a, b): return 1 - float(a @ b)
MIN_UNITS = 3
cent = {}
for (t, p), g in units.groupby(["team", "phase6"]):
    if len(g) >= MIN_UNITS: cent[(t, p)] = centroid(E[g.index])
drift = pd.DataFrame(index=TEAMS, columns=[f"{a}->{b}" for a, b in zip(PHASES, PHASES[1:])], dtype=float)
for t in TEAMS:
    for a, b in zip(PHASES, PHASES[1:]):
        if (t, a) in cent and (t, b) in cent: drift.loc[t, f"{a}->{b}"] = cosd(cent[(t, a)], cent[(t, b)])
plt.figure(figsize=(8, 5)); plt.imshow(drift.values.astype(float), cmap="magma", aspect="auto")
plt.xticks(range(5), drift.columns); plt.yticks(range(len(TEAMS)), [t + (" *" if FINAL.get(t) else "") for t in TEAMS]); plt.colorbar(label="cosine distance")
for i in range(len(TEAMS)):
    for j in range(5):
        v = drift.values[i, j]
        if not np.isnan(v): plt.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7, color="w" if v < .6 else "k")
plt.title("Fig 11. Semantic drift between adjacent phases (blank = <3 units)")
save("fig11_drift_heatmap"); drift.round(3).to_csv(RES / "drift_by_transition.csv")

# %%
pca = PCA(2, random_state=0).fit(E)
fig, axes = plt.subplots(3, 4, figsize=(16, 11), sharex=True, sharey=True)
for a, t in zip(axes.flat, TEAMS):
    pts = [(p, pca.transform(cent[(t, p)][None])[0]) for p in PHASES if (t, p) in cent]
    P = np.array([q for _, q in pts]); a.scatter(*pca.transform(E[units.team == t]).T, s=2, c="lightgray")
    a.plot(P[:, 0], P[:, 1], "-o"); [a.annotate(p, q, fontsize=9) for p, q in pts]
    a.set_title(t + (" (finalist)" if FINAL.get(t) else ""))
axes.flat[-1].axis("off"); fig.suptitle("Fig 12. Phase-centroid trajectories in PCA space (gray = that team's units)")
save("fig12_phase_trajectories")

# %%
wk = {}
for (t, w), g in units.groupby(["team", "week"]):
    if len(g) >= MIN_UNITS: wk[(t, w)] = centroid(E[g.index])
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8)); approach = {}
for t in TEAMS:
    ws = [w for w in range(7) if (t, w) in wk]
    ax[0].plot(ws[1:], [cosd(wk[(t, a)], wk[(t, b)]) for a, b in zip(ws, ws[1:])], style(t), marker="o", label=t)
    if (t, "P4") in cent:
        y = [float(wk[(t, w)] @ cent[(t, "P4")]) for w in ws if w <= 4]
        ax[1].plot([w for w in ws if w <= 4], y, style(t), marker="o", label=t)
        if len(y) >= 3: approach[t] = np.polyfit([w for w in ws if w <= 4], y, 1)[0]
ax[0].set_xlabel("week (0 = before 7/7, 5 = offline 8/4-)"); ax[0].set_title("Fig 13a. Week-to-week drift"); ax[0].legend(ncol=2, fontsize=7)
ax[1].set_xlabel("week (online only)"); ax[1].set_ylabel("cos(week centroid, P4 centroid)"); ax[1].set_title("Fig 13b. Approach to the offline-camp discourse")
save("fig13_weekly_drift_approach")

# %% [markdown]
# ### 5-B. 토픽 구성의 변화
# 중심화된 임베딩을 PCA 50차원으로 줄인 뒤 KMeans(k=10)로 묶고, 각 군집의 대표 단어는 class-based TF-IDF(군집 전체를 한 문서로 보고 TF-IDF)로 자동 추출했습니다. 군집 이름은 사람이 붙인 것이 아니라 상위 단어입니다.

# %%
K = 10
Z = PCA(50, random_state=0).fit_transform(E)
units["topic"] = KMeans(K, n_init=10, random_state=0).fit_predict(Z)
stop = set(ENGLISH_STOP_WORDS) | {"url", "name", "student", "mention", "ok", "okay", "yes", "com", "www", "https"}
docs = units.groupby("topic").text.apply(lambda s: " ".join(s).lower())
docs = docs.str.replace(r"\b[hm]\d+_[st]\d+\b|\b[lt]m\d+\b", " ", regex=True)
tv = TfidfVectorizer(stop_words=list(stop), token_pattern=r"(?u)\b[^\W\d_]{3,}\b", max_df=0.8)
X = tv.fit_transform(docs); vocab = np.array(tv.get_feature_names_out())
labels = {k: " / ".join(vocab[np.argsort(-X[i].toarray()[0])[:4]]) for i, k in enumerate(docs.index)}
for k, v in labels.items(): print(k, v, "| n =", (units.topic == k).sum())
pd.Series(labels, name="top_words").to_csv(RES / "topic_keywords.csv")
tp = pd.crosstab(units.phase6, units.topic, normalize="index")
fig, ax = plt.subplots(1, 2, figsize=(16, 5.5))
tp.plot(kind="bar", stacked=True, ax=ax[0], legend=False); ax[0].set_title("Fig 14a. Topic share by phase (all teams)")
ax[0].legend([f"{k}: {labels[k]}" for k in tp.columns], fontsize=7, bbox_to_anchor=(1, 1))
hs = units[units.team.isin(H)]
tf = pd.crosstab([hs.finalist, hs.phase6], hs.topic, normalize="index")
ax[1].imshow(tf.values, aspect="auto", cmap="Blues"); ax[1].set_yticks(range(len(tf))); ax[1].set_yticklabels([("F " if f else "O ") + p for f, p in tf.index])
ax[1].set_xticks(range(K)); ax[1].set_xlabel("topic"); ax[1].set_title("Fig 14b. Topic share: finalist (F) vs other (O) by phase")
save("fig14_topics")

# %% [markdown]
# ## 6. RQ2: 학생–멘토 의미 거리
# 팀×단계마다 학생 발화 centroid와 멘토 발화 centroid의 코사인 거리를 구합니다 (각각 3단위 이상). 거리가 줄면 학생이 멘토의 말과 비슷한 의미 영역에서 이야기한다는 뜻입니다.

# %%
smd = pd.DataFrame(index=TEAMS, columns=PHASES, dtype=float)
for (t, p), g in units.groupby(["team", "phase6"]):
    s, m = g[g.role == "student"], g[g.role == "mentor"]
    if len(s) >= MIN_UNITS and len(m) >= MIN_UNITS: smd.loc[t, p] = cosd(centroid(E[s.index]), centroid(E[m.index]))
plt.figure(figsize=(8, 4.8))
for t in TEAMS: plt.plot(PHASES, smd.loc[t], style(t), marker="o", label=t)
for f in (1, 0): plt.plot(PHASES, smd.loc[[t for t in H if FINAL.get(t, 0) == f]].mean(), "k-" if f else "k:", lw=3, label="finalist mean" if f else "other mean")
plt.ylabel("cosine distance (student vs mentor centroid)"); plt.legend(ncol=2, fontsize=7); plt.title("Fig 15. Student-mentor semantic distance by phase")
save("fig15_student_mentor_distance"); smd.round(3).to_csv(RES / "student_mentor_distance.csv")

# %% [markdown]
# ## 7. 수렴·정렬·담화 다양성
# 연구계획서의 "팀 내 의미적 수렴도"에 더해, 과제 설명에서 제안한 수렴 계열 분석을 함께 계산합니다.
#
# | 지표 | 정의 | 이론적 근거 |
# |---|---|---|
# | 의미 수렴도 (계획서 신규 지표) | 한 기간에 2단위 이상 말한 학생들의 개인 centroid 간 평균 pairwise 코사인 | Roschelle & Teasley(1995), Fischer & Mandl(2005) |
# | 담화 다양성 (discursive diversity) | 구성원 centroid 간 평균 pairwise 코사인 거리, 그리고 초기(P1–P2 아이디어 단계)와 후기(P3–P4 실행 단계)의 차이 | Lix et al.(2022) |
# | 의미 정렬 (semantic alignment) | 다른 화자의 직전 발화(30분 이내)와 현재 발화의 코사인. 같은 팀·같은 단계의 무작위 짝(대리 기준선)을 뺀 값을 "우연 이상의 정렬"로 봄 | Pickering & Garrod(2004), Duran et al.(2024) |
# | 어휘 정렬 (lexical alignment) | 현재 발화의 내용어 중 직전 타인 발화에 나온 단어의 비율, 대리 기준선 차감 | Duran et al.(2024) |
# | 지식 수렴 근사 (lexical) | 학생 간 내용어 어휘 집합의 평균 Jaccard 중첩 | Fischer & Mandl(2005), Weinberger et al.(2007) |
#
# 계획서에 적힌 대로 "수렴이 높을수록 좋다"는 방향은 미리 가정하지 않습니다.

# %%
def convergence(ix_by_student, Emat=E):
    cs = [centroid(Emat[ix]) for ix in ix_by_student]
    if len(cs) < 2: return np.nan
    return float(np.mean([a @ b for a, b in itertools.combinations(cs, 2)]))
def conv_table(u, Emat=E, by="phase6", min_units=2):
    rows = []
    for (t, p), g in u[u.role == "student"].groupby(["team", by]):
        groups = [g2.index.values for _, g2 in g.groupby("speaker") if len(g2) >= min_units]
        rows.append(dict(team=t, period=p, n_students=len(groups), conv=convergence(groups, Emat)))
    return pd.DataFrame(rows)
cv = conv_table(units); cvw = conv_table(units, by="week")
cvp = cv.pivot(index="team", columns="period", values="conv").reindex(TEAMS)
cvwp = cvw.pivot(index="team", columns="period", values="conv").reindex(TEAMS)
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
for t in TEAMS:
    ax[0].plot(cvp.columns, cvp.loc[t], style(t), marker="o", label=t); ax[1].plot(cvwp.columns, cvwp.loc[t], style(t), marker="o", label=t)
for f in (1, 0):
    sel = [t for t in H if FINAL.get(t, 0) == f]
    ax[0].plot(cvp.columns, cvp.loc[sel].mean(), "k-" if f else "k:", lw=3); ax[1].plot(cvwp.columns, cvwp.loc[sel].mean(), "k-" if f else "k:", lw=3)
ax[0].set_title("Fig 16a. Student semantic convergence by phase (black = group means)"); ax[1].set_title("Fig 16b. ... by week")
ax[0].legend(ncol=2, fontsize=7); ax[1].set_xlabel("week")
save("fig16_convergence"); cv.to_csv(RES / "convergence_by_phase.csv", index=False)

# %%
# 담화 다양성(Lix et al. 2022): 모든 구성원(학생+멘토+교사)의 centroid 간 평균 코사인 거리
def dd_table(u, by):
    rows = []
    for (t, p), g in u.groupby(["team", by]):
        groups = [g2.index.values for _, g2 in g.groupby("speaker") if len(g2) >= 2]
        c = convergence(groups); rows.append(dict(team=t, period=p, dd=1 - c if not np.isnan(c) else np.nan))
    return pd.DataFrame(rows).pivot(index="team", columns="period", values="dd").reindex(TEAMS)
units["stage"] = units.phase6.map({"P1": "ideation(P1-P2)", "P2": "ideation(P1-P2)", "P3": "execution(P3-P4)", "P4": "execution(P3-P4)"})
dd = dd_table(units.dropna(subset=["stage"]), "stage")
plt.figure(figsize=(6, 5))
for t in TEAMS:
    plt.plot([0, 1], dd.loc[t, ["ideation(P1-P2)", "execution(P3-P4)"]], style(t), marker="o", label=t)
plt.xticks([0, 1], ["ideation P1-P2", "execution P3-P4"]); plt.ylabel("discursive diversity (1 - mean pairwise cos)")
plt.legend(ncol=2, fontsize=7); plt.title("Fig 17. Discursive diversity: ideation vs execution")
save("fig17_discursive_diversity"); dd.round(3).to_csv(RES / "discursive_diversity.csv")

# %%
TOK = re.compile(r"[a-z]{3,}|[\uac00-\ud7a3]{2,}")
STOP = stop | {"the", "and", "you", "for", "are", "this", "that", "will", "can", "have", "please", "thank", "thanks", "everyone", "guys", "hello", "just"}
def content_words(s):
    s = re.sub(r"\b[hm]\d+_[st]\d+\b|\b[lt]m\d+\b|\[\w+[^\]]*\]", " ", s.lower())
    return set(w for w in TOK.findall(s) if w not in STOP)
units["words"] = units.text.map(content_words)
def alignment(u, Emat=E, gap=30, n_sur=20):
    rng = np.random.default_rng(0); rows = []
    for t, g in u.groupby("team"):
        g = g.sort_values("timestamp"); idx = g.index.values
        for i in range(1, len(idx)):
            a, b = idx[i - 1], idx[i]
            if u.speaker[a] == u.speaker[b] or (u.timestamp[b] - u.timestamp[a]) > pd.Timedelta(minutes=gap): continue
            pool = g[(g.phase6 == u.phase6[b]) & (g.speaker != u.speaker[b])].index.values
            pool = pool[(pool != a)]
            if len(pool) < 5: continue
            sur = rng.choice(pool, n_sur)
            wb = u.words[b]
            lex = (lambda x: len(wb & u.words[x]) / len(wb)) if wb else (lambda x: np.nan)
            rows.append(dict(team=t, phase6=u.phase6[b], role_pair=u.role[a] + ">" + u.role[b], ts=u.timestamp[b],
                             sem_adj=float(Emat[a] @ Emat[b]), sem_sur=float((Emat[sur] @ Emat[b]).mean()),
                             lex=lex(a), lex_sur=np.nanmean([lex(x) for x in sur]) if wb else np.nan))
    r = pd.DataFrame(rows); r["sem_excess"] = r.sem_adj - r.sem_sur; r["lex_excess"] = r.lex - r.lex_sur
    return r
al = alignment(units)
print(len(al), "adjacent cross-speaker pairs")
alt = al.groupby("team")[["sem_adj", "sem_sur", "lex", "lex_sur", "sem_excess", "lex_excess"]].mean().reindex(TEAMS)
print(alt.round(3).to_string())
fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
x = np.arange(len(TEAMS))
ax[0].bar(x - .2, alt.sem_adj, .4, label="adjacent"); ax[0].bar(x + .2, alt.sem_sur, .4, label="surrogate (random pair)")
ax[0].set_xticks(x); ax[0].set_xticklabels(TEAMS); ax[0].legend(); ax[0].set_title("Fig 18a. Semantic alignment vs surrogate")
ax[1].bar(x - .2, alt.lex, .4, label="adjacent"); ax[1].bar(x + .2, alt.lex_sur, .4, label="surrogate")
ax[1].set_xticks(x); ax[1].set_xticklabels(TEAMS); ax[1].legend(); ax[1].set_title("Fig 18b. Lexical alignment vs surrogate")
ap = al[al.team.isin(H)].assign(finalist=lambda d: d.team.map(FINAL).fillna(0)).groupby(["finalist", "phase6"]).sem_excess.mean().unstack(0)
ap.plot(marker="o", ax=ax[2]); ax[2].set_title("Fig 18c. Semantic alignment beyond chance by phase"); ax[2].legend(["other", "finalist"])
save("fig18_alignment")


# %%
rp = al[al.team.isin(H)].groupby(["role_pair"]).agg(n=("sem_adj", "size"), sem_excess=("sem_excess", "mean"), lex_excess=("lex_excess", "mean"))
print(rp[rp.n >= 30].round(3).to_string())
def jaccard_conv(u, by="phase6"):
    rows = []
    for (t, p), g in u[u.role == "student"].groupby(["team", by]):
        sets = [set().union(*g2.words) for _, g2 in g.groupby("speaker") if len(g2) >= 2]
        sets = [s for s in sets if s]
        v = np.mean([len(a & b) / len(a | b) for a, b in itertools.combinations(sets, 2)]) if len(sets) >= 2 else np.nan
        rows.append(dict(team=t, period=p, jac=v))
    return pd.DataFrame(rows).pivot(index="team", columns="period", values="jac").reindex(TEAMS)
jc = jaccard_conv(units)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
rp[rp.n >= 30][["sem_excess", "lex_excess"]].plot(kind="barh", ax=ax[0]); ax[0].set_title("Fig 19a. Alignment beyond chance by role pair (prev>current)")
for t in TEAMS: ax[1].plot(jc.columns, jc.loc[t], style(t), marker="o", label=t)
ax[1].legend(ncol=2, fontsize=7); ax[1].set_title("Fig 19b. Lexical knowledge convergence (student vocab Jaccard)")
save("fig19_rolepair_jaccard"); jc.round(3).to_csv(RES / "lexical_knowledge_convergence.csv")

# %% [markdown]
# ## 8. RQ3: 결선 진출 팀(H2·H3·H4·H10) vs 비진출 팀(H1·H5–H9)
# - 비교 대상은 고등부 10팀. M5(중등부)는 리그가 달라 제외합니다.
# - **결과 누설을 막으려고 2025-08-08 12:00(결선 발표 공지) 이전 자료만으로** 팀 특징을 계산합니다. v1과 달리 네트워크 지표도 이 기간만 씁니다.
# - **사전 지정 주지표 5개** (연구계획서의 참여도·참여 균형·멘토 의존·의미 변화·수렴에 대응):
#   1. 학생 1인당 발화 단위 수, 2. 소표본 보정 학생 Gini, 3. 멘토 비중, 4. drift z(팀 전체 섞기 기준선), 5. 수렴 z.
# - 나머지(상호성 포함)는 **탐색 지표**입니다. BH 보정은 주지표 5개 안에서, 탐색 지표 안에서 따로 합니다.
# - 검정
#   - **팀 단위 정확 순열**: 10팀 중 4팀을 고르는 210가지 배치 전체(평균 차이, 양측), Hedges g.
#   - **멘토 그룹 블록 순열**: 고등부 10팀은 언어·기술 멘토를 두 팀씩 공유합니다(공유 멘토 가명 코드로 추정, 주최 측 확인 필요). 그룹 안의 두 팀은 독립이 아니므로, 결선팀이 그룹별로 나뉜 형태(2·1·1·0·0팀)를 유지하는 배치만으로 다시 순열합니다(120가지).
#   - 수상 등급(1등 3점 … 비수상 0점)과의 Spearman ρ(순열 10,000회).
# - n = 10이므로 g가 커도 신뢰구간이 매우 넓습니다. 결과는 가설 생성용입니다.

# %%
codes = msg[msg.team.isin(H) & msg.speaker.str.match(r"^(LM|TM)\d+$")].groupby("team").speaker.apply(lambda s: min(c for c in s if c.startswith("LM")))
MGROUP = codes.reindex(H)
print("mentor groups (shared LM/TM codes):", MGROUP.groupby(MGROUP).apply(lambda s: list(s.index)).to_dict())
print("finalists per group:", pd.Series(FINAL).reindex(H).fillna(0).groupby(MGROUP).sum().astype(int).to_dict())
def hedges_g(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    na, nb = len(a), len(b)
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    return (a.mean() - b.mean()) / sp * (1 - 3 / (4 * (na + nb) - 9))
y = np.array([FINAL.get(t, 0) for t in H]); grp = MGROUP.values
ALL_SPLITS = [np.isin(np.arange(10), c).astype(int) for c in itertools.combinations(range(10), 4)]
def pattern(lab):
    c = Counter(grp[lab == 1]); return sorted(c.get(g, 0) for g in set(grp))
BLOCK_SPLITS = [l for l in ALL_SPLITS if pattern(l) == pattern(y)]
print("splits: team-level", len(ALL_SPLITS), "| block (mentor-group pattern kept)", len(BLOCK_SPLITS))
def perm_p(x, splits):
    x = np.asarray(x, float); ok = ~np.isnan(x)
    def diff(l): return x[ok & (l == 1)].mean() - x[ok & (l == 0)].mean()
    obs = diff(y); d = np.array([diff(l) for l in splits])
    return float(np.mean(np.abs(d) >= abs(obs) - 1e-12))
def spearman_perm(x, z, n=10000, rng=np.random.default_rng(1)):
    x, z = np.asarray(x, float), np.asarray(z, float); ok = ~np.isnan(x); x, z = x[ok], z[ok]
    r = stats.spearmanr(x, z)[0]; null = [stats.spearmanr(x, rng.permutation(z))[0] for _ in range(n)]
    return r, float(np.mean(np.abs(null) >= abs(r) - 1e-12))
def bh(p):
    p = np.asarray(p); o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty_like(q); out[o] = np.minimum(q, 1); return out

# %%
PRIMARY = ["student_units_per_student", "gini_excess", "mentor_share", "drift_z", "conv_z"]
def network_metrics(u):
    out = {}
    for t in H:
        g = team_graph(t, u); ug = g.to_undirected(); deg = np.array([d for _, d in ug.degree()]); n = len(ug)
        w = np.array([d["weight"] for *_, d in g.edges(data=True)])
        s_nodes = [x for x in g if g.nodes[x]["role"] == "student"]
        ss = sum(d["weight"] for a_, b_, d in g.edges(data=True) if a_ in s_nodes and b_ in s_nodes)
        out[t] = dict(density=nx.density(ug), reciprocity=nx.reciprocity(g) if g.number_of_edges() else np.nan,
                      centralization=((deg.max() - deg).sum() / ((n - 1) * (n - 2))) if n > 2 else np.nan, student_student_share=ss / w.sum() if len(w) else np.nan)
    return pd.DataFrame(out).T
def team_features(u, Emat, cutoff=CUTOFF, n_perm=N_PERM, full=True):
    u = u[(u.timestamp < cutoff) & u.team.isin(H)]
    s = u[u.role == "student"]
    f = pd.DataFrame(index=H)
    f["student_units_per_student"] = s.groupby("team").size() / s.groupby("team").speaker.nunique()
    f["gini_excess"] = s.groupby("team").speaker.value_counts().groupby(level=0).apply(lambda v: gini_excess(v.values))
    f["mentor_share"] = u.groupby("team").role.apply(lambda r: (r == "mentor").mean())
    dz = drift_z(u, Emat, n_perm=n_perm); cz = conv_z(u, Emat, n_perm=n_perm)
    f["drift_z"] = dz.groupby("team").z_team.mean(); f["conv_z"] = cz.groupby("team").z.mean()
    f["reciprocity"] = network_metrics(u).reciprocity
    if not full: return f
    f["drift_z_pairpooled"] = dz.groupby("team").z_pair.mean()
    f["conv_z_min5"] = conv_z(u, Emat, min_n=5, n_perm=n_perm).groupby("team").z.mean()
    f["units_total"] = u.groupby("team").size()
    f["active_days"] = u.groupby("team").timestamp.apply(lambda x: x.dt.normalize().nunique())
    f["offline_share"] = u.groupby("team").phase.apply(lambda x: (x == "offline").mean())
    f["student_gini_raw"] = s.groupby("team").speaker.value_counts().groupby(level=0).apply(gini)
    f["student_entropy"] = s.groupby("team").speaker.value_counts().groupby(level=0).apply(norm_entropy)
    c = {k: centroid(Emat[g.index]) for k, g in u.groupby(["team", "phase6"]) if len(g) >= MIN_UNITS}
    f["mean_drift_raw"] = [np.nanmean([cosd(c[(t, a)], c[(t, b)]) for a, b in zip(PHASES, PHASES[1:]) if (t, a) in c and (t, b) in c] or [np.nan]) for t in H]
    sm = []
    for t in H:
        g = u[u.team == t]; st, me = g[g.role == "student"], g[g.role == "mentor"]
        sm.append(cosd(centroid(Emat[st.index]), centroid(Emat[me.index])) if len(st) >= 3 and len(me) >= 3 else np.nan)
    f["student_mentor_dist"] = sm
    f["convergence_raw"] = conv_table(u, Emat).groupby("team").conv.mean()
    stage = u.assign(stage=u.phase6.map({"P1": "I", "P2": "I", "P3": "X", "P4": "X"})).dropna(subset=["stage"])
    ddd = {(t, p): 1 - convergence([g2.index.values for _, g2 in g.groupby("speaker") if len(g2) >= 2], Emat) for (t, p), g in stage.groupby(["team", "stage"])}
    f["dd_ideation_minus_execution"] = [ddd.get((t, "I"), np.nan) - ddd.get((t, "X"), np.nan) for t in H]
    a = alignment(u, Emat)
    f["sem_alignment_excess"] = a.groupby("team").sem_excess.mean(); f["lex_alignment_excess"] = a.groupby("team").lex_excess.mean()
    f["lexical_knowledge_conv"] = jaccard_conv(u).mean(1)
    f = f.join(network_metrics(u).drop(columns="reciprocity"))
    return f
def compare(f):
    rows = []
    for c in f.columns:
        x = f.loc[H, c].values.astype(float); r, pr = spearman_perm(x, [AWARD.get(t, 0) for t in H])
        rows.append(dict(feature=c, family="primary" if c in PRIMARY else "exploratory", finalist_mean=np.nanmean(x[y == 1]), other_mean=np.nanmean(x[y == 0]),
                         hedges_g=hedges_g(x[y == 1], x[y == 0]), p_team=perm_p(x, ALL_SPLITS), p_block=perm_p(x, BLOCK_SPLITS),
                         spearman_award=r, spearman_p=pr, n_teams=int((~np.isnan(x)).sum())))
    cmp = pd.DataFrame(rows)
    for fam in ("primary", "exploratory"):
        k = cmp.family == fam; cmp.loc[k, "bh_q_team"] = bh(cmp.loc[k, "p_team"].values); cmp.loc[k, "bh_q_block"] = bh(cmp.loc[k, "p_block"].values)
    return cmp
feat = team_features(units, E)
feat["finalist"] = y; feat["award_level"] = [AWARD.get(t, 0) for t in H]
feat.round(4).to_csv(RES / "team_features_precutoff.csv")
cmp = compare(feat.drop(columns=["finalist", "award_level"]))
cmp.round(4).to_csv(RES / "rq3_finalist_comparison.csv", index=False)
print(cmp.round(3).to_string(index=False))
rec_all = network_metrics(units).reciprocity
print("\nreciprocity, full period (incl. after results): g = %.2f, team p = %.3f, block p = %.3f" % (hedges_g(rec_all.values[y == 1], rec_all.values[y == 0]), perm_p(rec_all.values, ALL_SPLITS), perm_p(rec_all.values, BLOCK_SPLITS)))

# %%
fig, axes = plt.subplots(1, 5, figsize=(19, 4))
for a, c in zip(axes, PRIMARY):
    for f in (0, 1):
        v = feat[feat.finalist == f][c]
        a.scatter(np.full(len(v), f) + RNG.uniform(-.08, .08, len(v)), v, c="C1" if f else "C0")
        for t, val in v.items(): a.annotate(t, (f + .1, val), fontsize=7)
    r = cmp.set_index("feature").loc[c]
    a.set_xticks([0, 1]); a.set_xticklabels(["other", "finalist"]); a.set_xlim(-.4, 1.6)
    a.set_title(f"{c}\ng={r.hedges_g:.2f}, p={r.p_team:.3f}, block p={r.p_block:.3f}", fontsize=9)
fig.suptitle("Fig 20. Pre-specified primary measures, finalist vs other (data before 8/8 12:00)")
save("fig20_rq3_primary")

# %%
c2 = cmp.sort_values("hedges_g")
fig, ax = plt.subplots(1, 2, figsize=(15, 7))
ax[0].barh(c2.feature, c2.hedges_g, color=["C1" if f == "primary" else "gray" for f in c2.family]); ax[0].axvline(0, color="k")
for i, (g_, p1, p2) in enumerate(zip(c2.hedges_g, c2.p_team, c2.p_block)):
    ax[0].text(g_ + (.05 if g_ >= 0 else -.05), i, f"p={p1:.2f} / {p2:.2f}", va="center", ha="left" if g_ >= 0 else "right", fontsize=7)
ax[0].set_xlabel("Hedges g (finalist - other)"); ax[0].set_title("Fig 21a. Effect sizes (orange = primary); text = team p / block p")
ax[1].scatter(cmp.p_team, cmp.p_block, c=["C1" if f == "primary" else "gray" for f in cmp.family])
for _, r in cmp.iterrows():
    if r.p_team < .2 or r.family == "primary": ax[1].annotate(r.feature, (r.p_team, r.p_block), fontsize=7)
ax[1].plot([0, 1], [0, 1], "k--", lw=.8); ax[1].axhline(.05, color="r", lw=.6); ax[1].axvline(.05, color="r", lw=.6)
ax[1].set_xlabel("team-level exact permutation p"); ax[1].set_ylabel("mentor-group block permutation p"); ax[1].set_title("Fig 21b. Team-level vs block permutation p")
save("fig21_effect_sizes")

# %% [markdown]
# ## 9. RQ4: 지표의 타당도와 강건성
# ### 9-1. 영 기준선 (null baseline)
# - **수렴도 화자 섞기**: 팀×단계 안에서 학생 발화의 화자 레이블을 200번 섞어 수렴도의 무작위 분포를 만듭니다. 관측값이 이 분포의 95%를 넘으면, 학생마다 "자기 말투·관심사"가 뚜렷해 실제 수렴은 우연보다 **낮다**는 뜻이고, 그보다 크면 우연보다 높다는 뜻입니다.
# - **drift 단계 섞기·반분 기준선**: 팀 안에서 단계 레이블을 섞은 drift, 그리고 한 단계를 무작위로 반으로 나눴을 때의 거리(측정 잡음)와 관측 drift를 비교합니다.

# %%
rows = []
for (t, p), g in units[units.role == "student"].groupby(["team", "phase6"]):
    sp = g.speaker.values; keep = pd.Series(sp).map(pd.Series(sp).value_counts()) >= 2
    g = g[keep.values]; sp = g.speaker.values
    if len(set(sp)) < 2: continue
    obs = convergence([g.index.values[sp == s] for s in set(sp)])
    null = []
    for _ in range(200):
        sh = RNG.permutation(sp); null.append(convergence([g.index.values[sh == s] for s in set(sh)]))
    rows.append(dict(team=t, phase6=p, obs=obs, null_mean=np.mean(null), null_lo=np.percentile(null, 2.5), null_hi=np.percentile(null, 97.5), n_units=len(g)))
nullc = pd.DataFrame(rows); nullc["below_null"] = nullc.obs < nullc.null_lo; nullc["above_null"] = nullc.obs > nullc.null_hi
nullc.round(4).to_csv(RES / "null_convergence_speaker_shuffle.csv", index=False)
print("team-phase cells:", len(nullc), "| below null 95%:", int(nullc.below_null.sum()), "| above:", int(nullc.above_null.sum()))
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
o = nullc.sort_values("obs").reset_index(drop=True)
ax[0].fill_between(o.index, o.null_lo, o.null_hi, color="lightgray", label="speaker-shuffle 95%")
ax[0].plot(o.index, o.null_mean, "k.", ms=3, label="null mean"); ax[0].plot(o.index, o.obs, "ro", ms=4, label="observed")
ax[0].legend(); ax[0].set_xlabel("team x phase cell (sorted)"); ax[0].set_title("Fig 22a. Convergence vs speaker-shuffle null")
ax[1].scatter(o.n_units, o.obs - o.null_mean); ax[1].axhline(0, color="k"); ax[1].set_xlabel("student units in cell"); ax[1].set_ylabel("observed - null mean")
ax[1].set_title("Fig 22b. Convergence excess over null vs cell size")
save("fig22_null_convergence")

# %% [markdown]
# ### 9-1-B. drift 기준선: 두 가지 정의 (v2에서 바꿈)
# - v1은 (b) 인접 두 단계 풀링 기준선의 97.5%만 써서 "47개 전이 중 33개(70%)가 기준선을 넘었고 P3→P4는 모든 팀이 넘었다"고 썼습니다. 이 수치는 **기준선 정의에 따라 크게 달라지므로** 두 정의를 모두 보고합니다.
# - 셀 기준: 양쪽 단계 모두 5단위 이상, 순열 200회. "기준선 초과" = z > 2.

# %%
dz_all = drift_z(units, E)
dz_all.round(4).to_csv(RES / "null_drift.csv", index=False)
tab = dz_all.groupby("transition").agg(cells=("obs", "size"), mean_drift=("obs", "mean"), mean_z_team=("z_team", "mean"), mean_z_pair=("z_pair", "mean"),
                                        z2_team=("z_team", lambda s: int((s > 2).sum())), z2_pair=("z_pair", lambda s: int((s > 2).sum())))
print(tab.round(2).to_string())
print("all transitions: cells %d | z>2 team-shuffle %d (%.0f%%) | z>2 pair-pooled %d (%.0f%%)" % (len(dz_all), (dz_all.z_team > 2).sum(), 100 * (dz_all.z_team > 2).mean(), (dz_all.z_pair > 2).sum(), 100 * (dz_all.z_pair > 2).mean()))
tab.round(3).to_csv(RES / "drift_baselines_by_transition.csv")
fig, ax = plt.subplots(1, 2, figsize=(14, 5))
ax[0].scatter(dz_all.z_pair, dz_all.z_team); ax[0].axhline(2, color="r", lw=.8); ax[0].axvline(2, color="r", lw=.8)
ax[0].set_xlabel("z vs adjacent-pair pooled shuffle (b)"); ax[0].set_ylabel("z vs whole-team phase shuffle (a)"); ax[0].set_title("Fig 23a. Drift z under two baselines (team x transition)")
tab[["z2_team", "z2_pair", "cells"]].plot(kind="bar", ax=ax[1]); ax[1].set_ylabel("number of teams"); ax[1].set_title("Fig 23b. Teams with drift z > 2, by transition and baseline")
save("fig23_null_drift")

# %%
zt = dz_all.pivot(index="team", columns="transition", values="z_team").reindex(TEAMS)
plt.figure(figsize=(8, 5)); plt.imshow(zt.values.astype(float), cmap="coolwarm", vmin=-4, vmax=4, aspect="auto")
plt.xticks(range(zt.shape[1]), zt.columns); plt.yticks(range(len(TEAMS)), [t + (" *" if FINAL.get(t) else "") for t in TEAMS]); plt.colorbar(label="z (whole-team shuffle)")
for i in range(zt.shape[0]):
    for j in range(zt.shape[1]):
        v = zt.values[i, j]
        if not np.isnan(v): plt.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=7)
plt.title("Fig 27. Drift z per team and transition (blank = <5 units; * = finalist)")
save("fig27_drift_z_heatmap")

# %%
cz_all = conv_z(units, E)
cz_all.round(4).to_csv(RES / "convergence_z_cells.csv", index=False)
print("convergence z cells:", len(cz_all), "| z < -2:", int((cz_all.z < -2).sum()), "| z > 2:", int((cz_all.z > 2).sum()))
print(cz_all.groupby("phase6").agg(cells=("z", "size"), raw=("obs", "mean"), z=("z", "mean"), below=("z", lambda s: int((s < -2).sum()))).round(2).to_string())
plt.figure(figsize=(8, 5))
for f in (0, 1):
    d = cz_all[cz_all.team.map(lambda t: FINAL.get(t, 0)) == f]
    plt.scatter(d.phase6.map(PHASES.index) + (.1 if f else -.1), d.z, c="C1" if f else "C0", label="finalist" if f else "other")
plt.axhline(0, color="k", lw=.8); plt.axhline(-2, color="r", lw=.6); plt.axhline(2, color="r", lw=.6)
plt.xticks(range(6), PHASES); plt.ylabel("convergence z (speaker-shuffle)"); plt.legend()
plt.title("Fig 28. Convergence z per team x phase (students with >= 3 units)")
save("fig28_convergence_z")

# %% [markdown]
# ### 9-2. 발화 길이 통제
# 짧은 맞장구가 많은 학생은 centroid가 흔들려 수렴도가 낮게 나올 수 있습니다. (1) 팀×단계 수렴도와 평균 토큰 수의 상관을 보고, (2) 5–80 토큰 발화만 남긴 **길이 맞춤 하위 표본**에서 수렴도를 다시 계산합니다.

# %%
mt = units[units.role == "student"].groupby(["team", "phase6"]).n_tokens.mean().rename("mean_tokens").reset_index()
lc = cv.rename(columns={"period": "phase6"}).merge(mt, on=["team", "phase6"]).dropna()
um = units[(units.n_tokens >= 5) & (units.n_tokens <= 80)]
cv_len = conv_table(um).rename(columns={"period": "phase6", "conv": "conv_lenmatched"})
lc = lc.merge(cv_len[["team", "phase6", "conv_lenmatched"]], on=["team", "phase6"], how="left")
r1 = stats.spearmanr(lc.conv, lc.mean_tokens); r2 = stats.spearmanr(lc.conv, lc.conv_lenmatched, nan_policy="omit")
print(f"rho(conv, mean tokens) = {r1[0]:.2f} (p={r1[1]:.3f}); rho(conv, length-matched conv) = {r2[0]:.2f}")
fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
ax[0].scatter(lc.mean_tokens, lc.conv); ax[0].set_xscale("log"); ax[0].set_xlabel("mean student tokens per unit"); ax[0].set_ylabel("convergence")
ax[0].set_title(f"Fig 24a. Convergence vs utterance length (rho={r1[0]:.2f})")
ax[1].scatter(lc.conv, lc.conv_lenmatched); ax[1].plot([-.1, .8], [-.1, .8], "k--"); ax[1].set_xlabel("convergence (all units)"); ax[1].set_ylabel("convergence (5-80 tokens only)")
ax[1].set_title(f"Fig 24b. Length-matched re-computation (rho={r2[0]:.2f})")
save("fig24_length_control")

# %% [markdown]
# ### 9-3. 민감도 분석: 자료 처리·역할·모델 (v2에서 확대)
# 주지표 5개와 상호성을 아래 조건에서 다시 계산하고, 결선–비결선 Hedges g, 팀 단위 p, 블록 p가 유지되는지 봅니다 (순열 100회로 줄여 계산).
# 1. 기본 (e5, 붙여넣은 로그 제외, 링크 전용 메시지 포함, H1_S5 = 학생)
# 2. H1_S5를 교사로 분류
# 3. 붙여넣은 로그(1,000토큰 이상 단위) 포함
# 4. 링크 전용 메시지(URL·멘션만 있는 메시지) 제외
# 5. 인사·맞장구 제거 (규칙 필터 F2, `src/phatic.py`; 메시지 단위에서 제거한 뒤 다시 5분 병합)
# 6. 다른 모델 (paraphrase-multilingual-MiniLM-L12-v2)
# 7. 영어 발화만 (lang = en)

# %%
import sys; sys.path.insert(0, str(ROOT / "src"))
from phatic import Filter
F2 = Filter("f2")
def variant(m, keep_pasted=False):
    u = make_units(m); u = u if keep_pasted else u[u.n_tokens < PASTE_MAX].reset_index(drop=True)
    u["words"] = u.text.map(content_words); return u
m_f2 = msg.copy(); m_f2["message"] = [F2.apply(s)[0] for s in m_f2.message]; m_f2 = m_f2[m_f2.message.str.strip() != ""]
conds = {"base": (units, E)}
u_h1 = units.copy(); u_h1.loc[u_h1.speaker == "H1_S5", "role"] = "teacher"; conds["H1_S5 as teacher"] = (u_h1, E)
u_p = variant(msg, keep_pasted=True); conds["pasted logs included"] = (u_p, center(embed(u_p.text.tolist())))
u_l = variant(msg[~msg.link_only]); conds["link-only dropped"] = (u_l, center(embed(u_l.text.tolist())))
u_f = variant(m_f2); conds["phatic removed (F2)"] = (u_f, center(embed(u_f.text.tolist())))
conds["MiniLM model"] = (units, center(embed(units.text.tolist(), "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")))
u_e = units[units.lang == "en"].reset_index(drop=True); E_e = E[units.lang.values == "en"]; conds["English-only units"] = (u_e, E_e / np.linalg.norm(E_e, axis=1, keepdims=True))
for k, (u, _) in conds.items(): print(f"{k}: {len(u)} units")
SKEY = PRIMARY + ["reciprocity"]
sens = {k: team_features(u, Em, n_perm=100, full=False)[SKEY] for k, (u, Em) in conds.items()}
G = pd.DataFrame({k: [hedges_g(v.loc[H, c].values[y == 1], v.loc[H, c].values[y == 0]) for c in SKEY] for k, v in sens.items()}, index=SKEY)
PT = pd.DataFrame({k: [perm_p(v.loc[H, c].values, ALL_SPLITS) for c in SKEY] for k, v in sens.items()}, index=SKEY)
PB = pd.DataFrame({k: [perm_p(v.loc[H, c].values, BLOCK_SPLITS) for c in SKEY] for k, v in sens.items()}, index=SKEY)
G.round(3).to_csv(RES / "sensitivity_hedges_g.csv"); PT.round(3).to_csv(RES / "sensitivity_p_team.csv"); PB.round(3).to_csv(RES / "sensitivity_p_block.csv")
fig, ax = plt.subplots(1, 3, figsize=(20, 4.5))
for a, M, ttl, cm, lo, hi in [(ax[0], G, "Fig 25a. Hedges g (finalist - other)", "coolwarm", -2, 2), (ax[1], PT, "Fig 25b. Team-level exact p", "viridis_r", 0, 1), (ax[2], PB, "Fig 25c. Mentor-group block p", "viridis_r", 0, 1)]:
    im = a.imshow(M.values.astype(float), cmap=cm, aspect="auto", vmin=lo, vmax=hi)
    a.set_xticks(range(M.shape[1])); a.set_xticklabels(M.columns, rotation=30, ha="right", fontsize=8); a.set_yticks(range(M.shape[0])); a.set_yticklabels(M.index, fontsize=8)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]): a.text(j, i, f"{M.values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    a.set_title(ttl); plt.colorbar(im, ax=a)
save("fig25_sensitivity")
print("Hedges g\n", G.round(2).to_string()); print("team p\n", PT.round(3).to_string()); print("block p\n", PB.round(3).to_string())
for k in ["link-only dropped", "pasted logs included"]:
    print(k, "- rank agreement with base (Spearman):", {c: round(stats.spearmanr(sens["base"][c], sens[k][c], nan_policy="omit")[0], 2) for c in SKEY})

# %% [markdown]
# ### 9-4. 질적 코딩과의 일치 (대체 분석)
# 계획서는 표본 발화를 사람이 코딩(과제 조정, 아이디어 제시, 사회적 대화)해 지표와 비교하도록 되어 있습니다. **사람이 코딩한 자료가 아직 없으므로**, 투명한 키워드 사전으로 세 범주를 자동 표시한 뒤 지표와의 관계를 봅니다. 이것은 질적 코딩을 대신할 수 없고, 코딩 지침 초안과 표본 추출 틀을 만드는 예비 단계입니다.

# %%
CODES = {
    "coordination": r"\b(meet|meeting|zoom|google meet|schedule|deadline|tomorrow|today|tonight|time|kst|submit|submission|upload|due|join|link|when|available|reminder|attend|presentation|slide|poster|role|assign)\w*",
    "idea_task": r"\b(app|feature|function|design|idea|user|data|code|coding|github|api|database|login|screen|ui|prototype|model|ai|problem|solution|proposal|build|test|bug|flutter|android|figma|page|button)\w*",
    "social": r"\b(hi|hello|hey|thanks?|thank you|haha+|lol|congrat\w*|welcome|sorry|good job|great|nice|awesome|bye|good night|good morning|wow)\b|[\U0001F300-\U0001FAFF]",
}
for k, p in CODES.items(): units["code_" + k] = units.text.str.lower().str.contains(p, regex=True)
cc = units[units.team.isin(H)].groupby(["team", "phase6"])[["code_coordination", "code_idea_task", "code_social"]].mean().reset_index()
cc = cc.merge(cv.rename(columns={"period": "phase6"}), on=["team", "phase6"]).merge(
    al.groupby(["team", "phase6"]).sem_excess.mean().reset_index(), on=["team", "phase6"], how="left").dropna(subset=["conv"])
fig, ax = plt.subplots(1, 3, figsize=(16, 4.3))
pd.crosstab(units.phase6, units.code_social, normalize="index")[True].plot(marker="o", ax=ax[0], label="social")
pd.crosstab(units.phase6, units.code_coordination, normalize="index")[True].plot(marker="o", ax=ax[0], label="coordination")
pd.crosstab(units.phase6, units.code_idea_task, normalize="index")[True].plot(marker="o", ax=ax[0], label="idea/task")
ax[0].legend(); ax[0].set_title("Fig 26a. Keyword-coded share by phase (all teams)")
ccor = pd.DataFrame({m: [stats.spearmanr(cc[c], cc[m], nan_policy="omit")[0] for c in ["code_coordination", "code_idea_task", "code_social"]] for m in ["conv", "sem_excess"]},
                    index=["coordination", "idea_task", "social"])
ccor.plot(kind="bar", ax=ax[1]); ax[1].axhline(0, color="k"); ax[1].set_title("Fig 26b. Spearman rho: code share vs metric (team x phase)")
ax[2].scatter(cc.code_social, cc.conv); ax[2].set_xlabel("share of social units"); ax[2].set_ylabel("convergence"); ax[2].set_title("Fig 26c. Social talk vs convergence")
save("fig26_keyword_coding")
print(ccor.round(2)); ccor.round(3).to_csv(RES / "keyword_code_vs_metrics.csv")
# 사람 코딩용 표본 틀 (본문 없음: 단위 번호·팀·단계·화자 역할만) - 층화 표본 200개
samp = units[units.team.isin(H)].sample(frac=1, random_state=0).groupby(["team", "phase6"]).head(4).sort_index()
samp[["team", "phase6", "role", "code_coordination", "code_idea_task", "code_social"]].to_csv(RES / "coding_sample_frame.csv")
print("coding sample frame:", len(samp), "units")

# %% [markdown]
# ## 10. 요약표
# 아래 표는 문서(`분석_설명자료.md`)의 핵심 결과 문단과 같은 값을 출력합니다.

# %%
print("RQ3 primary measures:")
print(cmp[cmp.family == "primary"][["feature", "finalist_mean", "other_mean", "hedges_g", "p_team", "p_block", "bh_q_team", "bh_q_block", "spearman_award", "n_teams"]].round(3).to_string(index=False))
print("\nRQ3 exploratory, top 6 by |g|:")
ex = cmp[cmp.family == "exploratory"]; print(ex.reindex(ex.hedges_g.abs().sort_values(ascending=False).index).head(6)[["feature", "finalist_mean", "other_mean", "hedges_g", "p_team", "p_block", "bh_q_team"]].round(3).to_string(index=False))
print("\nmean drift by transition (all teams, raw):"); print(drift.mean().round(3).to_string())
print("\nmean student-mentor distance by phase:"); print(smd.mean().round(3).to_string())
print("\nmean convergence by phase (H teams):"); print(cvp.loc[H].mean().round(3).to_string())
print("\nalignment overall: sem adjacent %.3f vs surrogate %.3f; lex %.3f vs %.3f" % (al.sem_adj.mean(), al.sem_sur.mean(), al.lex.mean(), al.lex_sur.mean()))

# %% [markdown]
# ## 11. 개인정보 점검
# - 실명 문자열 검사는 비공개 이름표가 필요하므로 이 노트북 밖의 `src/make_pseudo_data.py`에서 합니다 (자료 파일·결과 CSV·문서 대상, 이름 자체는 출력하지 않고 건수만 셈).
# - 여기서는 결과 CSV에 대화 본문 열이 들어가지 않았는지만 확인합니다.

# %%
bad = [f.name for f in RES.glob("*.csv") if {"text", "message"} & set(pd.read_csv(f, nrows=1).columns)]
print("result CSVs:", len(list(RES.glob("*.csv"))), "| CSVs with a text/message column:", bad)

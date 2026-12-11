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

# %%
import re, itertools, warnings
from pathlib import Path
import numpy as np, pandas as pd, matplotlib.pyplot as plt, networkx as nx
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
warnings.filterwarnings("ignore")
ROOT = Path("/workspace/eicon_analysis")
FIG, RES, PRIV, DATA = ROOT / "figures", ROOT / "results", ROOT / "private", ROOT / "data"
for d in (FIG, RES, DATA): d.mkdir(exist_ok=True)
plt.rcParams["figure.dpi"] = 100
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]  # 토픽 단어에 한글이 섞여 있어 한글 글꼴 지정
plt.rcParams["axes.unicode_minus"] = False
RNG = np.random.default_rng(42)
def save(name):
    plt.tight_layout(); plt.savefig(FIG / f"{name}.png", dpi=130); plt.show()

H = [f"H{i}" for i in range(1, 11)]
TEAMS = H + ["M5"]
# 공식 수상 결과 (출처: e-icon.or.kr 제15회 고등부 수상 목록 + 본선 팀 코드 공지, /workspace/eicon_chat/docs/awards/SOURCES.md)
FINAL = {"H4": 1, "H3": 1, "H10": 1, "H2": 1}           # 고등부 결선 4팀
AWARD = {"H4": 3, "H3": 2, "H10": 1, "H2": 1}           # 1등=3, 2등=2, 3등=1, 그 외 0
PHASES = ["P0", "P1", "P2", "P3", "P4", "P5"]
BOUNDS = pd.to_datetime(["2025-07-07", "2025-07-14", "2025-07-21", "2025-08-04", "2025-08-08"])
CUTOFF = pd.Timestamp("2025-08-08 12:00")                # 결선 발표 공지 이전 (RQ3 비교에 사용)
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
# - 입력: 사용자가 첨부한 WhatsApp `.txt` 11개와 Telegram `.html` 2개 (H2·H6은 두 플랫폼을 합침).
# - 같은 내용의 파일이 폴더에 다른 해시 이름으로 여러 번 들어 있어 md5로 중복을 제거했습니다 (`results/file_dedup_log.csv`).
# - 412바이트 파일(64ac…)은 메타데이터가 아니라 **내용이 없는 H2 WhatsApp 내보내기**(방 개설 안내 3줄)입니다. H2의 실제 대화는 Telegram에 있습니다.
# - 파싱·가명화는 `src/parse_chats.py`(이전 e-ICON 작업의 파서와 비공개 이름표 재사용)로 했고, 시스템 메시지·미디어·삭제 메시지는 뺐습니다. 본문 안의 이름·URL·이메일·전화번호도 가명이나 자리표시로 바꿨습니다.
# - 시간 구분은 두 가지입니다: 연구계획서의 6단계(P0–P5)와 과제 설명의 온라인/오프라인 구분(pre, online 7/7–8/1, gap 8/2–3, offline 8/4–8/8, post).

# %%
print(pd.read_csv(RES / "file_dedup_log.csv").to_string(index=False))
msg = pd.read_parquet(PRIV / "messages.parquet")
msg = msg.rename(columns={"sender": "speaker", "text": "message"})
msg["role"] = msg.role.replace({"mentor_lang": "mentor", "mentor_tech": "mentor", "staff": "mentor"})
msg["league"] = np.where(msg.team == "M5", "Middle", "High")
msg["finalist"] = msg.team.map(FINAL).fillna(0).astype(int)
msg["award_level"] = msg.team.map(AWARD).fillna(0).astype(int)
msg["phase6"] = msg.timestamp.map(phase6)
msg["phase"] = msg.timestamp.map(phase_io)
msg["week"] = ((msg.timestamp - pd.Timestamp("2025-07-07")).dt.days // 7 + 1).clip(0, 6)
msg["date"] = msg.timestamp.dt.normalize()
cols = ["team", "league", "platform", "timestamp", "date", "week", "phase", "phase6", "speaker", "role", "message", "lang", "n_tokens", "finalist", "award_level"]
msg = msg[cols].sort_values(["team", "timestamp"]).reset_index(drop=True)
msg.to_csv(DATA / "eicon_messages_clean.csv", index=False)
print(len(msg), "messages;", msg.speaker.nunique(), "speakers")
print(msg.groupby(["team"]).agg(messages=("message", "size"), speakers=("speaker", "nunique"), first=("date", "min"), last=("date", "max")).to_string())
print(pd.crosstab(msg.team, msg.role))

# %% [markdown]
# ### 1-B. 발화 단위 만들기
# 계획서대로 **같은 화자가 5분 안에 연달아 보낸 메시지를 하나의 발화 단위**로 합칩니다. 이후 임베딩 분석은 모두 이 단위로 합니다.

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
units = make_units(msg)
print(len(msg), "messages ->", len(units), "units")
print(units.groupby(["team", "role"]).size().unstack(fill_value=0))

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
ms = units.groupby(["team", "phase6"]).role.apply(lambda r: (r == "mentor").mean()).unstack()
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
for t in TEAMS:
    if t in gp.index: ax[0].plot(gp.columns, gp.loc[t], style(t), marker="o", label=t)
    ax[1].plot(ms.columns, ms.loc[t], style(t), marker="o", label=t)
for f, lab in [(1, "finalist mean"), (0, "other mean")]:
    ax[1].plot(ms.columns, ms.loc[[t for t in H if FINAL.get(t, 0) == f]].mean(), "k-" if f else "k:", lw=3, label=lab)
ax[0].set_title("Fig 7a. Student Gini by phase"); ax[1].set_title("Fig 7b. Mentor share of units by phase (RQ2)")
ax[1].legend(ncol=2, fontsize=7)
save("fig07_balance_by_phase")
gp.round(3).to_csv(RES / "gini_by_phase.csv"); ms.round(3).to_csv(RES / "mentor_share_by_phase.csv")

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
# - **평균 중심화**: e5 임베딩은 서로 무관한 문장도 코사인이 높게 나오는 비등방성이 있어(Ethayarajh, 2019) 전체 평균 벡터를 빼고 다시 정규화합니다. 그래서 코사인이 음수일 수 있습니다.
# - 임베딩은 이 컴퓨터에서만 계산했고 외부로 보내지 않았습니다.

# %%
from sentence_transformers import SentenceTransformer
import os, hashlib
os.environ.setdefault("HF_HOME", "/workspace/eicon_chat/cache/hf")
def embed(texts, model="intfloat/multilingual-e5-base"):
    key = hashlib.md5(("|".join(texts) + model).encode()).hexdigest()[:12]
    f = PRIV / f"emb_{key}.npy"
    if f.exists(): return np.load(f)
    m = SentenceTransformer(model, device="cpu")
    pre = "query: " if "e5" in model else ""
    e = m.encode([pre + t[:2000] for t in texts], batch_size=32, normalize_embeddings=True, show_progress_bar=False)
    np.save(f, e); return e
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
al.drop(columns="ts").to_csv(PRIV / "alignment_pairs.csv", index=False)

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
# - **결과 누설을 막으려고 2025-08-08 12:00(결선 발표 공지) 이전 자료만으로** 팀 특징을 다시 계산합니다.
# - 검정: 10팀 중 4팀을 고르는 **모든 210가지 배치에 대한 정확 순열검정**(평균 차이, 양측), Hedges g, 다중비교 BH q. 수상 등급(1등 3점 … 비수상 0점)과는 Spearman ρ(순열 10,000회).
# - n = 10이므로 g가 커도 신뢰구간이 매우 넓습니다. 결과는 가설 생성용입니다.

# %%
def team_features(u, Emat, cutoff=CUTOFF):
    u = u[(u.timestamp < cutoff) & u.team.isin(H)]
    s = u[u.role == "student"]
    f = pd.DataFrame(index=H)
    f["units_total"] = u.groupby("team").size()
    f["student_units_per_student"] = s.groupby("team").size() / s.groupby("team").speaker.nunique()
    f["active_days"] = u.groupby("team").timestamp.apply(lambda x: x.dt.normalize().nunique())
    f["offline_share"] = u.groupby("team").phase.apply(lambda x: (x == "offline").mean())
    f["mentor_share"] = u.groupby("team").role.apply(lambda r: (r == "mentor").mean())
    f["student_gini"] = s.groupby("team").speaker.value_counts().groupby(level=0).apply(gini)
    f["student_entropy"] = s.groupby("team").speaker.value_counts().groupby(level=0).apply(norm_entropy)
    c = {}; 
    for (t, p), g in u.groupby(["team", "phase6"]):
        if len(g) >= MIN_UNITS: c[(t, p)] = centroid(Emat[g.index])
    f["mean_drift"] = [np.nanmean([cosd(c[(t, a)], c[(t, b)]) for a, b in zip(PHASES, PHASES[1:]) if (t, a) in c and (t, b) in c] or [np.nan]) for t in H]
    sm = []
    for t in H:
        g = u[u.team == t]; st, me = g[g.role == "student"], g[g.role == "mentor"]
        sm.append(cosd(centroid(Emat[st.index]), centroid(Emat[me.index])) if len(st) >= 3 and len(me) >= 3 else np.nan)
    f["student_mentor_dist"] = sm
    cvt = conv_table(u, Emat)
    f["convergence_mean"] = cvt.groupby("team").conv.mean()
    w = conv_table(u, Emat, by="week").dropna()
    f["convergence_slope_week"] = w.groupby("team").apply(lambda d: np.polyfit(d.period, d.conv, 1)[0] if len(d) >= 3 else np.nan)
    stage = u.assign(stage=u.phase6.map({"P1": "I", "P2": "I", "P3": "X", "P4": "X"})).dropna(subset=["stage"])
    ddd = {}
    for (t, p), g in stage.groupby(["team", "stage"]):
        cc = convergence([g2.index.values for _, g2 in g.groupby("speaker") if len(g2) >= 2], Emat); ddd[(t, p)] = 1 - cc
    f["dd_ideation_minus_execution"] = [ddd.get((t, "I"), np.nan) - ddd.get((t, "X"), np.nan) for t in H]
    a = alignment(u, Emat)
    f["sem_alignment_excess"] = a.groupby("team").sem_excess.mean()
    f["lex_alignment_excess"] = a.groupby("team").lex_excess.mean()
    f["lexical_knowledge_conv"] = jaccard_conv(u).mean(1)
    return f
feat = team_features(units, E)
feat = feat.join(net[["density", "reciprocity", "centralization", "student_student_share"]])
feat["finalist"] = [FINAL.get(t, 0) for t in feat.index]; feat["award_level"] = [AWARD.get(t, 0) for t in feat.index]
feat.round(4).to_csv(RES / "team_features_precutoff.csv"); print(feat.round(3).to_string())
# 네트워크 지표는 전체 기간 기준 (결과 발표 뒤 축하 메시지 몇 건이 포함될 수 있음)

# %%
def hedges_g(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    na, nb = len(a), len(b)
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    return (a.mean() - b.mean()) / sp * (1 - 3 / (4 * (na + nb) - 9))
def perm_exact(x, y):
    x = np.asarray(x, float); ok = ~np.isnan(x); x, y = x[ok], np.asarray(y)[ok]
    obs = x[y == 1].mean() - x[y == 0].mean(); k = int(y.sum()); n = len(x)
    diffs = [x[list(c)].mean() - np.delete(x, list(c)).mean() for c in itertools.combinations(range(n), k)]
    return float(np.mean(np.abs(diffs) >= abs(obs) - 1e-12))
def spearman_perm(x, y, n=10000, rng=np.random.default_rng(1)):
    x, y = np.asarray(x, float), np.asarray(y, float); ok = ~np.isnan(x); x, y = x[ok], y[ok]
    r = stats.spearmanr(x, y)[0]; null = [stats.spearmanr(x, rng.permutation(y))[0] for _ in range(n)]
    return r, float(np.mean(np.abs(null) >= abs(r) - 1e-12))
def bh(p):
    p = np.asarray(p); o = np.argsort(p); q = p[o] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty_like(q); out[o] = np.minimum(q, 1); return out
FEATS = [c for c in feat.columns if c not in ("finalist", "award_level")]
cmp_rows = []
for c in FEATS:
    x = feat[c].values; y = feat.finalist.values
    r, pr = spearman_perm(x, feat.award_level.values)
    cmp_rows.append(dict(feature=c, finalist_mean=np.nanmean(x[y == 1]), other_mean=np.nanmean(x[y == 0]), hedges_g=hedges_g(x[y == 1], x[y == 0]),
                         perm_p=perm_exact(x, y), spearman_award=r, spearman_p=pr, n_teams=int((~np.isnan(x)).sum())))
cmp = pd.DataFrame(cmp_rows); cmp["bh_q"] = bh(cmp.perm_p.values)
cmp = cmp.sort_values("hedges_g"); cmp.round(4).to_csv(RES / "rq3_finalist_comparison.csv", index=False)
print(cmp.round(3).to_string(index=False))

# %%
n = len(FEATS); cols_ = 5; rows_ = int(np.ceil(n / cols_))
fig, axes = plt.subplots(rows_, cols_, figsize=(17, 3.2 * rows_))
for a, c in zip(axes.flat, FEATS):
    for f in (0, 1):
        v = feat[feat.finalist == f][c]
        a.scatter(np.full(len(v), f) + RNG.uniform(-.08, .08, len(v)), v, c="C1" if f else "C0")
        for t, val in v.items(): a.annotate(t, (f + .1, val), fontsize=7)
    r = cmp.set_index("feature").loc[c]
    a.set_xticks([0, 1]); a.set_xticklabels(["other", "finalist"]); a.set_xlim(-.4, 1.6)
    a.set_title(f"{c}\ng={r.hedges_g:.2f}, p={r.perm_p:.3f}", fontsize=9)
for a in axes.flat[n:]: a.axis("off")
fig.suptitle("Fig 20. Team features, finalist vs other (High league, data before 8/8 12:00; exact permutation p)")
save("fig20_rq3_strips")

# %%
fig, ax = plt.subplots(1, 2, figsize=(14, 6))
ax[0].barh(cmp.feature, cmp.hedges_g, color=["C3" if p < .05 else "gray" for p in cmp.perm_p]); ax[0].axvline(0, color="k")
ax[0].set_xlabel("Hedges g (finalist - other)"); ax[0].set_title("Fig 21a. Effect sizes (red = exact perm p < .05, uncorrected)")
c2 = cmp.sort_values("spearman_award")
ax[1].barh(c2.feature, c2.spearman_award, color=["C3" if p < .05 else "gray" for p in c2.spearman_p]); ax[1].axvline(0, color="k")
ax[1].set_xlabel("Spearman rho with award level"); ax[1].set_title("Fig 21b. Rank correlation with award level")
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

# %%
rows = []
for t in TEAMS:
    g = units[units.team == t]
    for a, b in zip(PHASES, PHASES[1:]):
        ia, ib = g[g.phase6 == a].index.values, g[g.phase6 == b].index.values
        if len(ia) < 6 or len(ib) < 6: continue
        obs = cosd(centroid(E[ia]), centroid(E[ib])); both = np.r_[ia, ib]
        sh = [cosd(centroid(E[x[:len(ia)]]), centroid(E[x[len(ia):]])) for x in (RNG.permutation(both) for _ in range(200))]
        half = []
        for _ in range(100):
            x = RNG.permutation(ib); half.append(cosd(centroid(E[x[:len(x) // 2]]), centroid(E[x[len(x) // 2:]])))
        rows.append(dict(team=t, transition=f"{a}->{b}", obs=obs, shuffle_mean=np.mean(sh), shuffle_hi=np.percentile(sh, 97.5), split_half=np.mean(half), n_a=len(ia), n_b=len(ib)))
nulld = pd.DataFrame(rows); nulld["above_shuffle"] = nulld.obs > nulld.shuffle_hi
nulld.round(4).to_csv(RES / "null_drift.csv", index=False)
print("transitions:", len(nulld), "| drift above phase-shuffle 97.5%:", int(nulld.above_shuffle.sum()), "| obs > split-half:", int((nulld.obs > nulld.split_half).sum()))
plt.figure(figsize=(8, 6))
plt.scatter(nulld.shuffle_mean, nulld.obs, c=["C3" if v else "gray" for v in nulld.above_shuffle], label="obs vs shuffle mean")
plt.scatter(nulld.split_half, nulld.obs, marker="x", c="C0", label="obs vs split-half (x)")
lim = [0, max(nulld.obs.max(), nulld.split_half.max()) * 1.05]; plt.plot(lim, lim, "k--")
plt.xlabel("baseline distance"); plt.ylabel("observed drift"); plt.legend()
plt.title("Fig 23. Phase drift vs phase-shuffle and split-half baselines (red = above 97.5% of shuffle)")
save("fig23_null_drift")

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
# ### 9-3. 민감도 분석
# 핵심 팀 지표(수렴도, drift, 학생–멘토 거리, 의미 정렬, 참여량)를 다섯 조건에서 다시 계산하고, 결선팀–비결선팀 Hedges g가 유지되는지 봅니다.
# 1. 기본 (e5, 원문, 최소 2단위)
# 2. 인사·맞장구 제거 (F2 규칙 필터: 기존 e-ICON 작업의 `phatic.py`, 메시지 단위에서 제거한 뒤 다시 5분 병합)
# 3. 최소 발화 기준 강화 (학생별 5단위 이상)
# 4. 다른 모델 (paraphrase-multilingual-MiniLM-L12-v2)
# 5. 영어 발화만 (lang = en). 계획서의 DeepL 번역본 비교는 이번에 하지 않았습니다(아래 한계 참고).

# %%
import sys; sys.path.insert(0, "/workspace/eicon_chat/src")
from phatic import Filter
F2 = Filter("f2")
m2 = msg.copy(); m2["message"] = [F2.apply(s)[0] for s in m2.message]; m2 = m2[m2.message.str.strip() != ""]
u2 = make_units(m2); E2 = center(embed(u2.text.tolist()))
print("phatic F2: messages", len(msg), "->", len(m2), "| units", len(units), "->", len(u2))
E3 = center(embed(units.text.tolist(), "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"))
u5 = units[units.lang == "en"].reset_index(drop=True); E5 = E[units.lang.values == "en"]; E5 = E5 / np.linalg.norm(E5, axis=1, keepdims=True)
KEY = ["convergence_mean", "mean_drift", "student_mentor_dist", "sem_alignment_excess", "student_units_per_student", "student_gini"]
conds = {"base e5": (units, E), "phatic removed (F2)": (u2.assign(words=u2.text.map(content_words)), E2),
         "MiniLM model": (units, E3), "English-only units": (u5, E5)}
sens = {}
for name, (u, Em) in conds.items():
    sens[name] = team_features(u, Em)[KEY]
_conv_min5 = conv_table(units[units.timestamp < CUTOFF], E, min_units=5)
sens["min 5 units/student"] = sens["base e5"].copy(); sens["min 5 units/student"]["convergence_mean"] = _conv_min5[_conv_min5.team.isin(H)].groupby("team").conv.mean()
y = np.array([FINAL.get(t, 0) for t in H])
G = pd.DataFrame({k: [hedges_g(v.loc[H, c].values[y == 1], v.loc[H, c].values[y == 0]) for c in KEY] for k, v in sens.items()}, index=KEY)
RHO = pd.DataFrame({k: [stats.spearmanr(sens["base e5"][c], v[c], nan_policy="omit")[0] for c in KEY] for k, v in sens.items()}, index=KEY)
G.round(3).to_csv(RES / "sensitivity_hedges_g.csv"); RHO.round(3).to_csv(RES / "sensitivity_rank_agreement.csv")
fig, ax = plt.subplots(1, 2, figsize=(15, 4.5))
for a, M, ttl, cm in [(ax[0], G, "Fig 25a. Hedges g (finalist - other) across conditions", "coolwarm"), (ax[1], RHO, "Fig 25b. Spearman rho of team values vs base", "viridis")]:
    im = a.imshow(M.values.astype(float), cmap=cm, aspect="auto", vmin=-2 if cm == "coolwarm" else 0, vmax=2 if cm == "coolwarm" else 1)
    a.set_xticks(range(M.shape[1])); a.set_xticklabels(M.columns, rotation=20, fontsize=8); a.set_yticks(range(M.shape[0])); a.set_yticklabels(M.index, fontsize=8)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]): a.text(j, i, f"{M.values[i, j]:.2f}", ha="center", va="center", fontsize=8)
    a.set_title(ttl); plt.colorbar(im, ax=a)
save("fig25_sensitivity")
print(G.round(2).to_string()); print(RHO.round(2).to_string())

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
print("RQ3 top effects (|g| sorted):")
print(cmp.reindex(cmp.hedges_g.abs().sort_values(ascending=False).index)[["feature", "finalist_mean", "other_mean", "hedges_g", "perm_p", "bh_q", "spearman_award", "spearman_p"]].head(10).round(3).to_string(index=False))
print("\nmean drift by transition (all teams):"); print(drift.mean().round(3).to_string())
print("\nmean student-mentor distance by phase:"); print(smd.mean().round(3).to_string())
print("\nmean convergence by phase (H teams):"); print(cvp.loc[H].mean().round(3).to_string())
print("\nalignment overall: sem adjacent %.3f vs surrogate %.3f; lex %.3f vs %.3f" % (al.sem_adj.mean(), al.sem_sur.mean(), al.lex.mean(), al.lex_sur.mean()))

# %% [markdown]
# ## 11. 개인정보 점검
# 비공개 이름표의 모든 실명·별칭이 결과 CSV와 이 노트북 출력에 나오지 않는지 확인합니다 (이름 자체는 출력하지 않고 개수만 셉니다).

# %%
from config import PEOPLE, STUDENT_ALIASES, OTHER_NAMES
names = {x for _, _, _, d, a, _ in PEOPLE for x in d + a} | {x for d in STUDENT_ALIASES.values() for k, v in d.items() for x in [k] + v} | set(OTHER_NAMES)
names = {n for n in names if len(n) >= 4}
hits = 0
for f in list(RES.glob("*.csv")):
    s = f.read_text(encoding="utf-8", errors="ignore")
    hits += sum(bool(re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", s)) for n in names)
print("name strings checked:", len(names), "| hits in results/*.csv:", hits)

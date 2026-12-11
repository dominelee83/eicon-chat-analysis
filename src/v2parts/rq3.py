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

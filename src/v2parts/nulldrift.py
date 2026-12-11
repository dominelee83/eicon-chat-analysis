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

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

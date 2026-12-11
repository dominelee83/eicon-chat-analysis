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

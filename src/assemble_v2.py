from pathlib import Path
old = open("nb_source.py", encoding="utf-8").read().split("\n")
L = lambda a, b: "\n".join(old[a - 1:b]) + "\n"
P = lambda n: open(f"v2parts/{n}", encoding="utf-8").read()
emb = P("embed.py"); i = emb.index("# %% [markdown]\n# ### 4-B"); emb_cell, helpers = emb[:i], emb[i:].replace("### 4-B. 기준선 z 함수 (다른 분석과의 비교 후 추가)", "### 1-C. 기준선 z·소표본 보정 함수 (v2에서 추가)")
setup = P("setup.py"); j = setup.index("# %% [markdown]\n# ## 1. 자료 정리")
head = L(1, 15).replace("# - 팀이 10개(고등부)뿐이므로 모든 검정은 **탐색적**입니다. p값보다 효과크기와 그림을 먼저 봐 주세요.",
 "# - 팀이 10개(고등부)뿐이므로 모든 검정은 **탐색적**입니다. p값보다 효과크기와 그림을 먼저 봐 주세요.\n# - **v2 (2026-12-11)**: 단독 실행(상대 경로, 가명 자료 파일 하나만 읽음), 팀 비교를 기준선 z로, 멘토 그룹 블록 순열 p 병기, 사전 지정 주지표 5개, 붙여넣은 로그 제외·링크 전용 메시지·H1_S5 역할 민감도를 반영했습니다. `eicon_analysis` 폴더에서 실행하세요.")
parts = [head, setup[:j], setup[j:], P("units.py"), helpers, L(102, 188), P("fig7.py"), L(203, 242), emb_cell, L(268, 466), L(468, 486), P("rq3.py"), L(588, 616), P("nulldrift.py"), L(641, 659), P("sens.py"), L(700, 729), P("tail.py")]
src = "\n".join(p.rstrip("\n") + "\n" for p in parts)
assert "/workspace/eicon_chat" not in src and "PRIV" not in src, [l for l in src.split("\n") if "PRIV" in l or "eicon_chat" in l]
open("nb_source.py", "w", encoding="utf-8").write(src); print(len(src.split("\n")), "lines")

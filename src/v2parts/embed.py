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

# %% [markdown]
# ### 4-B. 기준선 z 함수 (다른 분석과의 비교 후 추가)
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

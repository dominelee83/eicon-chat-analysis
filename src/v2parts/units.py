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

"""Phase 4: 60m recorded net by legacy_score decile. One row per mint (first labelled sighting), so repeat CANDIDATE
rows (CATE x251 ...) cannot dominate. Also split by age group, and Spearman rho (ties averaged)."""
import collections, statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval as E2, nexus_eval3 as e3
S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["mint"] in seen or s["_net"] is None or s["legacy_score"] in ("", None):
        continue
    seen.add(s["mint"]); s["_sc"] = float(s["legacy_score"]); rows.append(s)
def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2
        i = j + 1
    return r
def rho(xs, ys):
    a, b = ranks(xs), ranks(ys); ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    return num / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5
def deciles(xs, label):
    xs = sorted(xs, key=lambda s: (s["_sc"], s["sighting_id"])); n = len(xs)
    print(f"\n{label}: n={n}, Spearman rho(score, net) = {rho([s['_sc'] for s in xs], [s['_net'] for s in xs]):.3f}")
    print("decile | score range | n | mean net | hit% | big-loss%")
    means = []
    for d in range(10):
        b = xs[d * n // 10:(d + 1) * n // 10]
        m = st.mean(s["_net"] for s in b); means.append(m)
        print(f"  D{d+1:<2d}  | {b[0]['_sc']:.0f}-{b[-1]['_sc']:.0f} | {len(b)} | {m:7.2f} | {100*sum(s['_net']>0 for s in b)/len(b):4.1f} | {100*sum(s['_net']<=-20 for s in b)/len(b):4.1f}")
    ups = sum(b > a for a, b in zip(means, means[1:]))
    print(f"  monotonic increasing steps: {ups}/9; top-3 minus bottom-3 deciles: {st.mean(means[7:]) - st.mean(means[:3]):.2f} points")
deciles(rows, "all groups")
deciles([s for s in rows if s["_group"] == "young"], "young only")
deciles([s for s in rows if s["_group"] == "mature"], "mature only")

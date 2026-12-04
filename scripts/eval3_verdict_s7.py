"""eval-3 section-7 'WORKS' conditions for the chosen exit, on the retrospective eval-2 records (exploratory)."""
import collections, statistics as st, sys
sys.path.insert(0, ".")
import exit_lab as X, nexus_eval as E2, nexus_eval3 as e3
S, first = e3.load("data_v15")
seen, tok = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["_group"] == "mature" and s["mint"] not in seen and s["_status"] == "labelled":
        seen.add(s["mint"]); tok.append(s)
r, _, raw, comp = e3.build("data_v15", cap_scope="global")
pair_m = [m for y, m in comp]
C, T0 = X.load_candles("data_v15", {s["sighting_id"] for s in tok + pair_m})
pol = X.POLICIES[3]
for label, rows in (("per token (175 mints)", tok), ("pair arm, global cap (139 pairs)", pair_m)):
    for cm in (1.0, 2.0):
        res = [(s, o["net"]) for s in rows for o in [X.outcome(s, pol, C, T0, cm)] if o["status"] == "labelled"]
        bs = collections.defaultdict(list)
        for s, v in res: bs[s["scan_id"]].append(v)
        sm = {k: st.mean(v) for k, v in sorted(bs.items())}
        full = st.mean(sm.values()); ci = E2.boot_ci(list(sm.values()))
        drops = [st.mean(v for j, v in sm.items() if j != k) for k in sm]
        print(f"\n{label}, cost x{cm:g}: mean {full:.2f} CI {ci}, n {len(res)}, scans {len(sm)}; LOSO [{min(drops):.2f}, {max(drops):.2f}] all>0: {min(drops) > 0}")
        if cm == 1.0:
            for g in ("GREEN", "NEUTRAL", "RED", "DEEP_RED"):
                sub = [(s, v) for s, v in res if s["weather"] == g]
                if len(sub) < 10: print(f"   {g:8s} n={len(sub):3d} underpowered"); continue
                b = collections.defaultdict(list)
                for s, v in sub: b[s["scan_id"]].append(v)
                m = [st.mean(v) for _, v in sorted(b.items())]
                print(f"   {g:8s} n={len(sub):3d} mean {st.mean(m):7.2f} CI {E2.boot_ci(m)}")

"""Phase 2 follow-up: what do the selection rules remove among aged (>= 3h) liquid tokens? 60m recorded net, one row per mint."""
import collections, statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval as E2, nexus_eval3 as e3
S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: s["seen_at"]):
    if s["age_h"] and float(s["age_h"]) >= 3 and s["mint"] not in seen and s["_net"] is not None:
        seen.add(s["mint"]); rows.append(s)
def stats(xs):
    bs = collections.defaultdict(list)
    for s in xs: bs[s["scan_id"]].append(s["_net"])
    sm = [st.mean(v) for _, v in sorted(bs.items())]
    return f"n={len(xs):3d} mean={st.mean(s['_net'] for s in xs):7.2f} scan-mean={st.mean(sm):7.2f} CI={E2.boot_ci(sm)}"
cats = collections.OrderedDict([
    ("all aged liquid (random-mature population)", rows),
    ("selected: mature group", [s for s in rows if s["_group"] == "mature"]),
    ("  of which CANDIDATE", [s for s in rows if s["_group"] == "mature" and s["decision"] == "CANDIDATE"]),
    ("  of which not deep-checked / regime abstain", [s for s in rows if s["_group"] == "mature" and s["decision"] != "CANDIDATE"]),
    ("removed by rules: 'other' aged", [s for s in rows if s["_group"] == "other"]),
])
for k, v in cats.items():
    print(f"{k:46s} {stats(v) if len(v) > 1 else 'n=' + str(len(v))}")

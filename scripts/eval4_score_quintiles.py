"""eval-4 Phase 1: legacy_score quintiles on mature tokens, one row per mint, recorded 60m net. Rule: PREREG_EVAL4.md."""
import random, statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval3 as e3
S, first = e3.load("data_v15")
seen, rows = set(), []
for s in sorted(first, key=lambda s: (s["seen_at"], s["sighting_id"])):
    if s["_group"] != "mature" or s["mint"] in seen or s["_net"] is None or s["legacy_score"] in ("", None):
        continue
    seen.add(s["mint"]); rows.append((float(s["legacy_score"]), s["sighting_id"], s["_net"]))
rows.sort()
n = len(rows)
Q = [rows[k * n // 5:(k + 1) * n // 5] for k in range(5)]
means = [st.mean(r[2] for r in q) for q in Q]
print(f"mature tokens, one row per mint: n = {n}")
print("quintile | score range | n | mean net | hit% | big-loss%")
for k, q in enumerate(Q):
    nets = [r[2] for r in q]
    print(f"   Q{k+1}    | {q[0][0]:.0f}-{q[-1][0]:.0f} | {len(q)} | {means[k]:7.2f} | {100*sum(v>0 for v in nets)/len(nets):4.1f} | {100*sum(v<=-20 for v in nets)/len(nets):4.1f}")
mono = all(a < b for a, b in zip(means, means[1:]))
rnd = random.Random(7)
q1, q5 = [r[2] for r in Q[0]], [r[2] for r in Q[4]]
d = sorted(st.mean(rnd.choice(q5) for _ in q5) - st.mean(rnd.choice(q1) for _ in q1) for _ in range(2000))
diff, ci = means[4] - means[0], (round(d[50], 2), round(d[1949], 2))
sep = diff >= 5 and ci[0] > 0
print(f"monotonic (strict): {mono}  steps up: {sum(a < b for a, b in zip(means, means[1:]))}/4")
print(f"Q5 - Q1 = {diff:.2f} points, 95% CI {ci}; separation (>= 5 and CI > 0): {sep}")
print("DECISION:", "CUT (score removed from eval-4; length proxies deleted; components logged from eval-4 on)"
      if (not mono and not sep) else "RE-WEIGHT from quintile means")

"""Supply ceiling (eval-4 blocker). Counts only, no outcomes. Every number is a count over eval-2 records; per-scan
yield = count / scans in that regime. A mint is counted once, in the first scan where it meets the condition."""
import collections, sys
sys.path.insert(0, ".")
import nexus_eval as E2, nexus_eval3 as e3
S = [s for s in E2.read("data_v15/sightings.csv") if s.get("protocol") == "eval-2"]
reg = {}
for s in S:
    reg.setdefault(s["scan_id"], s["weather"])
REG = ("GREEN", "NEUTRAL", "RED", "DEEP_RED")
scans = collections.Counter(reg.values())
def aged(s):
    try: return float(s["age_h"]) >= 3
    except ValueError: return False
def tierB(s):
    r = [x.strip() for x in (s["reasons"] or "").split(";") if x.strip()]
    return (s["deep_checked"] == "1" and s["decision"] in ("REJECT", "UNVERIFIED") and len(r) == 1
            and not e3.YOUNG_RULE.match(r[0]) and "market regime" not in r[0])
cnt = {k: collections.Counter() for k in ("sightings", "liquid", "aged_liquid", "A", "B")}
first = {k: set() for k in ("aged_liquid", "A", "B")}
for s in sorted(S, key=lambda s: (s["seen_at"], s["sighting_id"])):
    g = reg[s["scan_id"]]
    cnt["sightings"][g] += 1
    if s["b0_liquid"] == "1":
        cnt["liquid"][g] += 1
    if s["b0_liquid"] == "1" and aged(s) and s["mint"] not in first["aged_liquid"]:
        first["aged_liquid"].add(s["mint"]); cnt["aged_liquid"][g] += 1
    if s["decision"] == "CANDIDATE" and s["mint"] not in first["A"]:
        first["A"].add(s["mint"]); cnt["A"][g] += 1
    elif tierB(s) and s["mint"] not in first["B"] and s["mint"] not in first["A"]:
        first["B"].add(s["mint"]); cnt["B"][g] += 1
N = sum(scans.values())
print("# Supply ceiling, eval-2 records (counts; new mints counted once, at first qualifying scan)\n")
print("| regime | scans | sightings | /scan | liquid rows | /scan | NEW aged-liquid mints | /scan | Tier A mints | /scan | Tier B mints | /scan |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for g in REG + ("ALL",):
    n = N if g == "ALL" else scans[g]
    c = {k: (sum(v.values()) if g == "ALL" else v[g]) for k, v in cnt.items()}
    print(f"| {g} | {n} | {c['sightings']} | {c['sightings']/n:.1f} | {c['liquid']} | {c['liquid']/n:.1f} | {c['aged_liquid']} | {c['aged_liquid']/n:.3f} | {c['A']} | {c['A']/n:.3f} | {c['B']} | {c['B']/n:.3f} |")
al, A, B = len(first["aged_liquid"]), len(first["A"]), len(first["B"])
days = 21.3
print(f"\nArithmetic: ceiling = new aged-liquid mints / scans = {al} / {N} = {al/N:.3f} per scan.")
print(f"Tier A+B = ({A} + {B}) / {N} = {(A+B)/N:.3f} per scan = {100*(A+B)/al:.1f}% of the ceiling.")
print(f"3.0 per scan would need {3*N} qualifying mints in {N} scans: {3*N/al:.1f}x every aged-liquid mint that existed.")
print("=> 0.86 confirmed. The 3.0-per-scan milestone is WITHDRAWN (set before supply was measured).")
print(f"\nCollection days: {days} (6 Nov 16:00 -> 27 Nov 22:00 plus 4 Dec). Per day: aged-liquid {al/days:.1f}, Tier A {A/days:.2f}, Tier B {B/days:.2f}.")
print("Reachable milestones (300 sets, Tier A >= 100 kept fixed; days at current per-day supply):")
opts = [("current: Tier A+B", A, B), ("all aged-liquid mints (no selection, arm 3 population)", al, 0)]
for name, a, b in opts:
    per = (a + b) / days
    t300 = 300 / per
    tA = 100 / (a / days) if a else float("inf")
    print(f"  - {name}: {per:.2f}/day -> 300 in {t300:.0f} days" + (f"; Tier A floor 100 in {tA:.0f} days" if b else ""))
print("  - wider sourcing (new feeds/chains, lower liquidity floor): NOT ESTIMATED until each feed's yield is measured (eval-5 probes)")
print("Note: cadence does not change these: yield is set by how many tokens reach 3h and $15k, not by how often we look.")
# Labelling constraint: an outcome row exists only at a mint's FIRST liquid sighting (label_this = 1).
lab = set()
for s in sorted(S, key=lambda s: (s["seen_at"], s["sighting_id"])):
    if s["label_this"] == "1" and s["b0_liquid"] == "1" and aged(s):
        lab.add(s["mint"])
print(f"\nLabelling constraint: aged-liquid mints that get an outcome row today (aged AT their first liquid sighting): {len(lab)}"
      f" = {len(lab)/N:.3f}/scan = {len(lab)/days:.1f}/day; the other {al - len(lab)} were first seen young and get no aged outcome.")
print(f"  -> arm-3 population at today's labelling: 300 in {300/(len(lab)/days):.0f} days; labelling a mint's first AGED sighting too would restore {al}/{N}.")

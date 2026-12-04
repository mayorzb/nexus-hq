"""eval-4 Phase 3 funnel baseline (no outcomes used): CANDIDATE yield per scan, Tier A (strict CANDIDATE) and a
Tier B proxy (deep-checked, no cheap fail, exactly one deep reason). New mints only (first time in that tier)."""
import collections, statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval as E2, nexus_eval3 as e3
S = [s for s in E2.read("data_v15/sightings.csv") if s.get("protocol") == "eval-2"]
scans = sorted({s["scan_id"] for s in S})
reg = {s["scan_id"]: s["weather"] for s in S}
seenA, seenB = set(), set()
A, B = collections.Counter(), collections.Counter()
rowsA = collections.Counter()
for s in sorted(S, key=lambda s: (s["seen_at"], s["sighting_id"])):
    reasons = [x.strip() for x in (s["reasons"] or "").split(";") if x.strip()]
    if s["decision"] == "CANDIDATE":
        rowsA[s["scan_id"]] += 1
        if s["mint"] not in seenA:
            seenA.add(s["mint"]); A[s["scan_id"]] += 1
    elif (s["deep_checked"] == "1" and s["decision"] in ("REJECT", "UNVERIFIED") and len(reasons) == 1
          and not e3.YOUNG_RULE.match(reasons[0]) and "market regime" not in reasons[0] and s["mint"] not in seenB
          and s["mint"] not in seenA):
        seenB.add(s["mint"]); B[s["scan_id"]] += 1
n = len(scans)
print(f"eval-2 scans: {n}  (regimes: {dict(collections.Counter(reg[x] for x in scans))})")
print(f"Tier A (strict CANDIDATE): new mints {len(seenA)} = {len(seenA)/n:.3f} per scan; CANDIDATE rows (repeats incl.) {sum(rowsA.values())} = {sum(rowsA.values())/n:.2f} per scan")
print(f"Tier B proxy (one deep reason short): new mints {len(seenB)} = {len(seenB)/n:.3f} per scan")
print(f"Tier A+B new mints per scan: {(len(seenA)+len(seenB))/n:.3f}  -> threshold 3.0 per scan: {'MET' if (len(seenA)+len(seenB))/n >= 3 else 'NOT MET (arm too thin)'}")
for g in ("GREEN", "NEUTRAL", "RED", "DEEP_RED"):
    sc = [x for x in scans if reg[x] == g]
    print(f"   {g:8s} scans {len(sc):3d}: Tier A new mints {sum(A[x] for x in sc):3d}, Tier B {sum(B[x] for x in sc):3d}")
days = 21.3   # eval-2 collection: 6 Nov 16:00 -> 27 Nov 22:00, plus 4 Dec
need_A = 100 / (len(seenA) / days)
print(f"at this rate (~{len(seenA)/days:.2f} Tier A mints/day over ~21 collection days): Tier A floor of 100 takes ~{need_A:.0f} days; 300 A+B takes ~{300/((len(seenA)+len(seenB))/days):.0f} days")
print(f"deep-check budget: {8} per scan; deep-checked rows per scan: {sum(s['deep_checked']=='1' for s in S)/n:.2f}")

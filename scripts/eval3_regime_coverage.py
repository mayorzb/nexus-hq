"""Phase 5: regime mix per scan and per complete pair; flags regimes starved below the section-7 floor."""
import collections, sys
sys.path.insert(0, ".")
import nexus_eval3 as e3
r, first, raw, comp = e3.build("data_v15", cap_scope="global")
scans = collections.Counter()
for s in {s["scan_id"]: s for s in first}.values():
    scans[s["weather"]] += 1
pairs = collections.Counter(y["weather"] for y, _ in comp)
print("regime   | scans with an outcome row | complete pairs | status")
for g in ("GREEN", "NEUTRAL", "RED", "DEEP_RED"):
    flag = "STARVED (<10 pairs)" if pairs[g] < e3.REGIME_FLOOR else ("thin (<30 pairs)" if pairs[g] < 30 else "ok")
    print(f"{g:8s} | {scans[g]:25d} | {pairs[g]:14d} | {flag}")

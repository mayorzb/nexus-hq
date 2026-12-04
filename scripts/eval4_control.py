"""eval-4 Phase 2: rebuilt control arm (PREREG_EVAL4.md). Writes the seeded draws to reports/eval4_control_draws.csv."""
import collections, csv, json, statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval3 as e3
r, first, raw, comp = e3.build("data_v15", cap_scope="global")
log = e3.control_arm2(first, raw)
with open("data_v15/reports/eval4_control_draws.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["young_sighting_id", "selected_sighting_id", "control_1", "control_2", "seed"])
    for y, m, pick in log:
        ids = [x["sighting_id"] for x in pick] + ["", ""]
        w.writerow([y["sighting_id"], m["sighting_id"] if m else "", ids[0], ids[1], e3.CONTROL2_SEED])
young_with = sum(1 for _, _, p in log if p)
print(f"young tokens: {len(log)}; with >= 1 control drawn: {young_with}; with 2: {sum(1 for *_, p in log if len(p) == 2)}")
def report(name, pairs):
    d = collections.defaultdict(list)
    for sc, v in pairs: d[sc].append(v)
    e = e3.scan_effect(d)
    if not e:
        print(f"{name}: no pairs"); return
    flag = "  <-- UNDERPOWERED (< 30 pairs)" if e["n_pairs"] < 30 else ""
    print(f"{name}: {e['mean']} points, 95% CI {e['ci95']}, {e['n_pairs']} pairs / {e['n_scans']} scans, scans negative {e['scans_negative']}/{e['n_scans']}{flag}")
P1, P2 = [], []
for y, m, pick in log:
    cn = [x["_net"] for x in pick if x["_net"] is not None]
    if y["_net"] is not None and cn:
        P1.append((y["scan_id"], y["_net"] - st.mean(cn)))
    if m is not None and m["_net"] is not None:
        cm = [x["_net"] for x in pick if x["_net"] is not None and x["mint"] != m["mint"]]
        if cm:
            P2.append((y["scan_id"], m["_net"] - st.mean(cm)))
report("P1 young - controls (paired)", P1)
report("P2 selected mature - controls (paired)", P2)
dec = e3.selection_decomposition(first)
print("U1 unpaired, one row per mint (60m recorded net):")
for k in ("pool", "selected", "removed"):
    print(f"   {k:9s} {json.dumps(dec[k], sort_keys=True)}")
print(f"   selected - removed: {dec['selected_minus_removed']} points, 95% CI {dec['ci95']}")

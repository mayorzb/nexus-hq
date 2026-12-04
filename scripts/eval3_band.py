"""Phase 3 (offline): widen the liquidity band; funnel + low-liquidity/cost bias before and after. Global per-mint cap."""
import statistics as st, sys
sys.path.insert(0, ".")
import nexus_eval3 as e3
def cost(s):
    try: return float(s["rt_cost_pct"])
    except (KeyError, ValueError): return float("nan")
for ratio in ((0.5, 2.0), (1/3, 3.0), (0.25, 4.0)):
    r, first, raw, comp = e3.build("data_v15", cap_scope="global", ratio=ratio)
    young = [s for s in first if s["_group"] == "young"]
    ym = [y for y, m, _ in raw if m]
    yc = [y for y, m in comp]; mc = [m for y, m in comp]
    q = lambda xs: f"median liq ${st.median(s['_liq'] for s in xs):>8,.0f}, mean cost {st.mean(cost(s) for s in xs):5.2f}%, <$30k {100*sum(s['_liq']<30000 for s in xs)/len(xs):4.1f}%"
    f, e = r["funnel"], r["effect"]
    print(f"band {ratio[0]:.2f}-{ratio[1]:.0f}x: matched {f['matched']} ({f['match_rate_pct']}%), complete {f['complete']}, "
          f"effect {e['mean']} {e['ci95']}, LOSO holds {r['loso']['holds']}, s7 all {all(r['section7'].values())}")
    print(f"   all young      : {q(young)}")
    print(f"   matched young  : {q(ym)}")
    print(f"   complete young : {q(yc)}")
    print(f"   complete mature: {q(mc)}")

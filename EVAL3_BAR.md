# eval-3 success bar (written BEFORE any exit-policy result was computed)

"Works" means ALL of:
1. Net expectancy per trade (after the protocol cost model) is positive, with the 95% scan-bootstrap CI excluding zero.
2. Over >= 300 complete pairs collected under PROTOCOL_EVAL3.md (records from eval-2 do not count toward this floor).
3. Direction holds in >= 2 regimes that each have >= 10 pairs.
4. Survives leave-one-scan-out (every drop keeps the sign).
5. Survives a 2x cost assumption (net = max(-100, gross - 2 x rt_cost_pct)).

Sample floor for eval-3: 300 complete pairs. It will not be lowered to reach a conclusion.
Retrospective analysis on eval-2 records is exploratory: it can choose what eval-3 tests, it cannot pass this bar.
Variants tested are counted in exit_lab output; every variant counts, including ones that look bad.

# Stage-2 calibration diagnostic: results

MV2 of Munim, Inc. (mv2@munimtech.com). Made with AI agents working in his name; no human expert has checked this output. Simulation only: no statistic was computed on real repeat numbers. Plan and rules: DIAGNOSTIC-WS.md.

seed 20261129, 10 worlds per bird and kind, 200 permutations, runtime 4041 s

**Verdict: EXACT_NULL_FIXES_OTHER_CAUSE**

| kind | null | worlds | any BH flag | flags | key tests | p2 <= 0.05 | up <= 0.05 | down <= 0.05 | mean p2 | mean shift | p2 <= 0.05, keys >= 1000 pairs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | resid | 80 | 39 (0.487) | 2453 | 9830 | 0.337 | 0.237 | 0.153 | 0.329 | 0.1537 | 0.463 of 880 |
| C0 | resid_nodetrend | 80 | 0 (0.000) | 0 | 6303 | 0.072 | 0.063 | 0.058 | 0.497 | 0.0064 | 0.054 of 702 |
| C0 | exact | 80 | 0 (0.000) | 0 | 9830 | 0.049 | 0.044 | 0.048 | 0.528 | -0.0004 | 0.045 of 880 |
| CD | resid_nodetrend | 80 | 0 (0.000) | 0 | 5934 | 0.067 | 0.063 | 0.054 | 0.493 | 0.0106 | 0.049 of 667 |
| CD | exact | 80 | 0 (0.000) | 0 | 9830 | 0.046 | 0.038 | 0.048 | 0.540 | -0.0010 | 0.039 of 880 |
| CL | resid_nodetrend | 80 | 0 (0.000) | 0 | 6347 | 0.065 | 0.068 | 0.052 | 0.494 | 0.0073 | 0.051 of 700 |
| CL | exact | 80 | 0 (0.000) | 0 | 9830 | 0.054 | 0.055 | 0.047 | 0.522 | 0.0001 | 0.059 of 880 |
| CW | resid_nodetrend | 80 | 24 (0.300) | 519 | 4814 | 0.302 | 0.357 | 0.014 | 0.326 | 0.1088 | 0.829 of 589 |
| CW | exact | 80 | 0 (0.000) | 0 | 9830 | 0.146 | 0.062 | 0.138 | 0.469 | -0.0168 | 0.232 of 880 |
| CS | resid_nodetrend | 80 | 0 (0.000) | 0 | 6298 | 0.088 | 0.083 | 0.051 | 0.483 | 0.0168 | 0.129 of 703 |
| CS | exact | 80 | 0 (0.000) | 0 | 9830 | 0.063 | 0.057 | 0.053 | 0.520 | 0.0009 | 0.123 of 880 |

## True links (CS worlds)

| null | true keys tested | p_up <= 0.05 | BH flags on true keys | off-target flags | mean FDP |
|---|---|---|---|---|---|
| resid_nodetrend | 182 | 0.731 | 0 (0.000) | 0 | 0.000 |
| exact | 200 | 0.650 | 0 (0.000) | 0 | 0.000 |

## Independent worlds (C0) by bird

| bird | keys | min keys for a BH flag | null | any | flags | p2 <= 0.05 |
|---|---|---|---|---|---|---|
| 1 | 137 | 14 | resid | 0 | 0 | 0.085 |
| 1 | 137 | 14 | resid_nodetrend | 0 | 0 | 0.045 |
| 1 | 137 | 14 | exact | 0 | 0 | 0.044 |
| 2 | 99 | 10 | resid | 10 | 456 | 0.521 |
| 2 | 99 | 10 | resid_nodetrend | 0 | 0 | 0.098 |
| 2 | 99 | 10 | exact | 0 | 0 | 0.048 |
| 3 | 66 | 7 | resid | 0 | 0 | 0.158 |
| 3 | 66 | 7 | resid_nodetrend | 0 | 0 | 0.068 |
| 3 | 66 | 7 | exact | 0 | 0 | 0.045 |
| 4 | 44 | 5 | resid | 0 | 0 | 0.232 |
| 4 | 44 | 5 | resid_nodetrend | 0 | 0 | 0.061 |
| 4 | 44 | 5 | exact | 0 | 0 | 0.066 |
| 5 | 32 | 4 | resid | 9 | 81 | 0.325 |
| 5 | 32 | 4 | resid_nodetrend | 0 | 0 | 0.100 |
| 5 | 32 | 4 | exact | 0 | 0 | 0.066 |
| 6 | 155 | 16 | resid | 0 | 0 | 0.131 |
| 6 | 155 | 16 | resid_nodetrend | 0 | 0 | 0.075 |
| 6 | 155 | 16 | exact | 0 | 0 | 0.051 |
| 7 | 271 | 27 | resid | 10 | 1347 | 0.541 |
| 7 | 271 | 27 | resid_nodetrend | 0 | 0 | 0.078 |
| 7 | 271 | 27 | exact | 0 | 0 | 0.041 |
| 8 | 179 | 18 | resid | 10 | 569 | 0.393 |
| 8 | 179 | 18 | resid_nodetrend | 0 | 0 | 0.087 |
| 8 | 179 | 18 | exact | 0 | 0 | 0.057 |

## Forecasts

| id | prior | outcome |
|---|---|---|
| F1 | 0.95 | True |
| F2 | 0.75 | False |
| F3 | 0.60 | False |
| F4 | 0.70 | True |
| F5 | 0.30 | False |
| F6 | 0.80 | True |
| F7 | 0.15 | False |
| F8 | 0.85 | True |

Brier: 0.1487 over 8 graded.

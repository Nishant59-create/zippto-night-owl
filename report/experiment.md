# Experiment: free night delivery vs control

## E1. Was the split fair?
| Check | Free delivery | Control | p-value |
| --- | --- | --- | --- |
| Group size | 21098 | 20902 | 0.3389 |
| City mix | - | - | 0.4925 |
| Orders per user before launch | 3.4076 | 3.4141 | 0.8257 |
| GMV per user before launch | 1961.7794 | 1972.9106 | 0.5337 |

## E2. Was free delivery actually applied? (delivered orders since launch)
| Group | Period | Orders | Avg fee | Zero-fee % | Avg discount |
| --- | --- | --- | --- | --- | --- |
| control | Night | 13589 | 25.0 | 0.0 | 10.97 |
| free_delivery | Night | 15754 | 0.0 | 100.0 | 10.73 |
| control | Day | 71512 | 15.0 | 0.0 | 11.69 |
| free_delivery | Day | 72871 | 15.0 | 0.0 | 11.76 |

## E3. Effect since launch
| Metric | Free delivery | Control | Difference | 95% interval | p-value |
| --- | --- | --- | --- | --- | --- |
| Conversion: % with a night order | 21.53 | 21.18 | +0.35 | -0.43 to +1.14 | 0.3773 |
| Night orders per assigned user | 0.7467 | 0.6501 | +0.0966 | +0.0670 to +0.1262 | <0.0001 |
| Night orders per night customer* | 3.4685 | 3.0703 | +0.3982 | +0.3292 to +0.4673 | <0.0001 |
| Night AOV, Rs* | 475.54 | 474.54 | +0.99 | -4.21 to +6.19 | 0.7081 |
| Night margin per order before store cost, Rs* | 37.26 | 61.99 | -24.73 | -25.87 to -23.59 | <0.0001 |
| Night margin per assigned user before store cost, Rs | 27.82 | 40.30 | -12.48 | -14.16 to -10.80 | <0.0001 |
| Day orders per assigned user | 3.4539 | 3.4213 | +0.0326 | -0.0260 to +0.0912 | 0.2752 |
| Day + night margin per assigned user before store cost, Rs | 364.37 | 371.84 | -7.47 | -13.77 to -1.16 | 0.0203 |

*Compares only people who ordered, so it is less reliable than the per-assigned-user rows.
Night order lift: 14.85% (95% interval 10.09% to 19.83%)
Same interval by bootstrap (2,000 resamples): 10.08% to 19.78%

## E4. Does the effect fade? (novelty check)
| Week | Free delivery | Control | Lift | 95% interval |
| --- | --- | --- | --- | --- |
| Week 1 | 0.1084 | 0.0794 | +36.6% | +27.0% to +46.9% |
| Week 2 | 0.1003 | 0.0789 | +27.2% | +18.2% to +36.8% |
| Week 3 | 0.0954 | 0.0851 | +12.0% | +4.1% to +20.6% |
| Week 4 | 0.0904 | 0.0790 | +14.4% | +6.2% to +23.2% |
| Week 5 | 0.0883 | 0.0801 | +10.2% | +2.2% to +18.8% |
| Week 6 | 0.0917 | 0.0815 | +12.5% | +4.5% to +21.1% |
| Week 7 | 0.0880 | 0.0819 | +7.5% | -0.4% to +15.9% |
| Week 8 | 0.0842 | 0.0843 | -0.0% | -7.2% to +7.7% |

Weeks 1-4 lift: 22.37% (16.63% to 28.39%); weeks 5-8 lift: 7.46% (2.38% to 12.79%)
Change in lift, late minus early: -14.91 points (95% interval -20.12 to -9.47)

## E5. Money: 8-week night result if ALL assigned users were in one group
| Scenario | Night orders | Margin before store cost, Rs | Store cost, Rs | Night result, Rs |
| --- | --- | --- | --- | --- |
| Everyone gets free delivery | 31,362 | 1,168,484 | 2,060,800 | -892,316 |
| Nobody gets free delivery | 27,305 | 1,692,534 | 2,060,800 | -368,266 |

Difference, free delivery minus none: Rs -524,050 (95% interval -594,528 to -453,573)

## E6. Effect by city (small groups, so read with care)
| City | Order lift | 95% interval | Night margin per user, Rs | 95% interval |
| --- | --- | --- | --- | --- |
| Bengaluru | +10.7% | +3.0% to +19.0% | -12.85 | -15.73 to -9.98 |
| Gurugram | +21.9% | +10.1% to +34.9% | -10.43 | -14.38 to -6.47 |
| Hyderabad | +10.5% | -0.2% to +22.3% | -14.23 | -18.24 to -10.22 |
| Mumbai | +18.1% | +9.4% to +27.5% | -12.26 | -15.31 to -9.22 |

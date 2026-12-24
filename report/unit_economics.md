# Unit economics since launch (Rs)

## U0. Checks
Store-nights with no orders: 0 (their cost, Rs 0, cannot be shared per order, so it is missing from U1, U2 and U4 but included in U3 and U5)

## U1. Margin build-up per order
| period | orders | gmv | margin_on_goods | discount | delivery_fee | rider | packaging | store | final_margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night | 29343 | 475.08 | 104.52 | -2.38 | 11.58 | -58.0 | -7.0 | -70.23 | -21.52 |
| Day | 144383 | 575.3 | 126.57 | -2.58 | 15.0 | -34.81 | -7.0 | -0.0 | 97.17 |

| hour_band | orders | gmv | margin_on_goods | discount | delivery_fee | rider | packaging | store | final_margin |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 00-04 Night | 29343 | 475.08 | 104.52 | -2.38 | 11.58 | -58.0 | -7.0 | -70.23 | -21.52 |
| 04-08 | 4329 | 577.28 | 127.0 | -2.56 | 15.0 | -34.0 | -7.0 | -0.0 | 98.44 |
| 08-12 | 26216 | 572.89 | 126.04 | -2.56 | 15.0 | -34.0 | -7.0 | -0.0 | 97.48 |
| 12-16 | 30504 | 579.48 | 127.49 | -2.61 | 15.0 | -34.0 | -7.0 | -0.0 | 98.88 |
| 16-20 | 43957 | 572.92 | 126.04 | -2.56 | 15.0 | -34.0 | -7.0 | -0.0 | 97.48 |
| 20-24 | 39377 | 576.11 | 126.74 | -2.59 | 15.0 | -36.98 | -7.0 | -0.0 | 95.17 |

## U2. Final margin per order by city and hour band
| hour_band | Bengaluru | Mumbai | Gurugram | Hyderabad |
| --- | --- | --- | --- | --- |
| 00-04 Night | -1.77 | -9.41 | -50.65 | -52.14 |
| 04-08 | 100.88 | 96.56 | 95.82 | 99.9 |
| 08-12 | 97.19 | 97.8 | 98.52 | 96.47 |
| 12-16 | 99.62 | 98.52 | 98.96 | 98.05 |
| 16-20 | 96.97 | 97.32 | 98.29 | 97.89 |
| 20-24 | 94.44 | 95.52 | 95.43 | 95.72 |

Night, hour by hour:
| hour | orders | before_store_cost | final_margin |
| --- | --- | --- | --- |
| 0.0 | 12281.0 | 48.85 | -21.24 |
| 1.0 | 8796.0 | 48.2 | -21.84 |
| 2.0 | 5303.0 | 48.93 | -21.55 |
| 3.0 | 2963.0 | 49.24 | -21.68 |

## U3. Night result by store (worst first)
| store_id | city | orders | orders_per_night | before_store_cost | night_result |
| --- | --- | --- | --- | --- | --- |
| SHYD00 | Hyderabad | 1260 | 22.5 | 48.4 | -67813 |
| SGUR01 | Gurugram | 1340 | 23.9 | 45.79 | -67437 |
| SGUR00 | Gurugram | 1269 | 22.7 | 48.37 | -67417 |
| SHYD02 | Hyderabad | 1240 | 22.1 | 49.82 | -67021 |
| SGUR03 | Gurugram | 1322 | 23.6 | 47.28 | -66292 |
| SHYD01 | Hyderabad | 1263 | 22.6 | 49.67 | -66070 |
| SGUR02 | Gurugram | 1308 | 23.4 | 49.36 | -64235 |
| SHYD03 | Hyderabad | 1298 | 23.2 | 50.7 | -62992 |
| SMUM03 | Mumbai | 2245 | 40.1 | 45.76 | -26061 |
| SMUM01 | Mumbai | 2248 | 40.1 | 47.51 | -21990 |
| SMUM00 | Mumbai | 2169 | 38.7 | 49.32 | -21833 |
| SMUM02 | Mumbai | 2311 | 41.3 | 49.44 | -14538 |
| SBEN02 | Bengaluru | 2494 | 44.5 | 48.9 | -6856 |
| SBEN00 | Bengaluru | 2517 | 44.9 | 48.81 | -5953 |
| SBEN03 | Bengaluru | 2471 | 44.1 | 49.84 | -5644 |
| SBEN01 | Bengaluru | 2588 | 46.2 | 50.01 | 637 |

## U4. Night margin per order by week
| week | night_orders | before_store_cost | final_margin |
| --- | --- | --- | --- |
| 1.0 | 3946.0 | 46.32 | -18.96 |
| 2.0 | 3766.0 | 49.31 | -19.09 |
| 3.0 | 3791.0 | 48.53 | -19.42 |
| 4.0 | 3560.0 | 48.54 | -23.82 |
| 5.0 | 3538.0 | 49.09 | -23.72 |
| 6.0 | 3637.0 | 49.42 | -21.4 |
| 7.0 | 3567.0 | 48.62 | -23.6 |
| 8.0 | 3538.0 | 50.08 | -22.73 |

## U5. Night result by city if everyone pays the fee, or nobody does
Each experiment group is scaled up to all assigned customers. City = the city where the order was placed.
| City | Scenario | Night orders | Per store-night | Break-even | Night result | 95% interval |
| --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | Everyone pays | 9,506 | 42.4 | 37.2 | 72,585 | 37,927 to 107,243 |
| Bengaluru | Free for all | 10,628 | 47.4 | 59.9 | -107,377 | -133,445 to -81,308 |
| Mumbai | Everyone pays | 8,172 | 36.5 | 37.1 | -9,080 | -41,461 to 23,300 |
| Mumbai | Free for all | 9,766 | 43.6 | 63.1 | -159,063 | -183,424 to -134,702 |
| Gurugram | Everyone pays | 4,792 | 21.4 | 37.7 | -222,490 | -247,594 to -197,386 |
| Gurugram | Free for all | 5,681 | 25.4 | 63.0 | -307,872 | -327,080 to -288,664 |
| Hyderabad | Everyone pays | 4,835 | 21.6 | 36.3 | -209,280 | -235,051 to -183,509 |
| Hyderabad | Free for all | 5,285 | 23.6 | 61.6 | -318,005 | -336,562 to -299,447 |
| All | Everyone pays | 27,305 | 30.5 | 37.1 | -368,266 | -424,489 to -312,042 |
| All | Free for all | 31,362 | 35.0 | 61.7 | -892,316 | -934,813 to -849,818 |

# Extra checks and bonus analysis

## B1. Night result if everyone pays the fee, with refunds counted
| City | Refunds ignored | Zippto loses only its 22% margin | Zippto bears the full refund |
| --- | --- | --- | --- |
| Bengaluru | 72,585 | 43,934 | -57,647 |
| Mumbai | -9,080 | -33,381 | -119,538 |
| Gurugram | -222,490 | -236,970 | -288,310 |
| Hyderabad | -209,280 | -219,811 | -257,148 |

## B2. Do night users order more during the day too?
| Customers | Count | Day orders per user, 8 weeks before | Day orders per user, 8 weeks after | Change |
| --- | --- | --- | --- | --- |
| Night users | 8,968 | 3.454 | 3.439 | -0.015 |
| Everyone else | 33,032 | 3.399 | 3.437 | +0.038 |

Day orders of night users changed about the same as everyone else's: difference -0.053 orders per user (95% interval -0.114 to +0.008).
This is a comparison, not proof: people chose to become night users.

## B3. Night demand forecast, next 4 weeks
Back-test on the last 2 weeks (average daily error): Weekday average of last 4 weeks 3.7%; Trend + weekday 4.4%
Model used: Weekday average of last 4 weeks
| Week | Night orders, offer as now | 95% interval | If everyone pays the fee |
| --- | --- | --- | --- |
| 23 Nov to 29 Nov | 3,570 | 3,459 to 3,681 | 3,441 |
| 30 Nov to 06 Dec | 3,570 | 3,459 to 3,681 | 3,441 |
| 07 Dec to 13 Dec | 3,570 | 3,459 to 3,681 | 3,441 |
| 14 Dec to 20 Dec | 3,570 | 3,459 to 3,681 | 3,441 |
| 4 weeks | 14,280 |  | 13,764 |

The fee column uses the control group's ordering rate in weeks 5-8. The interval assumes no holiday effect or new promotion.
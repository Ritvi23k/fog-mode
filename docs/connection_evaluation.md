# Fog Mode V5 offline connection backtest

V5's training cutoff was 1 September 2026. Both trains in every pairing started after the October archive release. The production offline planner used local timetables and V5 only. Forecasts were frozen before fetching the new RailRadar records. Three inbound Delhi runs had already been used in an earlier single-train evaluation.

## What counted as a miss

A connection counted as missed if the recorded arrival plus the transfer time was at or after the recorded departure. We required completed runs and observed timestamps on both sides. The records show whether the timing allowed a transfer. They do not identify passengers or confirm boarding.

- At Kanpur Central (28 November), Itarsi (8 December) and Mathura (13 December), we paired selected trains with scheduled gaps over 15 and up to 120 minutes, excluding returns to the previous stop. We allowed 15 minutes to change trains.
- For 12957 → 13258 on 26 November, 6 December and 16 December, we allowed 60 minutes from New Delhi to Anand Vihar, including 45 minutes of travel. The scheduled gap was 365 minutes. All three transfers had at least 279 minutes left after the allowance. Three successes cannot validate the roughly 0.1% predicted risk.


## Results

Of 84 candidate pairings, 11 lacked usable V5 departure estimates. Of the 73 frozen forecasts, 15 lacked recorded departure times. The remaining 58 pairings used 32 train runs. V5 predicted 10.03 misses (17.29%) and the recorded times implied 14 (24.14%).

| Predicted risk | Mean forecast | Misses | Observed rate |
|---|---:|---:|---:|
| Under 10% | 5.6% | 0/21 | 0% |
| 10% to under 25% | 17.0% | 6/27 | 22.2% |
| 25% to under 50% | 36.0% | 5/7 | 71.4% |
| 50% or higher | 58.1% | 3/3 | 100% |

The Brier score (mean squared probability error, lower is better) was 0.1269 versus 0.2414 for always predicting zero risk. Ranking AUC was 0.898 versus 0.484 for ranking by shortest scheduled spare time. A 50% warning threshold flagged three misses with no false alarms, leaving eleven misses unflagged. Accuracy was 81.0% versus 75.9% for assuming every transfer works.

| Transfer | Mean forecast | Misses |
|---|---:|---:|
| Kanpur Central | 16.0% | 3/20 |
| Itarsi | 16.1% | 1/10 |
| Mathura | 20.8% | 10/25 |
| Delhi | 0.11% | 0/3 |

Mathura accounts for the overall underestimate. Excluding Mathura gives 4 misses against 4.82 expected. Seven Mathura misses shared just two inbound runs, 12627 and 18238. With only one day per same-station site, shared trains and incomplete departure coverage, these rates cannot establish network-wide calibration. More independent station-days are needed before adjusting probabilities.

Changing the assumed same-station walk to 10 or 20 minutes left the observed miss count unchanged. Six pairings had schedule differences. Restricting the comparison to the 52 exact schedule matches gave 18.16% predicted versus 26.92% observed.

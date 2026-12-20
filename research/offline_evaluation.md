# Offline delay forecasts on unseen journeys

The pinned training snapshot was published by 10 October 2026. The 18 journeys started on 25 November, 5 December and 15 December 2026, after that snapshot. The test covers 12002, 12627, 12841, 12957, 13258 and 22436 on each date. This is a small purposive sample. It tests new dates on familiar trains and cannot establish nationwide performance.

I saved all predictions before requesting reports. The local tester used its archived timetable, origin departure model and recursive next-stop model. No actual times, live estimates or updated schedules entered the forecast. RailRadar provided observed times for scoring only. The scorer matched unique station codes within each train and origin date, excluded missing or unobserved times, and kept early arrivals as negative delays. It used the model's unrounded predictions. Every scored scheduled time matched the archived timetable.

| Target | Matched times | Mean absolute error (minutes) | On-time baseline (minutes) | Within 15 min |
|---|---:|---:|---:|---:|
| Arrivals across all stops | 239 | 47.99 | 55.26 | 30.54% |
| Destination arrivals, subset of above | 17 | 71.42 | 67.66 | 5.88% |
| Intermediate departures | 198 | 46.78 | 59.34 | 37.37% |
| Origin departures | 6 | 0.81 | 7.32 | 100% |

Six forecast arrivals had no unique matching stop and one lacked an observed arrival. Six intermediate departures had no matching stop and 24 lacked a usable report. Only two train numbers supplied the six observed origin departures. Treat that result as preliminary.

The typical absolute arrival error (median) was 27.45 minutes. The 90th percentile was 90.77 minutes. Averaged across stops, predicted delays were 18.83 minutes too low. The model did better than assuming an on-time arrival on three of the six trains. Train 12627 supplied 102 of 239 arrivals. Averaging the errors within each run first, then weighting each of the 18 runs equally, gives 57.13 minutes for the model versus 53.87 for the timetable. Stops from one journey are correlated.

For 22436 at BSB the forecasts were 37, 38 and 37 minutes late. Actuals were about 3 minutes early, 14 minutes late and 6 minutes late. For 13258 at DNR, two usable reports showed delays of 337 and 252 minutes against predictions of about 4 minutes. The third destination report was missing. The forecasts vary little between dates and miss large disruptions. Use the timetable for connection planning until independent testing shows a consistent improvement.

## Saved evidence

The matched stops are in [scores.csv](data/holdout/scores.csv). The original aggregate results are in [offline_results.json](../results/offline_results.json). The [V5 replay](benchmark_v5.py) evaluates the new model on the same observations.

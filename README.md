<div align="center">
  <img src="frontend/src/fog.svg" width="84" alt="">
  <h1>Fog Mode</h1>
  <p><strong>Ritvik Suri · Tushit Datta · Mayank Garg</strong><br>Third-year EEE students at IIT (BHU) Varanasi</p>
  <p><strong>Will I make my next train?</strong></p>
  <p><a href="https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com/"><strong>Open the public AWS demo</strong></a> · <a href="docs/Demo.md">90-second walkthrough</a> · <a href="docs/Submission.md">Submission write-up</a> · <a href="docs/gallery.md">All screenshots</a></p>
</div>

At Mathura Junction, the timetable gives you 20 minutes between trains. Walking to the next platform takes 15. That leaves five minutes to spare. Would you book it?

Fog Mode estimates a **60% chance of missing that connection** and a **22-minute shortfall** based on the two predicted train times. In the recorded journey, the connecting train had already departed when the first train arrived.

![Fog Mode’s journey planner with separate fields for both trains, station codes and walking time](docs/screenshots/planner.png)

## Try it in under a minute

1. Open the [public demo](https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com/) and select **Mathura** under **Examples**.
2. Select **Check connection**. Compare the scheduled buffer with the predicted shortfall. Look at how much the estimate changes if you need another ten minutes.
3. Select **Edit journey**, then **Kanpur**. Change walking time from 15 to 25 minutes. The risk goes from **19% to 36%** even though both trains stay the same.

Use the date each train **starts its entire route**, even when boarding it the following day. Times are in Indian Standard Time. The deployed model accepts origin dates after 1 September 2026.

> Fog Mode uses saved schedules and historical running patterns. It does not track trains, measure current fog or verify platform assignments. Check current railway information before travelling.

## What the passenger sees

| Question | What Fog Mode calculates |
|---|---|
| Can I change platforms in time? | The scheduled gap minus walking, access and any travel between stations. |
| What if both trains run late? | The predicted time left after the first arrival, transfer and second departure are considered together. |
| How uncertain is that estimate? | A probability of missing the transfer and a second estimate with ten extra minutes of transfer time. |
| What if I only take one train? | A station forecast with scheduled time, predicted time, delay ranges and a warning when station history is sparse. |

![Mathura results showing a 60% chance of missing the connection](docs/screenshots/mathura-15.png)

### Reproducible demo cases

The examples below are historical replays. All dates are in 2026. The form includes shortcuts for Mathura and Kanpur. Enter Delhi manually to demonstrate changing stations.

| Scenario | First train and origin date | Second train and origin date | Station codes | Expected result |
|---|---|---|---|---|
| Mathura | 12627 · 11 Dec | 14211 · 13 Dec | AGC → MTJ → CHJ | [60% risk at 15 min](docs/screenshots/mathura-15.png) |
| Kanpur | 19037 · 26 Nov | 12226 · 27 Nov | PHD → CNB → ON | [17% at 10 min](docs/screenshots/kanpur-10.png) · [19% at 15 min](docs/screenshots/kanpur-15.png) · [36% at 25 min](docs/screenshots/kanpur-25.png) |
| Delhi | 12957 · 15 Dec | 13258 · 16 Dec | JP → NDLS, then ANVT → LKO | [Under 1% risk](docs/screenshots/delhi-15.png) with 45 min of travel and 15 min on foot |
| Single train | 12957 · 15 Dec | — | NDLS | [07:34 predicted arrival](docs/screenshots/single.png) on 16 Dec, four minutes late |

[View all eight screenshots, including mobile](docs/gallery.md) · [Machine-readable inputs and expected results](frontend/src/examples.json)

## From V1 to V5

The project began by asking how much a recent train report helps. It evolved into a planner that can estimate transfer risk before either journey begins. Each version answered a different question. Mean absolute error (MAE) is the average size of the timing error in minutes. Lower is better. The rows use different inputs and evaluation sets, so they do not form a single leaderboard.

| Version | What changed | Evidence |
|---|---|---|
| [V1 · Next stop](research/Fog_Mode_GPU.ipynb) | A neural network used a recent arrival report and route features to estimate the next stop. | [Winter results](results/v1.json) across 8.29 million arrival events gave **5.16 min MAE** against 6.32 for carrying the last delay forward. |
| [V2 · Multiple stops](research/Fog_Mode_Multi_Horizon.ipynb) | A direct forecast for a chosen stop reduced the need to feed predictions into later predictions. | [At 8 or more stops](results/v2.json), arrival MAE fell from 27.07 to **25.48 min**. At one stop, V1 still did better. |
| [V3 · Origin departures](research/Fog_Mode_Joint.ipynb) | The joint training pipeline added a model for trains leaving their first station, where there is no earlier arrival report. | [82,747 origin departures](results/v3.json) gave **4.74 min MAE** against 4.79 for the historical median and 9.04 for assuming an on-time start. |
| [V4 · Before departure](research/Fog_Mode_Offline_v4.ipynb) | Each stop received a direct minute estimate from earlier journeys and the timetable. No current-run report was needed. | [1,978,344 winter arrivals](results/v4-v5.json) gave **17.40 min MAE** against 27.19 for the timetable. |
| [V5 · Uncertainty and transfers](research/Fog_Mode_Offline_v5.ipynb) | A 67-model CatBoost ensemble added four delay probabilities alongside the rebuilt V4 minute network. The planner combines two events with a passenger’s transfer time. | On [150,000 winter events](results/v4-v5.json), the most probable delay band was correct **59.53%** of the time. We assessed transfers separately below. |

The V2 metrics come from the multi-horizon component saved in the joint export. The public site runs V5. The notebooks document earlier experiments, and the screenshots show the current app.

<details>
<summary>View the full V1–V5 results sheet</summary>

![Winter results for the five model generations and the transfer backtest](docs/screenshots/results.png)

This sheet is generated from the saved evaluation JSON files. Run `node metrics.mjs` from the frontend directory with Playwright installed to regenerate it.
</details>

## How we trained V5

We used a [pinned Indian Railways running-history snapshot](https://huggingface.co/datasets/jananisrik/indian-railways-runs/tree/3db278dd078a1d1f9965bcadd830d72c76f7f8dc) with **12,935 train files** and **204,074,293 raw rows**. Filtering for confirmed, timestamped events yielded **146,604,862 eligible events** for the final classifier fit. A single stop may contribute both an arrival and a departure.

1. **Prepare histories.** Group runs by origin date and freeze history before each training fold. Actual times supply the delay labels. Inputs include earlier train and station statistics, the previous halt, scheduled time, weekday and season.
2. **Estimate minutes.** A neural network with 22 inputs and two hidden layers estimates signed delay relative to a historical median. Negative delay means early.
3. **Estimate uncertainty.** Four additional geographic and distance features bring the classifiers to 26 inputs. We shuffled train files into manageable groups and trained 67 CatBoost classifiers with 110 iterations and depth six. Each eligible event entered one group in the final fit.
4. **Test future journeys.** For classifier evaluation, we trained on records before September 2025, tuned probability scaling on 65,000 events from September through November and tested on December 2025 through February 2026. The production fit then used eligible history through 1 September 2026.

The four bands are early through 10 minutes late, over 10 through 30, over 30 through 60, and over 60. We average the classifier probabilities and apply temperature scaling. The [training metadata](results/training.json) records the snapshot, seed, event counts and export settings.

### From two forecasts to one probability

The point forecasts tell us how many minutes a passenger might have left. The probability calculation uses the full delay ranges. We built [minute distributions](backend/connection_profiles.json) within each band from 256 seeded train files, separating arrivals, origin departures and intermediate departures.

For each possible arrival delay, the planner sums the probability of departures too early to catch. Reaching the train at the exact departure minute counts as a miss.

```text
scheduled buffer = scheduled departure − scheduled arrival − transfer time
predicted buffer = predicted departure − predicted arrival − transfer time
miss risk        = P(arrival delay − departure delay ≥ scheduled buffer)
```

See [connection.py](backend/connection.py) for the calculation. It assumes the two delays are independent and walking and travel times are fixed. Shared disruptions can affect both services.

## What happened on later journeys?

We evaluated V5 on [18 later journeys](results/v5_results.json) across six familiar trains. The earlier offline predictor recursively projected delays from the start of the route. Each row below uses matched observations and reports MAE in minutes.

| Event | Observations | Timetable | Earlier offline predictor | V5 |
|---|---:|---:|---:|---:|
| Arrival | 239 | 55.27 | 47.99 | **36.21** |
| Intermediate departure | 198 | 59.34 | 46.78 | **35.08** |
| Origin departure | 6 | 7.32 | **0.81** | 1.78 |

Only six origin departures had usable records. Large disruptions remain hard to predict. On the winter classification test, delays over 30 minutes occurred in 28.07% of events versus a mean forecast of 25.85%.

### Connection backtest

We froze predictions before collecting recorded times for the transfer comparison. From 84 candidate pairs, 11 lacked a usable forecast and 15 more lacked observed departures. The remaining **58 pairs shared 32 train runs**.

| Transfer | Mean predicted risk | Misses implied by timestamps |
|---|---:|---:|
| Kanpur Central | 16.0% | 3 of 20 |
| Itarsi | 16.1% | 1 of 10 |
| Mathura | 20.8% | 10 of 25 |
| Delhi | 0.11% | 0 of 3 |

The model expected **10.03 misses** and recorded times implied **14**. Seven Mathura misses shared just two arriving trains. This small sample shows why a precise percentage needs context. Recorded times tell us whether a transfer was possible, not whether a passenger boarded.

[Backtest design and limitations](docs/connection_evaluation.md) · [All 73 forecast pairs](results/comparison.csv) · [Aggregate scores](results/results.json) · [Per-stop benchmark](research/data/holdout/v5_comparison.csv)

## How the AWS demo works

The public app runs in **Sydney, ap-southeast-2**. The training notebooks run separately. The live endpoint serves forecasts from the exported model and a read-only timetable index.

```mermaid
flowchart LR
    A[Browser] -->|HTTPS| B[API Gateway HTTP API]
    B --> C[AWS Lambda]
    C --> D[React and Vite assets]
    C --> E[Python forecast engine]
    E --> F[SQLite schedules]
    E --> G[Neural network and CatBoost trees]
    H[Private S3 deployment package] -. deployment .-> C
```

[The SAM template](infra/public.yaml) defines the Lambda function, API Gateway routes and request throttling. CloudFormation manages the stack. The [packaging guide](infra/README.md) explains how to reproduce the bundle. The [build script](infra/build.py) exports the trained trees to NumPy arrays and checks probability parity with CatBoost on 64 inputs. This keeps the native CatBoost runtime out of the Lambda bundle. The browser receives forecasts without downloading the model.

| Endpoint | Purpose |
|---|---|
| `GET /api/config` | Check available forecast modes |
| `POST /api/forecast` | Estimate arrival or departure at one station |
| `POST /api/assess` | Evaluate a connection and the effect of ten additional minutes |

## Run locally

Use Python 3.11 and Node.js 22.12 or later. The trained model and schedule index are included. No training run, AWS credentials or railway API key is required. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-v5.txt
npm --prefix frontend ci
npm --prefix frontend run build
python backend/serve.py
```

Open [localhost:8765](http://127.0.0.1:8765/). To choose another port, set `FOG_PORT`. To rebuild the interface after editing, repeat the frontend build. Installation requires internet access. Inference works offline.

## Verify the results

With the local server running, open a second terminal in the repository root.

```sh
source .venv/bin/activate
export FOG_URL=http://127.0.0.1:8765
python check.py
python -m unittest discover -s tests -v
cd frontend
npx playwright install chromium --only-shell
npm run screenshots
```

The [API tests](tests/test_examples.py) verify Mathura, three Kanpur walking times, Delhi and the New Delhi arrival. The [browser tests](frontend/screenshots.mjs) operate the actual form, check displayed results and capture full-page PNGs. Use `FOG_SCREENSHOTS` to save captures outside the gallery. With no `FOG_URL`, the Python regression suite targets the public demo and browser tests target localhost.

[GitHub Actions](.github/workflows/examples.yml) builds and tests the checkout on pushes and pull requests. A manual run also checks the AWS deployment. These checks detect changed outputs. They do not establish forecast accuracy.

To replay the 18-journey benchmark from saved inputs, run the following from the root with the Python environment active.

```sh
python research/benchmark_v5.py backend/models/fog_offline_v5.zip
```

## Explore the repository

| Directory | Contents |
|---|---|
| [frontend](frontend) | React, TypeScript, Vite, visual assets and shared demo inputs |
| [backend](backend) | Local HTTP server, transfer maths, model inference and saved weights |
| [research](research) | Five training notebooks, feature preparation, timetable tooling and benchmark replay |
| [results](results) | Saved model metrics, connection comparisons and training metadata |
| [infra](infra) | AWS packaging code, Lambda handler and SAM template |
| [tests](tests) | Reproducible API checks |
| [docs](docs) | Submission, presentation script, evaluation notes and screenshots |

## Data and acknowledgements

We used OpenAI Codex to help build and refine the interface, adapt the prediction code for AWS Lambda, write and run tests, deploy the public demo and prepare the documentation.

The training data came from [jananisrik/indian-railways-runs](https://huggingface.co/datasets/jananisrik/indian-railways-runs). The full source archive is not bundled. RailRadar supplied recorded timestamps for the later evaluation. Font files use [DM Sans](DM-Sans-LICENSE). Fog Mode is an independent project. For travel decisions, confirm schedules and service availability with the railway.

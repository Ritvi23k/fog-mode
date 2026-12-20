# Fog Mode in use

[Open the demo](https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com/) · [Return to the README](../README.md)

These full-page captures come from the public AWS app. The [browser test](../frontend/screenshots.mjs) uses the same [journey inputs](../frontend/src/examples.json) as the API tests.

## Add a journey

The connection planner opens on the page. The second train defaults to the same interchange station until you change it.

![Connection planner](screenshots/planner.png)

## Mathura · 15 minutes on foot

The timetable leaves five minutes to spare. The model predicts a 22-minute shortfall.

![Mathura 60 percent risk](screenshots/mathura-15.png)

## Kanpur · one journey, three walking times

Only the walking time changes. The published risk is rounded to a whole percentage.

### 10 minutes · 17% risk

![Kanpur at ten minutes](screenshots/kanpur-10.png)

### 15 minutes · 19% risk

![Kanpur at fifteen minutes](screenshots/kanpur-15.png)

### 25 minutes · 36% risk

![Kanpur at twenty-five minutes](screenshots/kanpur-25.png)

## Delhi · changing stations

The scheduled gap is 365 minutes. The planner deducts 45 minutes between stations plus 15 minutes of walking.

![New Delhi to Anand Vihar transfer](screenshots/delhi-15.png)

## Single train · New Delhi

The point estimate is four minutes late. The distribution shows the smaller chance of a much longer delay.

![New Delhi arrival and delay probabilities](screenshots/single.png)

## Mobile · Mathura

<img src="screenshots/mobile.png" width="390" alt="Mathura connection on a phone">


## Model evaluation

This sheet was generated from the [archived metrics](../results) using [metrics.mjs](../frontend/metrics.mjs). The five notebook files have no stored output screenshots.

![V1 through V5 evaluation and transfer backtest](screenshots/results.png)

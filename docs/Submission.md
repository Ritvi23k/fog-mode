# Fog Mode V5 — Will I make my next train?

[Open the public demo](https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com/)

At Mathura Junction, a 20-minute connection looks possible if you need 15 minutes to change platforms. But what if your first train usually arrives late? And what if the second train often leaves late too? In one winter example, Fog Mode turns five minutes of scheduled breathing room into a predicted 22-minute shortfall.

## What we built

Fog Mode helps Indian Railways passengers compare connections before they travel. Enter two train numbers, the date each train starts its route, and the stations where you board and change trains. Add time for walking, finding the platform or travelling across town.

We show the scheduled buffer, the predicted buffer and the estimated chance of missing the second train. We also show what happens if the transfer takes ten minutes longer. For a single train, passengers can inspect the expected time at a stop and see how likely a much longer delay is.

## How we trained the model

We used a [fixed snapshot of Indian Railways running records](https://huggingface.co/datasets/jananisrik/indian-railways-runs/tree/3db278dd078a1d1f9965bcadd830d72c76f7f8dc). Across 12,935 train files, we processed 204 million raw rows and identified 146.6 million eligible arrival and departure events. We used confirmed timestamps to measure delays. Each training example drew its history from earlier journeys, so the model could not see how the current trip ended.

We trained a neural network to estimate delay in minutes. A separate ensemble of 67 CatBoost classifiers estimated the probability of four outcomes, from early or at most 10 minutes late through more than an hour late. We averaged their predictions. Inputs included the train, station history, scheduled time, season, weekday, preceding stop and route geography.

For evaluation, we kept whole journeys together. We trained the classifiers on records before September 2025, adjusted probabilities on September–November data and tested on the following winter. The final production fit used eligible history through 1 September 2026.

## From delays to a decision

We used historical delays within each range to estimate when the first train might arrive and when the second might depart. We then added transfer time and counted the probability of being ready at or after departure. This lets two journeys with the same scheduled gap carry different risks.

On 150,000 held-out winter events, the classifier chose the correct delay range 59.5% of the time. We tested connection risk separately. In 58 historical pairings, recorded times implied 14 missed transfers, while our model expected about 10. Several pairings shared trains. Shared disruptions such as fog can affect both services, and our calculation assumes independent delays. The estimate is a planning aid, not a boarding guarantee.

## How we used AWS

We trained the model separately and deployed the public app in Sydney with AWS SAM and CloudFormation. Amazon S3 stores the private deployment package. Amazon API Gateway provides the public HTTPS endpoint and limits request rates. AWS Lambda serves the React interface and runs the Python forecasts using the bundled timetable index and model.

To fit the complete ensemble into Lambda, we exported its decision trees as NumPy arrays. On 64 comparison inputs, the exported predictor matched the original CatBoost probabilities within numerical tolerance. Visitors need no login or railway API key. Forecasts use historical patterns and saved schedules. They do not read live train positions or current weather.

# Fog Mode — 90-second demo

[Open Fog Mode](https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com/). Use the date each train began its full route, even if you board later. All dates below are in 2026. The examples replay historical schedules.

## 1. Lead with the surprise at Mathura · 40 seconds

Ask “Would you book a 20-minute connection if it takes 15 minutes to change platforms?”

In **Add journey**, select **Mathura** to load the following details. Use **AGC → MTJ** for the first leg and **MTJ → CHJ** for the second. Enter train **12627** starting **11 December**, then **14211** starting **13 December**. Set walking to **15 minutes** and select **Check connection**.

Show the **5-minute scheduled buffer**, **22-minute predicted shortfall** and **60% miss risk**. Point out the estimate rises to **72%** if the transfer takes ten minutes longer. In the historical records, the second train had already left before the first arrived.

## 2. Change just one input at Kanpur · 30 seconds

Choose **Edit journey** and select **Kanpur**. Verify **PHD → CNB** and **CNB → ON**. ON uses the letter O. Use **19037** starting **26 November** and **12226** starting **27 November**. Set walking to **15 minutes**.

The estimated risk is **19%**. Change only the walking time to **25 minutes** and run it again. Risk rises to **36%**. Explain why a family carrying luggage might choose a different connection.

## 3. Finish with a transfer across Delhi · 20 seconds

Choose **Edit journey** and enter JP → NDLS on 12957 and ANVT → LKO on 13258 manually. Set the train origin dates to **15 and 16 December** respectively. Keep **45 minutes** between stations and **15 minutes** for walking.

A 365-minute gap leaves **305 minutes** after the transfer. The app shows **less than 1%** estimated risk. Close with “The useful number is how much time I have left after I reach the next platform.”

## Optional single-train demo

Open **Single train**. Enter **12957**, **15 December 2026**, **NDLS**. Show the scheduled **07:30** arrival and **07:34** estimate on 16 December, then point to the **3%** chance of a delay over an hour. The limited-history warning explains why broader train data was used.

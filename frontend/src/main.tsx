import fogMark from "./fog.svg?inline";
import examples from "./examples.json";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  TrainFront,
  ArrowRight,
  Footprints,
  ChevronDown,
  TriangleAlert,
  CheckCircle2,
  Settings2,
  RefreshCw,
  MapPin,
  CalendarDays,
  X,
  Route,
  Info,
  Radio,
} from "lucide-react";
import "@fontsource-variable/dm-sans";
import "./style.css";
import Landscape from "./Landscape";

const day = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Asia/Kolkata",
}).format(new Date());
const initial = {
  mode: "demo",
  scenario: "delay",
  numbers: ["12002", "12988"],
  dates: [day, day],
  via: "AGC",
  to: "CNB",
  minutes: 10,
  origin: "NDLS",
  board: "AGC",
  travel: 0,
};
type Query = typeof initial;
type Train = { number: string; name: string; start: string; end: string };
type Leg = Train & {
  origin: string;
  dest: string;
  delay: number;
  age: number | null;
  platform: string;
  scheduled: string;
  template?: string;
  warning?: string;
  v5?: ForecastEvent[];
  modelTime?: string;
  modelOrigin?: boolean;
  alternativesUnavailable?: boolean;
};
type Result = {
  missProbability?: number;
  extraTen?: number;
  predictedMargin?: number;
  state: string;
  confidence: string;
  legs: Leg[];
  alternatives: Train[];
  available: number;
  required: number;
  walking: number;
  travel: number;
  margin: number;
  ready: string;
};
function percent(value: number) {
  if (value < 0.01) return "<1%";
  if (value > 0.99) return ">99%";
  return Math.round(value * 100) + "%";
}

function OfflineRisk({ r }: { r: Result }) {
  const risk = r.missProbability!;
  const buffer = r.predictedMargin!;
  return (
    <section className="panel summary offlineRisk">
      <h2>Chance of missing the connection</h2>
      <div className="riskNumber">{percent(risk)}</div>
      <div className="riskBar">
        <span style={{ width: risk * 100 + "%" }} />
      </div>
      <p>Planning estimate · No live updates</p>
      <div className="figures">
        <div className="row">
          <span>Scheduled gap</span>
          <b>{r.available} min</b>
        </div>
        <div className="row">
          <span>Walking & access</span>
          <b>− {r.walking} min</b>
        </div>
        {r.travel > 0 && (
          <div className="row">
            <span>Between stations</span>
            <b>− {r.travel} min</b>
          </div>
        )}
        <div className="row">
          <span>Scheduled buffer</span>
          <b>{r.margin} min</b>
        </div>
        <div className="row buffer">
          <b>{buffer < 0 ? "Predicted shortfall" : "Predicted buffer"}</b>
          <strong>{Math.abs(buffer)} min</strong>
        </div>
      </div>
      <p>
        Ready to board around{" "}
        <b>
          {date(r.ready)} · {time(r.ready)} IST
        </b>
        .
      </p>
      <p className="sensitivity">
        If the transfer takes 10 minutes longer, estimated risk is{" "}
        {percent(r.extraTen!)}.
      </p>
      {r.legs.some((l) => !l.v5?.[0].reports) && (
        <p>
          Limited history at this transfer. At least one estimate uses broader
          train data.
        </p>
      )}
      <details>
        <summary>How the estimate works</summary>
        <p>
          Fog Mode combines both trains’ delay ranges with historical delays
          within each range. Reaching the train at or after departure counts as
          a miss.
        </p>
        <p>
          The estimate assumes independent delays and a fixed transfer time. Fog
          can affect both trains. A small backtest underestimated missed
          connections.
        </p>
        <p>
          Saved timetables may have changed. Confirm that both trains run on
          your dates.
        </p>
      </details>
    </section>
  );
}

const scenarios = {
  delay: "First train delayed",
  clear: "Both on time",
  recovery: "Both delayed",
  tight: "Long delay",
  missed: "Connection missed",
  stale: "Stale updates",
};
const advice: Record<string, string> = {
  "At risk":
    "A small delay could cost you this connection. Check your backup trains.",
  "Likely to miss":
    "You may need more time to transfer. Check the next departures.",
  Comfortable:
    "You have enough time for the estimated transfer. Keep checking for changes.",
  Caution:
    "Your transfer is getting tight. Check your platform before arrival.",
  Missed: "Your connecting train has already left. Check the next departures.",
  Uncertain: "Updates are missing or stale. Confirm timings at the station.",
  Cancelled:
    "A service is cancelled. Check with the station before continuing.",
};
const fmt = (v: string, opts: Intl.DateTimeFormatOptions) =>
  new Date(v).toLocaleString("en-GB", { timeZone: "Asia/Kolkata", ...opts });
const time = (v: string) =>
  fmt(v, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const date = (v: string) => fmt(v, { day: "numeric", month: "short" });
const base = "";
const owner = sessionStorage.getItem("fogAccess") || "";
function request(path: string, data?: unknown) {
  return fetch(base + "/api/" + path, {
    method: data === undefined ? "GET" : "POST",
    headers: {
      "Content-Type": "application/json",
      ...(owner ? { Authorization: "Bearer " + owner } : {}),
    },
    body: JSON.stringify(data),
  });
}
type Watch = {
  active: boolean;
  next?: number;
  state?: string;
  message?: string;
  numbers?: string[];
  email: boolean;
};
type ForecastEvent = {
  station: string;
  kind: "arrival" | "departure" | "origin";
  scheduled: string;
  time: string | null;
  delay: number | null;
  percent: number[];
  reports: number;
};
type ForecastResult = {
  name: string;
  template: string;
  warning?: string;
  v5: { events: ForecastEvent[] };
};
const ranges = [
  "Early to 10 min",
  ">10 to 30 min",
  ">30 to 60 min",
  "Over 60 min",
];
function Forecasts({ events }: { events: ForecastEvent[] }) {
  return (
    <div className="v5">
      <div className="v5title">Forecast at {events[0].station}</div>
      <div className="v5cards">
        {events.map((e) => (
          <section key={e.kind}>
            <b>{e.kind === "arrival" ? "Arrival" : "Departure"}</b>
            <div className="v5clock">
              {e.time ? time(e.time) + " IST" : "Unavailable"}
            </div>
            <p>
              {e.time && e.delay !== null
                ? date(e.time) +
                  " · " +
                  (e.delay === 0
                    ? "On time"
                    : Math.abs(e.delay) +
                      " min " +
                      (e.delay < 0 ? "early" : "late"))
                : "Estimate precedes arrival"}
            </p>
            <small>
              Scheduled {date(e.scheduled)} · {time(e.scheduled)}
            </small>
            <div className="v5label">Delay probability</div>
            {e.percent.map((value, i) => (
              <div className="v5range" key={i}>
                {ranges[i]}
                <i>
                  <span style={{ width: value + "%" }} />
                </i>
                <b>{value}%</b>
              </div>
            ))}
            <small>
              {e.reports
                ? e.reports.toLocaleString() + " past reports"
                : "No matching station reports · fallback estimate"}
            </small>
          </section>
        ))}
      </div>
      <small>
        Early arrivals and departures count in the first range. Fog Mode can
        underestimate major delays.
      </small>
    </div>
  );
}

function SingleTrain() {
  const [result, setResult] = useState<ForecastResult>();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  return (
    <>
      <form
        aria-label="Single train forecast"
        className="v5form"
        onChange={() => {
          setResult(undefined);
          setMessage("");
        }}
        onSubmit={async (e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          setPending(true);
          setResult(undefined);
          setMessage("");
          try {
            const response = await request(
              "forecast",
              Object.fromEntries(data),
            );
            const body = await response.json();
            if (!response.ok) throw Error(body.error);
            setResult(body);
          } catch (err) {
            setMessage(
              err instanceof Error ? err.message : "Forecast unavailable",
            );
          } finally {
            setPending(false);
          }
        }}
      >
        <p>
          Enter the date the train starts its route and the station where you
          want a forecast.
        </p>
        <fieldset disabled={pending} className="v5fields">
          <label>
            Train number
            <input
              required
              name="number"
              inputMode="numeric"
              pattern="[0-9]{5,6}"
              defaultValue={examples.single.input.number}
            />
          </label>
          <label>
            Origin date
            <input
              required
              type="date"
              name="date"
              min="2026-09-02"
              defaultValue={examples.single.input.date}
            />
          </label>
          <label>
            Station code
            <input
              required
              name="station"
              defaultValue={examples.single.input.station}
              maxLength={12}
            />
          </label>
        </fieldset>
        <button className="primary" disabled={pending}>
          {pending ? "Calculating…" : "Predict delay"} <ArrowRight size={18} />
        </button>
        <div aria-live="polite">
          {message && <p>{message}</p>}
          {result && (
            <>
              <b>{result.name}</b>
              <Forecasts events={result.v5.events} />
              <p>
                Timetable from {result.template}. Service and schedule changes
                are unverified. {result.warning}
              </p>
            </>
          )}
        </div>
      </form>
    </>
  );
}

function Editor({
  q,
  submit,
  busy,
}: {
  q: Query;
  submit: (q: Query) => void;
  busy: boolean;
}) {
  const [v, set] = useState(q);
  const [single, setSingle] = useState(false);
  const cross = v.via !== v.board;
  function station(k: "via" | "board" | "to" | "origin", label: string) {
    return (
      <label>
        {label}
        <input
          required
          maxLength={5}
          pattern="[A-Z]{1,5}"
          placeholder={
            { via: "MTJ", board: "MTJ", origin: "AGC", to: "CHJ" }[k]
          }
          value={v[k]}
          onChange={(e) => {
            const code = e.target.value.trim().toUpperCase();
            set({
              ...v,
              [k]: code,
              ...(k === "via" && !cross ? { board: code } : {}),
              ...(k === "board" && code === v.via ? { travel: 0 } : {}),
            });
          }}
        />
      </label>
    );
  }
  const [custom, override] = useState(true);
  const [extras, toggle] = useState<number[]>([]);
  const minutes = custom
    ? v.minutes
    : 10 + extras.reduce((a, b) => a + [5, 8, 10, 5][b], 0);
  return (
    <section className="planner wrap">
      <div className="hero welcome">
        <Landscape />
        <div className="eyebrow">
          <Route size={16} /> Indian Railways
        </div>
        <h1>
          {single ? "When will my train arrive?" : "Will I make my connection?"}
        </h1>
        <p>
          {single
            ? "See how much delay to plan for at your stop."
            : "Check both trains and see how much time you’ll have to change."}
        </p>
      </div>
      <div className="plannerBody">
        <div className="switcher">
          <button
            type="button"
            aria-pressed={!single}
            disabled={busy}
            onClick={() => setSingle(false)}
          >
            <Route size={18} /> Connection
          </button>
          <button
            type="button"
            aria-pressed={single}
            disabled={busy}
            onClick={() => setSingle(true)}
          >
            <TrainFront size={18} /> Single train
          </button>
        </div>
        {single ? (
          <SingleTrain />
        ) : (
          <form
            aria-label="Add journey"
            onSubmit={(e) => {
              e.preventDefault();
              submit({ ...v, minutes });
            }}
          >
            <div className="planHeading">
              <h2>{q.numbers[0] ? "Edit journey" : "Add journey"}</h2>
              <div className="samples">
                Examples
                {examples.connections
                  .filter((c) => c.input.via === c.input.board)
                  .map(({ name, input }) => (
                    <button
                      key={name}
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        set({ ...v, ...input });
                        override(true);
                        toggle([]);
                      }}
                    >
                      {name}
                    </button>
                  ))}
              </div>
            </div>
            <div className="legs">
              {[0, 1].map((i) => (
                <fieldset className="leg" key={i} disabled={busy}>
                  <legend>
                    <span>{i + 1}</span>{" "}
                    {i ? "Connecting train" : "First train"}
                  </legend>
                  <div className="pair">
                    <label>
                      Train number
                      <input
                        required
                        aria-label={`Train ${i + 1} number`}
                        placeholder={i ? "14211" : "12627"}
                        inputMode="numeric"
                        pattern="[0-9]{5}"
                        maxLength={5}
                        value={v.numbers[i]}
                        onChange={(e) =>
                          set({
                            ...v,
                            numbers: v.numbers.map((n, j) =>
                              j === i ? e.target.value : n,
                            ),
                          })
                        }
                      />
                    </label>
                    <label>
                      Origin date
                      <input
                        required
                        type="date"
                        min="2026-09-02"
                        value={v.dates[i]}
                        onChange={(e) =>
                          set({
                            ...v,
                            dates: v.dates.map((d, j) =>
                              j === i ? e.target.value : d,
                            ),
                          })
                        }
                      />
                    </label>
                  </div>
                  <div className="pair">
                    {i
                      ? station("board", "Board at")
                      : station("origin", "Start at")}
                    {i
                      ? station("to", "Destination")
                      : station("via", "Change at")}
                  </div>
                </fieldset>
              ))}
            </div>
            <p>
              Use station codes and the date each train starts its route. For a
              transfer across town, change the boarding station.
            </p>
            <div className="transferArea">
              <div className="transferFields">
                {cross && v.via && v.board && (
                  <label>
                    {v.via} → {v.board} travel (min)
                    <input
                      required
                      type="number"
                      min="1"
                      max="1440"
                      value={v.travel || ""}
                      onChange={(e) =>
                        set({ ...v, travel: Number(e.target.value) })
                      }
                    />
                    <p>
                      Include waiting and traffic. Add walking separately below.
                    </p>
                  </label>
                )}
                <div className="row">
                  <b>Walking & access · {minutes} min</b>
                  <button
                    type="button"
                    className="link"
                    onClick={() => override(!custom)}
                  >
                    {custom ? "Estimate for me" : "Set walking time"}
                  </button>
                </div>
                {custom ? (
                  <input
                    aria-label="Transfer minutes"
                    type="number"
                    min="1"
                    max="180"
                    required
                    value={v.minutes || ""}
                    onChange={(e) =>
                      set({ ...v, minutes: Number(e.target.value) })
                    }
                  />
                ) : (
                  <>
                    <p>Start with 10 minutes. Add time for your needs.</p>
                    {[
                      "Heavy luggage",
                      "Older companion",
                      "Reduced mobility",
                      "Unknown platform",
                    ].map((name, i) => {
                      const n = [5, 8, 10, 5][i];
                      return (
                        <label className="flex gap-2" key={name}>
                          <input
                            type="checkbox"
                            checked={extras.includes(i)}
                            onChange={(e) =>
                              toggle(
                                e.target.checked
                                  ? [...extras, i]
                                  : extras.filter((x) => x !== i),
                              )
                            }
                          />
                          {name} (+{n} min)
                        </label>
                      );
                    })}
                  </>
                )}
                {cross && <b>Total transfer · {v.travel + minutes} min</b>}
              </div>
              <button className="primary" disabled={busy}>
                {busy ? "Checking…" : "Check connection"}{" "}
                <ArrowRight size={18} />
              </button>
            </div>
          </form>
        )}
      </div>
      <footer>
        <Info size={16} /> Estimates use historical journeys and saved
        schedules. Check live timings before travel.
      </footer>
    </section>
  );
}

const blank = {
  ...initial,
  mode: "offline",
  numbers: ["", ""],
  via: "",
  board: "",
  origin: "",
  to: "",
};
function App() {
  const [q, setQ] = useState<Query>(blank);
  const [r, setR] = useState<Result>();
  const [error, fail] = useState("");
  const [editing, edit] = useState(true);
  const [busy, loading] = useState(false);
  const [age, setAge] = useState(0);
  const [offline] = useState(true);
  const [live, enable] = useState(false);
  const [watch, setWatch] = useState<Watch>();
  const [locked, lock] = useState(false);
  async function monitor(action: string = "watch") {
    try {
      const res = await request(
        action,
        action === "start" ? q : action === "stop" ? {} : undefined,
      );
      const data = await res.json();
      if (!res.ok) throw Error(data.error);
      setWatch(data);
    } catch (e) {
      if (action !== "watch")
        fail(e instanceof Error ? e.message : "Monitor unavailable.");
    }
  }
  async function check(next: Query) {
    loading(true);
    fail("");
    try {
      const res = await request("assess", next);
      if (res.status === 403) lock(true);
      const data = await res.json();
      if (!res.ok) throw Error(data.error);
      setAge(0);
      setR(data);
      setQ(next);

      edit(false);
      window.scrollTo(0, 0);
    } catch (e) {
      fail(
        e instanceof Error &&
          !(e instanceof SyntaxError || e instanceof TypeError)
          ? e.message
          : "Connection check unavailable. Please retry.",
      );
    } finally {
      loading(false);
    }
  }
  const demo = q.mode === "demo";
  const planning = q.mode === "offline";

  useEffect(() => {
    if (demo || planning || !r) return;
    const checked = Date.now();
    const timer = setInterval(
      () => setAge(Math.floor((Date.now() - checked) / 60000)),
      10000,
    );
    return () => clearInterval(timer);
  }, [r]);
  const [a, b] = r?.legs || [];
  const oldest = r ? Math.max(...r.legs.map((t) => (t.age ?? 0) + age)) : 0;
  const stale = !demo && !planning && oldest > 30;
  const state = stale && r?.state !== "Missed" ? "Uncertain" : r?.state;
  const confidence = stale
    ? "Stale"
    : r?.confidence === "Unknown"
      ? "Unknown"
      : oldest >= 15
        ? "Low"
        : oldest >= 5
          ? "Moderate"
          : r?.confidence;
  const good = state === "Comfortable";
  const unknown = r && ["Uncertain", "Cancelled", "Missed"].includes(state!);
  if (locked)
    return (
      <main className="wrap">
        <form
          style={{ margin: "10vh auto" }}
          onSubmit={(e) => {
            e.preventDefault();
            sessionStorage.setItem(
              "fogAccess",
              String(new FormData(e.currentTarget).get("token")),
            );
            location.reload();
          }}
        >
          <h2>Fog Mode · Private dashboard</h2>
          <label>
            Owner access code
            <input name="token" type="password" required />
          </label>
          <button className="primary">Unlock dashboard</button>
        </form>
      </main>
    );
  return (
    <>
      <header>
        <nav className="row wrap">
          <div className="brand">
            <img src={fogMark} alt="" width="58" height="52" />
            <div>Fog <em>Mode</em></div>
          </div>
          {r ? (
            <button
              className="edit"
              disabled={busy}
              onClick={() => {
                fail("");
                edit(!editing);
                window.scrollTo(0, 0);
              }}
            >
              <Settings2 size={17} />
              {editing ? "Back to result" : "Edit journey"}
            </button>
          ) : (
            null
          )}
        </nav>
      </header>
      {error && (
        <div role="alert">
          {error}{" "}
          <button onClick={() => fail("")}>
            <X size={18} />
          </button>
        </div>
      )}
      <main className={editing || !r ? "" : "wrap"}>
        {editing || !r ? (
          <Editor q={q} busy={busy} submit={check} />
        ) : (
          <>
            <section className="hero">
              <Landscape />
              <div className="relative">
                <div className="eyebrow">
                  <CalendarDays size={15} />
                  {fmt(a.start, {
                    weekday: "short",
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                  })}
                  {demo ? " · Simulated" : ""}
                </div>
                <h1>
                  {a.origin} <ArrowRight /> {b.dest}
                </h1>
                <div className="via">
                  <MapPin size={16} />{" "}
                  {q.board === q.via
                    ? "Change at " + a.dest
                    : "Change stations · " + q.via + " → " + q.board}
                </div>
              </div>
            </section>
            {!planning && watch && (!demo || watch.active || watch.message) && (
              <section className="panel monitoring">
                <div>
                  <b>
                    {watch.active
                      ? "Monitoring " + watch.numbers?.join(" → ")
                      : "Automatic checks"}
                  </b>
                  <p>
                    {watch.active && watch.next
                      ? "Next check " +
                        new Date(watch.next * 1000).toLocaleTimeString(
                          "en-GB",
                          { timeZone: "Asia/Kolkata" },
                        ) +
                        " IST · "
                      : ""}
                    {watch.email
                      ? "Email requires confirmed subscription"
                      : "Local alerts only · Keep the server running"}
                  </p>
                  {watch.message && <p role="status">{watch.message}</p>}
                </div>
                {(watch.active || !demo) && (
                  <button
                    className="edit"
                    disabled={busy}
                    onClick={async () => {
                      loading(true);
                      await monitor(watch.active ? "stop" : "start");
                      loading(false);
                    }}
                  >
                    {watch.active ? "Stop monitoring" : "Start monitoring"}
                  </button>
                )}
              </section>
            )}
            <div className="gridbox">
              <div className="panel legs">
                <div className="row">
                  <h2>Your trains</h2>
                  <small>
                    {planning ? "Scheduled · IST" : "All times IST"}
                  </small>
                </div>
                {[a, b].map((t, i) => (
                  <div key={i}>
                    {i === 1 && (
                      <div className="walk">
                        <Footprints size={17} />
                        {r.required} min transfer <span>·</span>{" "}
                        {r.travel
                          ? q.via + " → " + q.board
                          : planning
                            ? "Change at " + q.via
                            : "Platform " + a.platform + " → " + b.platform}
                      </div>
                    )}
                    <div className="leg">
                      <div className="row">
                        <div className="train">
                          <TrainFront size={18} />
                          <b>{t.name}</b>
                          <small>{t.number}</small>
                        </div>
                        {planning ? (
                          <small>Train {i + 1}</small>
                        ) : t.age === null || t.age < 0 || t.age + age > 30 ? (
                          <span className="late">Update needed</span>
                        ) : (
                          <span className={t.delay > 0 ? "late" : "ok"}>
                            {t.delay > 0
                              ? t.delay + " min late"
                              : t.delay < 0
                                ? "Early"
                                : "On time"}
                          </span>
                        )}
                      </div>
                      <div className="track">
                        <div>
                          <strong>{time(t.start)}</strong>
                          <p>{t.origin}</p>
                        </div>
                        <div className="rail">
                          <i />
                          <i />
                        </div>
                        <div className="text-right">
                          <strong>{time(t.end)}</strong>
                          <p>{t.dest}</p>
                        </div>
                      </div>
                      {t.v5 && <Forecasts events={t.v5} />}
                      {t.modelTime &&
                        (t.modelOrigin ||
                          (t.age !== null && t.age + age <= 30)) &&
                        Date.parse(t.modelTime) > Date.now() && (
                          <div className="row meta">
                            <small>
                              Fog Mode ·{" "}
                              {t.modelOrigin
                                ? "origin model"
                                : "live estimate of"}{" "}
                              {i ? "departure" : "arrival"}
                            </small>
                            <b>
                              {date(t.modelTime)} · {time(t.modelTime)}
                            </b>
                          </div>
                        )}
                      {planning ? (
                        <small>
                          {date(t.start)} → {date(t.end)} · Timetable from{" "}
                          {t.template} {t.warning}
                        </small>
                      ) : (
                        <div className="row meta">
                          <small>
                            {date(t.start)}
                            {date(t.start) !== date(t.end)
                              ? " – " + date(t.end)
                              : ""}{" "}
                            · {i ? "Departs" : "Arrives"}{" "}
                            {t.platform === "?"
                              ? "platform pending"
                              : "PF " + t.platform}
                          </small>
                          <small>
                            {t.age === null || t.age < 0
                              ? "Update unknown"
                              : "Updated " + (t.age + age) + " min ago"}
                          </small>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              {planning ? (
                <OfflineRisk r={r} />
              ) : (
                <section
                  className={
                    "panel summary " + (good ? "green" : unknown ? "grey" : "")
                  }
                >
                  <div className="row">
                    <h2>Connection risk</h2>
                    {q.mode === "live" && (
                      <button
                        disabled={busy}
                        aria-label="Refresh"
                        onClick={() => check(q)}
                      >
                        <RefreshCw size={18} />
                      </button>
                    )}
                  </div>
                  <div className="status">
                    {good ? <CheckCircle2 /> : <TriangleAlert />}
                    {state}
                  </div>
                  <p>{advice[state!]}</p>
                  {r.legs.some((leg) => leg.modelTime || leg.v5) && (
                    <small>
                      Risk and alerts use RailRadar times. Fog Mode estimates
                      are for comparison.
                    </small>
                  )}
                  <div className="figures">
                    <div className="row">
                      <span>Time between trains</span>
                      <b>{r.available} min</b>
                    </div>
                    <div className="row">
                      <span>Walking & access</span>
                      <b>− {r.walking} min</b>
                    </div>
                    {r.travel > 0 && (
                      <div className="row">
                        <span>
                          {q.via} → {q.board}
                        </span>
                        <b>− {r.travel} min</b>
                      </div>
                    )}
                    <div className="row buffer">
                      <b>
                        {unknown
                          ? "Last estimate"
                          : r.margin < 0
                            ? "Time short"
                            : "Time to spare"}
                      </b>
                      <strong>
                        {unknown ? r.margin : Math.abs(r.margin)} min
                      </strong>
                    </div>
                  </div>
                  <div className="confidence">
                    <Radio size={17} />{" "}
                    {confidence === "Stale"
                      ? "Updates are stale"
                      : confidence + " data confidence"}
                  </div>
                </section>
              )}
            </div>
            {!planning && (
              <section className="panel backups">
                <div className="row">
                  <h2>Backup trains</h2>
                  <small>Scheduled · Verify before travel</small>
                </div>
                <p>
                  {b.origin} → {b.dest} · Ready to board from {date(r.ready)},{" "}
                  {time(r.ready)}
                </p>
                {r.alternatives.map((t) => (
                  <div className="row option" key={t.number + t.start}>
                    <div className="train">
                      <Route size={19} />
                      <b>{t.name}</b>
                      <small>{t.number}</small>
                    </div>
                    <div className="times">
                      {date(t.start)} <b>{time(t.start)}</b>
                      <ArrowRight size={16} />
                      <b>{time(t.end)}</b>
                      {date(t.end) !== date(t.start) && date(t.end)}
                    </div>
                  </div>
                ))}
                {a.alternativesUnavailable ? (
                  <p>Some schedules are unavailable.</p>
                ) : (
                  !r.alternatives.length && (
                    <p>No reachable departures found.</p>
                  )
                )}
              </section>
            )}
            <footer>
              <Info size={16} />
              {planning
                ? "Offline planning estimate · Verify schedules and platforms before travel."
                : demo
                  ? "Simulated train data · Change the scenario in Demo mode."
                  : "Refresh to update this snapshot. Verify platform and seat availability separately."}
            </footer>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

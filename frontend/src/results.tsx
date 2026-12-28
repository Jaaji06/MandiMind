import { Assistant, Contact } from "./Assistant";
import { catalogLabel } from "./catalogLabels";
import { useState } from "react";
import { useT } from "./i18n";
import { messages } from "./messages";
import createPlot from "react-plotly.js/factory";
import Plotly from "plotly.js-basic-dist-min";
import { FarmMap } from "./map";
import { money } from "./shared";
const Plot = createPlot(Plotly);
type Row = Record<string, any>;
const fmt = (n: number) =>
  n == null ? "—" : n.toLocaleString("en-IN", { maximumFractionDigits: 3 });
function Chart({
  title,
  points,
  unit,
  line = false,
  xlabel = "Mandi",
  accent = false,
}: {
  title: string;
  points: any[][];
  unit: string;
  line?: boolean;
  xlabel?: string;
  accent?: boolean;
}) {
  const t = useT();
  const rows = points.filter((p) => p[1] != null);
  if (!rows.length)
    return (
      <article>
        <h3>{title}</h3>
        {t("No observations available.", "ದಾಖಲೆಗಳು ಲಭ್ಯವಿಲ್ಲ.")}
      </article>
    );
  const color = accent ? "#ac6320" : "#197354";
  return (
    <article>
      <h3>{title}</h3>
      <Plot
        data={[
          {
            x: rows.map((p) => p[0]),
            y: rows.map((p) => p[1]),
            type: line ? "scatter" : "bar",
            mode: "lines+markers",
            marker: { color, size: 5 },
            line: { color, dash: accent ? "dot" : "solid" },
            hovertemplate: "%{x}<br>%{y:,.2f} " + unit + "<extra></extra>",
          },
        ]}
        layout={{
          height: 320,
          autosize: true,
          margin: { t: 12, b: 60, l: 74, r: 15 },
          font: {
            family: "DM Sans Variable, Noto Sans Kannada Variable",
            color: "#45584c",
          },
          xaxis: {
            title: { text: xlabel },
            automargin: true,
            type: line ? "date" : "category",
            tickangle: rows.length > 5 ? -35 : 0,
          },
          yaxis: {
            automargin: true,
            title: { text: unit },
            gridcolor: "#e7ece7",
            type: unit === "Risk level" ? "category" : "linear",
            categoryorder: "array",
            categoryarray: ["LOW", "MEDIUM", "HIGH"],
          },
        }}
        config={{
          responsive: true,
          displayModeBar: false,
          displaylogo: false,
          scrollZoom: false,
        }}
        style={{ width: "100%" }}
        useResizeHandler
      />
    </article>
  );
}
function Metrics({ items }: { items: Row }) {
  return (
    <dl>
      {Object.entries(items).map(([key, v]) => (
        <div key={key}>
          <dt>{key}</dt>
          <dd>{v ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}
function useLabels() {
  const t = useT();
  function label(x?: string) {
    if (!x) return t("unavailable");
    if (x.startsWith("Not operating on "))
      return t(x, "ವ್ಯಾಪಾರ ಇಲ್ಲ · " + x.slice(17));
    if (
      x.includes("unobserved open") ||
      x.includes("Mandi calendar is provisional") ||
      x.includes("Historical data is stale")
    )
      return t(
        x,
        [
          x.includes("stale") ? "ಹಳೆಯ ದತ್ತಾಂಶ. ಈಗಿನ ದರ ಎಂದು ಪರಿಗಣಿಸಬೇಡಿ." : "",
          x.includes("unobserved")
            ? (x.match(/\d+/)?.[0] || "") +
              " ಕಾಣೆಯಾದ ವ್ಯಾಪಾರ ದಿನಗಳ ದರವನ್ನು ಅಂದಾಜಿಸಲಾಗಿದೆ."
            : "",
          x.includes("provisional") ? "ತಾತ್ಕಾಲಿಕ ವೇಳಾಪಟ್ಟಿ. ಸ್ಥಳೀಯವಾಗಿ ವಿಚಾರಿಸಿ." : "",
        ].join(" "),
      );
    return t(
      x === "DAILY_CSV" ? "Daily CSV" : x === "LIVE_API"
        ? "Live API"
        : x === "HISTORICAL_FALLBACK"
          ? "Historical fallback"
          : x.replaceAll("_", " "),
      messages[x] || "ಮಾಹಿತಿ ಅಪೂರ್ಣವಾಗಿದೆ. ಮಾರಾಟದ ಮೊದಲು ಸ್ಥಳೀಯವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
    );
  }
  function schedule(v?: string) {
    if (!v) return t("unavailable");
    const days: Record<string, string> = {
      Mon: "ಸೋಮ",
      Tue: "ಮಂಗಳ",
      Wed: "ಬುಧ",
      Thu: "ಗುರು",
      Fri: "ಶುಕ್ರ",
      Sat: "ಶನಿ",
      Sun: "ಭಾನು",
    };
    const [d, k] = v.split(" · ");
    return (
      t(
        d,
        d.replace(/Mon|Tue|Wed|Thu|Fri|Sat|Sun/g, (a) => days[a]),
      ) +
      " · " +
      label(k?.toUpperCase())
    );
  }
  return { label, schedule };
}
function PriceRange({ point }: { point?: Row }) {
  const t = useT();
  const band = point?.interval;
  if (!band) return <small>{t("Insufficient data for a range", "ಬೆಲೆ ವ್ಯಾಪ್ತಿ ಅಂದಾಜಿಸಲು ಸಾಕಷ್ಟು ಮಾಹಿತಿ ಇಲ್ಲ")}</small>;
  return (
    <div>
      <strong>{money(band.lower)} – {money(band.upper)}</strong>{" "}
      <small>{t("per quintal", "ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್")}</small>
      <br />
      <small>
        {t("Historical coverage", "ಹಿಂದಿನ ಪರೀಕ್ಷೆಯಲ್ಲಿ ವ್ಯಾಪ್ತಿಯೊಳಗಿದ್ದ ದರಗಳು")} {band.coverage_pct}%
        {" · "}{band.tested} {t("test dates", "ಪರೀಕ್ಷಾ ದಿನಗಳು")}
        {band.coverage_pct < band.target_pct && t(" · Below target", " · ಗುರಿಗಿಂತ ಕಡಿಮೆ")}
      </small>
    </div>
  );
}

function Forecast({ data: d }: { data: Row }) {
  const t = useT(),
    { label } = useLabels(),
    best = d.analytical_result.best_selling_option;
  const [name, set] = useState(
    best?.mandi_name || Object.keys(d.forecasts)[0] || d.markets[0]?.mandi_name,
  );
  const m = d.markets.find((x: Row) => x.mandi_name === name),
    f = d.forecasts[name],
    series = f?.forecast || [],
    unit = t("unit");
  const actionable =
    f?.is_actionable && f.data_status !== "STALE" && series.length > 0;
  return (
    <section>
      <h2>{t("forecast")}</h2>
      <label>
        {t("Mandi", "ಮಾರುಕಟ್ಟೆ")}
        <select value={name} onChange={(e) => set(e.target.value)}>
          {d.markets.map((x: Row) => (
            <option key={x.mandi_name + x.district} value={x.mandi_name}>{catalogLabel(t, x.mandi_name)}</option>
          ))}
        </select>
      </label>
      <p className={actionable ? "" : "warn"}>
        {!series.length
          ? t(
              "No usable forecast returned for this mandi.",
              "ಈ ಮಾರುಕಟ್ಟೆಗೆ ಬಳಸಬಹುದಾದ ಮುನ್ಸೂಚನೆ ಇಲ್ಲ.",
            )
          : actionable
            ? t(
                "Usable estimate. Route, date and profit checks still apply.",
                "ಬಳಸಬಹುದಾದ ಅಂದಾಜು. ಮಾರ್ಗ, ದಿನಾಂಕ ಮತ್ತು ಲಾಭ ಪರಿಶೀಲನೆ ಅನ್ವಯಿಸುತ್ತದೆ.",
              )
            : t(
                "For reference only. Do not plan a sale from this forecast.",
                "ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ. ಈ ಅಂದಾಜಿನ ಆಧಾರದ ಮೇಲೆ ಮಾರಾಟ ನಿರ್ಧರಿಸಬೇಡಿ.",
              )}
      </p>
      {f && (
        <>
          <Metrics
            items={{
              [t("Model", "ಮಾದರಿ")]: f.selected_model,
              [t("Freshness", "ಮಾಹಿತಿಯ ಹೊಸತನ")]: label(f.data_status),
              [t("Last observation", "ಕೊನೆಯ ದಾಖಲೆ")]:
                f.latest_historical_date || m?.history.at(-1)?.[0],
              [t("Calendar", "ವೇಳಾಪಟ್ಟಿ")]: label(f.calendar_status),
            }}
          />
          {f.warning && <p className="warn">{label(f.warning)}</p>}
          {f.mae != null && f.rmse != null && (
            <small>
              {t(
                "Historical test errors for this series and model",
                "ಈ ಸರಣಿ ಮತ್ತು ಮಾದರಿಯ ಹಿಂದಿನ ಪರೀಕ್ಷೆಯ ದೋಷಗಳು",
              )}{" "}
              · MAE {money(f.mae)} · RMSE {money(f.rmse)}
            </small>
          )}
        </>
      )}
      <Chart
        title={t("Recorded prices", "ದಾಖಲಾದ ಬೆಲೆಗಳು")}
        points={m?.history || []}
        unit={unit}
        line
        xlabel={t("Observation date", "ದಾಖಲಾದ ದಿನ")}
      />
      {series.length > 0 && (
        <>
          <Chart
            title={t("Estimated prices", "ಅಂದಾಜು ಬೆಲೆಗಳು")}
            points={series.map((x: Row) => [
              x.estimated_date,
              x.predicted_modal_price,
            ])}
            unit={unit}
            line
            accent
            xlabel={t("Estimated date", "ಅಂದಾಜು ದಿನ")}
          />
          {actionable && d.summary.mode === "real" && (
            <>
              <h3>{t("Estimated price ranges", "ಅಂದಾಜು ಬೆಲೆ ವ್ಯಾಪ್ತಿ")}</h3>
              <p>{t(
                "The target is 90% coverage for each date. Historical coverage shows how often the actual price fell inside the range on later test dates. Future prices can fall outside it.",
                "ಪ್ರತಿ ದಿನಾಂಕದ ಗುರಿ 90%. ಹಿಂದಿನ ಪರೀಕ್ಷಾ ದಿನಗಳಲ್ಲಿ ನಿಜವಾದ ದರವು ಎಷ್ಟು ಬಾರಿ ವ್ಯಾಪ್ತಿಯೊಳಗಿತ್ತು ಎಂಬುದನ್ನು ತೋರಿಸಲಾಗಿದೆ. ಮುಂದಿನ ದರವು ಈ ವ್ಯಾಪ್ತಿಯಿಂದ ಹೊರಗಿರಬಹುದು."
              )}</p>
            </>
          )}
          {series.map((x: Row) => (
            <article key={x.estimated_date}>
              <div className="split">{x.estimated_date}<b>{money(x.predicted_modal_price)}</b></div>
              {actionable && d.summary.mode === "real" && <PriceRange point={x} />}
            </article>
          ))}
        </>
      )}
      <small>
        {t(
          "Estimates can change. Confirm trading dates with the mandi.",
          "ಅಂದಾಜು ಬದಲಾಗಬಹುದು. ವ್ಯಾಪಾರದ ದಿನವನ್ನು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಖಚಿತಪಡಿಸಿ.",
        )}
      </small>
    </section>
  );
}
function Markets({ data: d }: { data: Row }) {
  const t = useT(),
    { label, schedule } = useLabels(),
    [query, set] = useState(""),
    [sort, order] = useState("mandi_name");
  const r = d.analytical_result;
  const rows = d.markets
    .filter((m: Row) =>
      (m.mandi_name + " " + m.district + " " + catalogLabel(t, m.district))
        .toLowerCase()
        .includes(query.toLowerCase()),
    )
    .map((m: Row) => ({
      ...m,
      profit: r.ranked_selling_options.find(
        (x: Row) => x.mandi_name === m.mandi_name && x.district === m.district,
      )?.net_profit,
    }))
    .sort((a: Row, b: Row) =>
      sort === "mandi_name"
        ? a.mandi_name.localeCompare(b.mandi_name)
        : sort === "road_distance_km"
          ? (a[sort] ?? Infinity) - (b[sort] ?? Infinity)
          : (b[sort] ?? -Infinity) - (a[sort] ?? -Infinity),
    );
  return (
    <section>
      <h2>{t("Compare mandis", "ಮಾರುಕಟ್ಟೆ ಹೋಲಿಕೆ")}</h2>
      <div className="grid">
        <label>
          {t("Search by name or district", "ಹೆಸರು ಅಥವಾ ಜಿಲ್ಲೆಯಿಂದ ಹುಡುಕಿ")}
          <input value={query} onChange={(e) => set(e.target.value)} />
        </label>
        <label>
          {t("Sort by", "ಕ್ರಮಗೊಳಿಸಿ")}
          <select value={sort} onChange={(e) => order(e.target.value)}>
            <option value="mandi_name">{t("Name", "ಹೆಸರು")}</option>
            <option value="road_distance_km">{t("Nearest", "ಹತ್ತಿರದ")}</option>
            <option value="current_modal_price">
              {t("Highest price", "ಹೆಚ್ಚಿನ ದರ")}
            </option>
            <option value="profit">{t("net")}</option>
          </select>
        </label>
      </div>
      <FarmMap
        point={d.inputs.farmer_coordinates}
        markets={rows}
        best={r.best_selling_option?.mandi_name}
      />
      <small>
        {t(
          "Blue · farm. Amber · best option. Green · routed. Grey · other verified pins. A pin does not confirm opening hours.",
          "ನೀಲಿ · ಹೊಲ. ಕಿತ್ತಳೆ · ಉತ್ತಮ ಆಯ್ಕೆ. ಹಸಿರು · ಮಾರ್ಗ ಲಭ್ಯ. ಬೂದು · ಇತರ ದೃಢೀಕೃತ ಸ್ಥಳಗಳು. ವ್ಯಾಪಾರ ಸಮಯವನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
        )}
      </small>
      {rows.map((m: Row) => (
        <article key={m.mandi_name + m.district}>
          <h3>
            {catalogLabel(t, m.mandi_name)} · {catalogLabel(t, m.district)}
          </h3>
          {d.summary.mode === "real" ? label(m.data_source) : t("sim")} ·{" "}
          {d.summary.mode==="real" && m.price_provider && m.data_source==="LIVE_API" ? m.price_provider+" · " : ""}{m.latest_date || "—"}{" "}
          {m.latest_date &&
            m.latest_date < r.reference_date &&
            t(" · Older observation", " · ಹಳೆಯ ದಾಖಲೆ")}
          <Metrics
            items={{
              [t("unit")]: money(m.current_modal_price),
              [t("distance")]:
                m.road_distance_km == null
                  ? "—"
                  : m.road_distance_km + " " + t("km"),
              [t("net")]: money(m.profit),
              [t("Trading days", "ವ್ಯಾಪಾರ ದಿನಗಳು")]: schedule(m.schedule),
            }}
          />
          {m.history.length > 0 && (
            <small>
              {t("Historical record", "ಹಿಂದಿನ ದಾಖಲೆ")} · {m.history.at(-1)[0]} ·{" "}
              {money(m.history.at(-1)[1])}{" "}
              {m.indicative != null &&
                t(
                  " · Illustrative same-day return only ",
                  " · ಉದಾಹರಣೆಯ ಅಂದಾಜು ಆದಾಯ ಮಾತ್ರ ",
                )}
              {m.indicative != null && money(m.indicative)}
            </small>
          )}
        </article>
      ))}
    </section>
  );
}
function Risk({ option: o }: { option: Row }) {
  const t = useT(),
    { label } = useLabels(),
    v = o.risk_assessment || {};
  return (
    <article>
      <h3>
        {catalogLabel(t, o.mandi_name)} · {label(v.overall_risk)}
      </h3>
      <Metrics
        items={{
          [t("Price fluctuations", "ಬೆಲೆ ಏರಿಳಿತ")]: label(v.price_risk),
          [t("Data risk", "ಮಾಹಿತಿಯ ಅಪಾಯ")]: label(v.data_risk),
          [t("Forecast reliability", "ಮುನ್ಸೂಚನೆಯ ವಿಶ್ವಾಸಾರ್ಹತೆ")]: label(
            v.forecast_risk,
          ),
          [t("Trend", "ಪ್ರವೃತ್ತಿ")]: label(v.trend),
        }}
      />
      <p>{v.forecast_risk === "POOR" || v.data_risk === "HIGH"
        ? t("The estimate is less reliable. Check the mandi price before deciding.",
            "ಅಂದಾಜಿನ ವಿಶ್ವಾಸಾರ್ಹತೆ ಕಡಿಮೆ. ನಿರ್ಧಾರಕ್ಕೂ ಮುನ್ನ ಮಾರುಕಟ್ಟೆ ದರ ಪರಿಶೀಲಿಸಿ.")
        : t("Confirm the price and trading hours before travelling.",
            "ಪ್ರಯಾಣಕ್ಕೂ ಮುನ್ನ ದರ ಮತ್ತು ವ್ಯಾಪಾರದ ಸಮಯ ಖಚಿತಪಡಿಸಿ.")}</p>
      <details>
        <summary>{t("Technical details", "ತಾಂತ್ರಿಕ ವಿವರಗಳು")}</summary>
        {v.evaluated_model && <p>{t("Forecast model", "ಮುನ್ಸೂಚನೆ ಮಾದರಿ")} · {
          v.evaluated_model === "Naive" ? t("Naive (last observed price)", "ಕೊನೆಯ ದಾಖಲಾದ ಬೆಲೆ ಆಧಾರಿತ ಮಾದರಿ") : v.evaluated_model
        }</p>}
        {v.last_observation && <p>{t("Last observation", "ಕೊನೆಯ ದಾಖಲೆ")} · {v.last_observation}</p>}
        {v.warning_flags?.filter((w: string) => w !== "The deployed model is the Naive baseline." || !v.evaluated_model)
          .map((w: string) => <p key={w}>{label(w)}</p>)}
      </details>
    </article>
  );
}
export default function Dashboard({
  data: d,
  retry,
  busy,
}: {
  data: Row;
  retry: () => void;
  busy: boolean;
}) {
  const t = useT(),
    { label, schedule } = useLabels(),
    [tab, view] = useState(0),
    [index, choose] = useState(0);
  const r = d.analytical_result,
    b = r.best_selling_option,
    s = d.summary,
    opts: Row[] = r.ranked_selling_options,
    lower = r.best_lower_risk_option,
    demo = s.mode !== "real";
  const unique = opts.filter(
    (o, i) =>
      opts.findIndex(
        (x) => x.mandi_name === o.mandi_name && x.district === o.district,
      ) === i,
  );
  const o = opts[index],
    market = d.markets.find(
      (m: Row) => m.mandi_name === b?.mandi_name && m.district === b.district,
    );
  function parts(x: Row) {
    const p = d.breakdown[x.mandi_name + x.selling_date];
    return p && Math.abs(p.total_cost - x.total_expenses) <= 0.001 ? p : null;
  }
  const cost = o && parts(o);
  const title = b
    ? r.decision === "SELL_NOW"
      ? t("Sell now", "ಈಗ ಮಾರಿ")
      : t("Wait and sell", "ಕಾದು ಮಾರಿ")
    : t(
        r.status === "NO_PROFITABLE_SELLING_OPTIONS"
          ? "profitable"
          : "eligible",
      );
  const source = (x: Row) =>
    demo ? t("Simulation", "ಮಾದರಿ") : label(x.data_source);
  function option(v: Row, i: number) {
    return (
      <article key={i}>
        <h3>
          {i + 1}. {catalogLabel(t, v.mandi_name)} · {catalogLabel(t, v.district)}
        </h3>
        {v.selling_date} · {source(v)}
        <Metrics
          items={{
            [t("net")]: money(v.net_profit),
            [t("distance")]: fmt(v.road_distance_km) + " " + t("km"),
            [t("risk")]: label(v.risk_assessment?.overall_risk),
            [t("expenses")]: money(v.total_expenses),
          }}
        />
        <Contact data={d} name={v.mandi_name} compact />
      </article>
    );
  }
  // Keep the full analytical flags on each mandi. Summarize only decision-level issues here.
  const hidden = new Set([
    "The recommended mandi has medium overall market risk.",
    "Long gaps exist across expected mandi selling sessions.",
    "The deployed model is the Naive baseline.",
    "Mandi operating calendar is provisional; session-based freshness and gap metrics are estimates.",
    "Includes historical fallback prices. Never travel based on these alone.",
  ]);
  const notices = [...new Set<string>(r.warnings || [])].filter(w => !hidden.has(w))
    .map(w => w === "No eligible immediate-selling option with a reliable same-day price."
      ? t("No eligible sale today at a confirmed price.", "ಖಚಿತ ದರದಲ್ಲಿ ಇಂದು ಮಾರಾಟಕ್ಕೆ ಅರ್ಹ ಆಯ್ಕೆ ಇಲ್ಲ.")
      : label(w));
  const info: Record<string, string> = {
    choice: b
      ? title +
        " · " +
        catalogLabel(t, b.mandi_name) +
        " · " +
        b.selling_date +
        " · " +
        money(b.net_profit)
      : "",
    reason: b
      ? t(
          "This option gives the highest estimated net return among those evaluated.",
          "ಪರಿಶೀಲಿಸಿದ ಆಯ್ಕೆಗಳಲ್ಲಿ ಇದರಿಂದ ಹೆಚ್ಚಿನ ನಿವ್ವಳ ಆದಾಯ ಸಿಗಬಹುದು.",
        )
      : title,
    expenses: b
      ? t(
          "After spoilage, saleable quantity in quintals",
          "ಹಾಳಾದ ಭಾಗ ಕಳೆದ ಮೇಲೆ ಮಾರಬಹುದಾದ ಕ್ವಿಂಟಾಲ್",
        ) +
        " · " +
        fmt(b.saleable_quantity) +
        " · " +
        t("expenses") +
        " " +
        money(b.total_expenses)
      : "",
    comparison:
      r.benefit_of_waiting != null
        ? t("Change from waiting", "ಕಾದರೆ ವ್ಯತ್ಯಾಸ") +
          " · " +
          money(r.benefit_of_waiting)
        : "",
    risk: b ? t("risk") + " · " + label(b.risk_assessment?.overall_risk) : "",
    next: t(
      "Review your costs and the reasons for exclusion.",
      "ವೆಚ್ಚ ಮತ್ತು ಆಯ್ಕೆ ಕೈಬಿಟ್ಟ ಕಾರಣ ಪರಿಶೀಲಿಸಿ.",
    ),
    warnings:
      notices.join(" ") ||
      t("Returns may vary.", "ಆದಾಯ ಬದಲಾಗಬಹುದು."),
    check: t(
      "Confirm the price, opening hours and transport cost before travelling.",
      "ಹೊರಡುವ ಮುನ್ನ ದರ, ವ್ಯಾಪಾರದ ಸಮಯ ಮತ್ತು ಸಾರಿಗೆ ವೆಚ್ಚ ಖಚಿತಪಡಿಸಿ.",
    ),
  };
  const tabs = [
    t("Decision", "ನಿರ್ಧಾರ"),
    t("Mandis", "ಮಾರುಕಟ್ಟೆಗಳು"),
    t("forecast"),
    t("expenses"),
    t("Risk", "ಅಪಾಯ"),
  ];
  return (
    <>
      {demo && <p className="banner">{t("sim")}</p>}
      <div className="verdict">
        <small>
          {catalogLabel(t, s.crop)} · {catalogLabel(t, s.district)} · {r.reference_date}
        </small>
        <h1>
          {title}
          {b ? " · " + catalogLabel(t, b.mandi_name) : ""}
        </h1>
        {b ? (
          <>
            <strong>
              {catalogLabel(t, b.district)} · {b.selling_date}
            </strong>
            <p>{t("net")}</p>
            <div className="figure">{money(b.net_profit)}</div>
            <Metrics
              items={{
                [t("unit")]: money(b.selling_price_per_quintal),
                [t("Price source", "ಬೆಲೆಯ ಮೂಲ")]: source(b),
                [t("distance")]: fmt(b.road_distance_km) + " " + t("km"),
                [t("Transport", "ಸಾರಿಗೆ")]: money(parts(b)?.transport_cost),
                [t("expenses")]: money(b.total_expenses),
                [t("risk")]: label(b.risk_assessment?.overall_risk),
              }}
            />
            {b.data_source === "FORECAST" &&
              d.forecasts[b.mandi_name]?.latest_historical_date && (
                <p>
                  {t(
                    "Forecast based on data through",
                    "ಮುನ್ಸೂಚನೆಗೆ ಬಳಸಿದ ಕೊನೆಯ ದಾಖಲೆ",
                  )}{" "}
                  · {d.forecasts[b.mandi_name].latest_historical_date}
                </p>
              )}
            {b.data_source === "FORECAST" && d.summary.mode === "real" &&
              d.forecasts[b.mandi_name]?.is_actionable && (
              <div>
                <p>{t("Estimated price range · 90% target, not guaranteed", "ಅಂದಾಜು ಬೆಲೆ ವ್ಯಾಪ್ತಿ · 90% ಗುರಿ, ಖಾತರಿ ಇಲ್ಲ")}</p>
                <PriceRange point={d.forecasts[b.mandi_name].forecast.find(
                  (x: Row) => x.estimated_date === b.selling_date
                )} />
              </div>
            )}
            {b.forecast_warning && <small>{t("Confirm trading hours before travelling.", "ಪ್ರಯಾಣಕ್ಕೂ ಮುನ್ನ ವ್ಯಾಪಾರದ ಸಮಯ ಖಚಿತಪಡಿಸಿ.")}</small>}
            <small>
              {t("Trading days", "ವ್ಯಾಪಾರ ದಿನಗಳು")} · {schedule(market?.schedule)}
            </small>
            <p>
              {t(
                "Highest expected return among the eligible options evaluated. Cultivation costs are excluded unless entered.",
                "ಪರಿಶೀಲಿಸಿದ ಅರ್ಹ ಆಯ್ಕೆಗಳಲ್ಲಿ ಗರಿಷ್ಠ ಅಂದಾಜು ಆದಾಯ. ನಮೂದಿಸದ ಕೃಷಿ ವೆಚ್ಚ ಸೇರಿಲ್ಲ.",
              )}
            </p>
          </>
        ) : (
          <p>
            {r.status === "NO_PROFITABLE_SELLING_OPTIONS"
              ? t(
                  "Review transport charges and local prices. No evaluated option returned a profit.",
                  "ಸಾರಿಗೆ ವೆಚ್ಚ ಮತ್ತು ಸ್ಥಳೀಯ ದರ ಪರಿಶೀಲಿಸಿ. ಪರಿಶೀಲಿಸಿದ ಆಯ್ಕೆಗಳಲ್ಲಿ ಲಾಭವಿಲ್ಲ.",
                )
              : t(
                  "Check travel range, road access and fresh prices. See exclusions below.",
                  "ಪ್ರಯಾಣ ಮಿತಿ, ರಸ್ತೆ ಮತ್ತು ಹೊಸ ದರ ಪರಿಶೀಲಿಸಿ. ಕೆಳಗೆ ಕಾರಣ ನೋಡಿ.",
                )}
          </p>
        )}
      </div>
      {b && <Contact data={d} name={b.mandi_name} />}
      {!b && s.reliability.stale > 0 && (
        <p className="warn">{t("Stale forecasts are for reference only.", "ಹಳೆಯ ಮುನ್ಸೂಚನೆಗಳು ಮಾಹಿತಿಗಾಗಿ ಮಾತ್ರ.")}</p>
      )}
      {notices.map(w => <p key={w} className="warn">{w}</p>)}
      <div className="tabs">
        {tabs.map((x, i) => (
          <button
            key={i}
            aria-pressed={tab === i}
            className={tab === i ? "" : "light"}
            onClick={() => view(i)}
          >
            {x}
          </button>
        ))}
      </div>
      <div hidden={tab !== 0}>
        <>
          {s.advisory?.en && s.advisory?.kn && (
            <section className="farmer-advice">
              <small>{s.source === "Gemini"
                ? t("Gemini-assisted · figures from MandiMind", "ಜೆಮಿನಿ ನೆರವು · ಅಂಕಿ ಅಂಶಗಳು ಮಂಡಿಮೈಂಡ್‌ನಿಂದ")
                : t("MandiMind · standard guidance", "ಮಂಡಿಮೈಂಡ್ · ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ")}</small>
              <h2>{b ? t("Why this option?", "ಈ ಆಯ್ಕೆ ಏಕೆ?") : t("What to check next", "ಮುಂದೆ ಏನು ಪರಿಶೀಲಿಸಬೇಕು?")}</h2>
              {s.advisory.en.lines.map((line: string, i: number) => (
                <p key={i}>{t(line, s.advisory.kn.lines[i])}</p>
              ))}
            </section>
          )}
          <Assistant data={d} />
          <section>
            <h2>{t("Before you travel", "ಪ್ರಯಾಣಕ್ಕೂ ಮುನ್ನ")}</h2>
            <p>
              {t(
                "Confirm the price, opening hours and vehicle charge with the mandi. Estimates may change.",
                "ಮಾರುಕಟ್ಟೆ ದರ, ವ್ಯಾಪಾರ ಸಮಯ ಮತ್ತು ವಾಹನ ಬಾಡಿಗೆ ಖಚಿತಪಡಿಸಿ. ಅಂದಾಜು ಬದಲಾಗಬಹುದು.",
              )}
            </p>
            {s.block_order && (
              <details>
                <summary>
                  {t("How this decision was made", "ಈ ನಿರ್ಧಾರದ ಕಾರಣ")}
                </summary>
                {s.block_order.map((key: string) =>
                  info[key] ? <p key={key}>{info[key]}</p> : null,
                )}
              </details>
            )}
            {r.benefit_of_waiting != null && (
              <strong>
                {t("Change in return from waiting", "ಕಾದರೆ ಆದಾಯದ ವ್ಯತ್ಯಾಸ")} ·{" "}
                {money(r.benefit_of_waiting)}
              </strong>
            )}
            {lower && (
              <>
                <h3>{t("Lower-risk alternative", "ಕಡಿಮೆ ಅಪಾಯದ ಆಯ್ಕೆ")}</h3>
                {catalogLabel(t, lower.mandi_name)} · {lower.selling_date} ·{" "}
                {money(lower.net_profit)}
                <p>
                  {t("Return given up", "ಬಿಟ್ಟುಕೊಡುವ ಆದಾಯ")} ·{" "}
                  {money(r.profit_tradeoff_for_lower_risk)}
                </p>
              </>
            )}
            {r.search_expanded && (
              <p>
                {t(
                  "Search expanded beyond nearby markets within your travel limit.",
                  "ಪ್ರಯಾಣ ಮಿತಿಯೊಳಗೆ ಇತರ ಮಾರುಕಟ್ಟೆಗಳನ್ನೂ ಪರಿಶೀಲಿಸಲಾಗಿದೆ.",
                )}
              </p>
            )}
            {d.inputs.harvest_date && (
              <small>
                {t("Recorded harvest date only", "ದಾಖಲಿಸಿದ ಕೊಯ್ಲು ದಿನ ಮಾತ್ರ")} ·{" "}
                {d.inputs.harvest_date}
              </small>
            )}
          </section>
          {unique.length > 0 && (
            <>
              <h2>
                {t(
                  "Best option per mandi, in rank order",
                  "ಕ್ರಮವಾಗಿ ಪ್ರತಿ ಮಾರುಕಟ್ಟೆಯ ಉತ್ತಮ ಆಯ್ಕೆ",
                )}
              </h2>
              <div className="grid">{unique.map(option)}</div>
            </>
          )}
          {r.excluded_options.length > 0 && (
            <details open={!b}>
              <summary>
                {t("Why options were excluded", "ಆಯ್ಕೆಗಳನ್ನು ಕೈಬಿಟ್ಟ ಕಾರಣ")} (
                {r.excluded_options.length})
              </summary>
              {r.excluded_options.map((e: Row, i: number) => (
                <article key={i}>
                  <b>
                    {catalogLabel(t, e.mandi_name)} {e.selling_date}
                  </b>
                  <p>{label(e.reason)}</p>
                  {e.warning && <small>{label(e.warning)}</small>}
                </article>
              ))}
            </details>
          )}
        </>
      </div>
      {tab === 1 && <Markets data={d} />}
      {tab === 2 && <Forecast data={d} />}
      {tab === 3 &&
        (o ? (
          <section>
            <h2>{t("expenses")}</h2>
            <label>
              {t("Selling option", "ಮಾರಾಟ ಆಯ್ಕೆ")}
              <select value={index} onChange={(e) => choose(+e.target.value)}>
                {opts.map((x, i) => (
                  <option key={i} value={i}>
                    {catalogLabel(t, x.mandi_name)} · {x.selling_date} · {money(x.net_profit)}
                  </option>
                ))}
              </select>
            </label>
            <Metrics
              items={{
                [t("Original (q)", "ಮೂಲ (ಕ್ವಿಂ.)")]: fmt(
                  d.inputs.quantity_quintals,
                ),
                [t("Saleable (q)", "ಮಾರಬಹುದಾದ (ಕ್ವಿಂ.)")]: fmt(
                  o.saleable_quantity,
                ),
                [t("Storage days", "ಸಂಗ್ರಹ ದಿನಗಳು")]: o.storage_days,
                [t("Gross proceeds", "ಒಟ್ಟು ಆದಾಯ")]: money(o.total_revenue),
                [t("expenses")]: money(o.total_expenses),
                [t("net")]: money(o.net_profit),
              }}
            />
            {cost ? (
              <Metrics
                items={{
                  [t("Transport", "ಸಾರಿಗೆ")]: money(cost.transport_cost),
                  [t("Storage", "ಸಂಗ್ರಹಣೆ")]: money(cost.storage_cost),
                  [t("Handling", "ಹೇರಿಕೆ")]: money(cost.handling_cost),
                  [t("Other", "ಇತರೆ")]: money(cost.other_costs),
                }}
              />
            ) : (
              t("unavailable")
            )}
            {opts.length > 1 && (
              <Chart
                title={t("net")}
                points={opts.map((x) => [
                  catalogLabel(t, x.mandi_name) + " " + x.selling_date,
                  x.net_profit,
                ])}
                unit="₹"
                xlabel={t("Mandi and date", "ಮಾರುಕಟ್ಟೆ ಮತ್ತು ದಿನ")}
              />
            )}
          </section>
        ) : (
          t("unavailable")
        ))}
      {tab === 4 && (
        <section>
          <h2>{t("risk")}</h2>
          {unique.length
            ? t(
                "Price risk reflects fluctuations. Data risk reflects old or missing records. Forecast reliability reflects past performance.",
                "ಬೆಲೆ ಅಪಾಯ ಏರಿಳಿತ ಸೂಚಿಸುತ್ತದೆ. ಹಳೆಯ ಅಥವಾ ಅಪೂರ್ಣ ದಾಖಲೆಗಳಿಂದ ಮಾಹಿತಿ ಅಪಾಯ ಹೆಚ್ಚುತ್ತದೆ. ಮುನ್ಸೂಚನೆಯ ವಿಶ್ವಾಸಾರ್ಹತೆ ಹಿಂದಿನ ಫಲಿತಾಂಶ ಆಧರಿಸಿದೆ.",
              )
            : t("unavailable")}
          {unique.map((x, i) => (
            <Risk key={i} option={x} />
          ))}
        </section>
      )}
      <p>
        {d.persistence === "saved"
          ? t("Summary saved", "ಸಾರಾಂಶ ಉಳಿಸಲಾಗಿದೆ")
          : t(
              "Database save unavailable. Keep this result open.",
              "ದತ್ತಸಂಚಯದಲ್ಲಿ ಉಳಿಸಲಾಗಿಲ್ಲ. ಫಲಿತಾಂಶ ತೆರೆದಿಡಿ.",
            )}
      </p>
      <button disabled={busy} onClick={retry}>
        {t("New analysis", "ಹೊಸ ವಿಶ್ಲೇಷಣೆ")}
      </button>
      {demo && (
        <details>
          <summary>{t("Demo workflow", "ಮಾದರಿ ಕಾರ್ಯಪ್ರವಾಹ")}</summary>
          <code lang="en">{d.steps.join(" → ")}</code>
          <p>
            {s.source === "Template" ? t("Template", "ಮಾದರಿ ವಿವರಣೆ") : "Gemini"}
          </p>
        </details>
      )}
    </>
  );
}

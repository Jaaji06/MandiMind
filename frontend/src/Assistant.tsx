import { catalogLabel } from "./catalogLabels";
import { localAddress, localHours } from "./directoryKn";
import { createPortal } from "react-dom";
import { X, MessageCircleMore } from "lucide-react";

function Farmer() {
  return (
    <svg viewBox="0 0 88 88" aria-hidden="true" className="mm-farmer">
      <circle cx="44" cy="44" r="43" fill="#dff5be" />
      <path d="M18 77Q23 60 44 61T70 77Q44 96 18 77" fill="#18705b" />
      <path d="M30 66L38 85M58 66L50 85" stroke="#ffdf72" strokeWidth="6" />
      <path d="M34 60Q44 85 54 60" fill="#ef995e" />
      <g stroke="#432e24" strokeWidth="2.3" strokeLinejoin="round">
        <circle cx="18" cy="49" r="6" fill="#ffbb7f" />
        <circle cx="70" cy="49" r="6" fill="#ffbb7f" />
        <rect x="18" y="20" width="52" height="48" rx="23" fill="#ffc38b" />
        <path
          d="M18 48Q12 18 44 18T70 48Q62 46 60 34Q44 41 29 34Q26 44 18 48"
          fill="#432e24"
        />
        <path d="M20 31Q23 8 44 8Q65 8 68 31" fill="#ffcd61" />
        <path d="M22 24Q44 17 66 24L67 31H21Z" fill="#20815d" />
        <path
          d="M7 36Q8 25 44 25T81 36Q79 39 67 36Q44 31 21 36Q9 39 7 36Z"
          fill="#ffd978"
        />
      </g>
      <path
        d="M49 22Q48 9 37 10Q39 21 49 22M49 22Q49 7 62 6Q61 18 49 22"
        fill="#61b44d"
        stroke="#135640"
        strokeWidth="1.8"
      />
      {[32, 56].map((cx) => (
        <g key={cx}>
          <ellipse cx={cx} cy="47" rx="3.6" ry="4.8" fill="#37271f" />
          <circle cx={cx - 1} cy="45.6" r="1.25" fill="#fff" />
          <ellipse
            cx={cx === 32 ? 27 : 61}
            cy="54"
            rx="4.6"
            ry="2.5"
            fill="#f38c71"
          />
        </g>
      ))}
      <path
        d="M38 54Q44 59 50 54Q44 67 38 54"
        fill="#923e32"
        stroke="#502c22"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}
import { useState, useEffect, useRef } from "react";
import { api } from "./services";
import { useT } from "./i18n";
import { money } from "./shared";
type Row = Record<string, any>;
type T = ReturnType<typeof useT>;

export function Contact({
  data,
  name,
  compact = false,
}: {
  data: Row;
  name: string;
  compact?: boolean;
}) {
  const t = useT(),
    c = data.contacts?.[name];
  if (data.summary.mode !== "real") return null;
  const heading = t("Mandi contact", "ಮಾರುಕಟ್ಟೆ ಸಂಪರ್ಕ");
  const info = c ? (
    <div className="directory">
      <div>
        <strong>{t("Phone", "ದೂರವಾಣಿ")}</strong>
        {c.phones.length
          ? c.phones.map((p: Row) =>
              p.dial ? (
                <a key={p.dial} href={"tel:" + p.dial}>
                  {p.label}
                </a>
              ) : (
                <span key={p.label}>
                  {p.label} · {t("Verify number", "ಸಂಖ್ಯೆ ಪರಿಶೀಲಿಸಿ")}
                </span>
              ),
            )
          : t("unavailable")}
      </div>
      <div>
        <strong>{t("Email", "ಇಮೇಲ್")}</strong>
        {/^[\w.+-]+@[\w.-]+\.[a-z]{2,}$/i.test(c.email) ? (
          <a href={"mailto:" + c.email}>{c.email}</a>
        ) : (
          c.email || t("unavailable")
        )}
      </div>
      <div>
        <strong>{t("Address", "ವಿಳಾಸ")}</strong>
        {localAddress(t, c.address) || t("unavailable")}
      </div>
      <small>
        {c.hours && (
          <>
            {t("Listed hours", "ಪಟ್ಟಿಯಲ್ಲಿನ ಸಮಯ")} · {localHours(t, c.hours)} ·{" "}
          </>
        )}
        {t(
          "Provisional directory. Confirm details before travelling.",
          "ತಾತ್ಕಾಲಿಕ ಮಾಹಿತಿ. ಪ್ರಯಾಣಕ್ಕೂ ಮುನ್ನ ವಿವರ ಖಚಿತಪಡಿಸಿ.",
        )}
      </small>
    </div>
  ) : (
    <p>{t("Contact details unavailable.", "ಸಂಪರ್ಕ ವಿವರಗಳು ಲಭ್ಯವಿಲ್ಲ.")}</p>
  );
  return compact ? (
    <details>
      <summary>{heading}</summary>
      {info}
    </details>
  ) : (
    <section className="main-contact">
      <h2>
        {heading} · {name}
      </h2>
      {info}
    </section>
  );
}

const rules: Record<string, RegExp> = {
  contact: /contact|phone|address|email|call|hours|ಸಂಪರ್ಕ|ವಿಳಾಸ|ಫೋನ್|ಸಮಯ|ದೂರವಾಣಿ/,
  safest: /safest|least risk|low(er|est) risk|ಕಡಿಮೆ ಅಪಾಯ|ಅಪಾಯ ಕಡಿಮೆ/,
  risk: /risk|safe|ಅಪಾಯ|ಸುರಕ್ಷ/,
  expenses: /cost|expense|transport|charge|fee|ವೆಚ್ಚ|ಖರ್ಚು|ಸಾರಿಗೆ|ಬಾಡಿಗೆ/,
  waiting: /wait|today|tomorrow|later|days|store|ಕಾಯ|ಇಂದು|ನಾಳೆ|ದಿನ|ಸಂಗ್ರಹ/,
  compare: /compar|better|alternative|second|versus|\bvs\b|ಹೋಲಿ|ಬೇರೆ|ಎರಡನೇ/,
  price: /price|rate|forecast|ಬೆಲೆ|ದರ|ಮುನ್ಸೂಚನೆ/,
  why: /why|recommend|profit|return|ಏಕೆ|ಯಾಕೆ|ಆದಾಯ|ಲಾಭ/,
};
export function localTopic(q: string, previous: string) {
  const text = q.toLowerCase();
  return (
    Object.keys(rules).find((k) => rules[k].test(text)) ||
    (/what about|how about|and |ಮತ್ತೆ|ಹಾಗಾದರೆ|apmc/.test(text)
      ? previous
      : "unknown")
  );
}
import {
  Sprout,
  ArrowUp,
  RotateCcw,
  Sparkles,
  MapPin,
  ChevronDown,
} from "lucide-react";
import "./conversation.css";
export function answer(d: Row, topic: string, x: Row | undefined, t: T) {
  const r = d.analytical_result,
    b = r.best_selling_option,
    rows: Row[] = r.ranked_selling_options;
  if (!b || !x)
    return r.status === "NO_PROFITABLE_SELLING_OPTIONS"
      ? t(
          "None of the sales I checked would cover your costs. Can you confirm the vehicle charge? If it changes, run the analysis again.",
          "ಪರಿಶೀಲಿಸಿದ ಯಾವುದೇ ಮಾರಾಟದಿಂದ ನಿಮ್ಮ ವೆಚ್ಚ ಸರಿದೂಗುವುದಿಲ್ಲ. ವಾಹನ ಬಾಡಿಗೆ ಖಚಿತಪಡಿಸಿ. ಬದಲಾದರೆ ಮತ್ತೆ ವಿಶ್ಲೇಷಿಸಿ.",
        )
      : t(
          "I couldn’t find a sale that passed all the checks. Open the exclusions below to see what ruled out each mandi.",
          "ಎಲ್ಲ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸಿದ ಮಾರಾಟ ಸಿಗಲಿಲ್ಲ. ಪ್ರತಿ ಮಾರುಕಟ್ಟೆಯನ್ನು ಕೈಬಿಟ್ಟ ಕಾರಣಗಳನ್ನು ಕೆಳಗೆ ನೋಡಿ.",
        );
  const day = (o: Row) =>
    new Date(o.selling_date + "T00:00:00Z").toLocaleDateString(
      t("en-IN", "kn-IN"),
      { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" },
    );
  const n = x.mandi_name,
    p = d.breakdown?.[n + x.selling_date],
    net = money(b.net_profit);
  const best = t(
    `${catalogLabel(t, b.mandi_name)} on ${day(b)} had the highest estimated return. You could keep ${net} after costs.`,
    `ಪರಿಶೀಲಿಸಿದ ಆಯ್ಕೆಗಳಲ್ಲಿ ${day(b)} ರಂದು ${catalogLabel(t, b.mandi_name)} ನಲ್ಲಿ ವೆಚ್ಚ ಕಳೆದ ಬಳಿಕ ಅತಿ ಹೆಚ್ಚು ಆದಾಯ ಸಿಗುವ ಅಂದಾಜಿದೆ. ಅದು ${net}.`,
  );
  const risk = (o: Row) => o.risk_assessment?.overall_risk;
  const level = (s: string) =>
    ({
      LOW: t("low", "ಕಡಿಮೆ"),
      MEDIUM: t("medium", "ಮಧ್ಯಮ"),
      HIGH: t("high", "ಹೆಚ್ಚು"),
    })[s] || t("unrated", "ಲಭ್ಯವಿಲ್ಲ");
  switch (topic) {
    case "waiting": {
      const gap = r.benefit_of_waiting;
      if (gap == null) {
        if (
          r.best_future_option ||
          b.storage_days > 0 ||
          b.selling_date > r.reference_date
        )
          return (
            t(
              "Waiting might pay off, but I don’t have a reliable price for today to compare against.",
              "ಕಾಯುವ ನಿರ್ಧಾರಕ್ಕೂ ಮೊದಲು ಇಂದಿನ ದರ ಕೇಳಿ. ಇಂದು ಮಾರಾಟಕ್ಕೆ ಖಚಿತ ದರ ಸಿಗದ ಕಾರಣ ಕಾಯುವುದರಿಂದ ಹೆಚ್ಚು ಆದಾಯ ಸಿಗುತ್ತದೆಯೇ ಎಂದು ಹೇಳಲು ಸಾಧ್ಯವಿಲ್ಲ.",
            ) +
            "\n\n" +
            best +
            " " +
            t(
              "That’s a forecast. A quick call to the mandi for today’s rate could help you decide.",
              "ಇದು ಮುನ್ಸೂಚನೆ. ಇಂದಿನ ದರ ಸಿಕ್ಕರೆ ವೆಚ್ಚ ಕಳೆದ ಬಳಿಕ ಉಳಿಯುವ ಹಣವನ್ನು ಈ ಮೊತ್ತದೊಂದಿಗೆ ಹೋಲಿಸಿ.",
            )
          );
        return (
          t(
            "I couldn’t find a reliable later option to compare with today’s sale. There’s no clear reason here to wait.",
            "ಇಂದಿನ ಮಾರಾಟಕ್ಕೆ ಹೋಲಿಸಲು ವಿಶ್ವಾಸಾರ್ಹ ಮುಂದಿನ ಆಯ್ಕೆ ಸಿಗಲಿಲ್ಲ. ಕಾಯಲು ಸ್ಪಷ್ಟ ಕಾರಣವಿಲ್ಲ.",
          ) +
          "\n\n" +
          best
        );
      }
      const diff = money(Math.abs(gap));
      return (
        (gap > 0
          ? t(
              `Waiting could leave you with ${diff} more than selling today, after costs and spoilage.`,
              `ವೆಚ್ಚ ಮತ್ತು ನಷ್ಟ ಕಳೆದ ಬಳಿಕ ಕಾಯುವುದರಿಂದ ಇಂದಿಗಿಂತ ${diff} ಹೆಚ್ಚು ಸಿಗಬಹುದು.`,
            )
          : gap < 0
            ? t(
                `Selling today could leave you with ${diff} more than the best later sale.`,
                `ಮುಂದಿನ ಉತ್ತಮ ಆಯ್ಕೆಗಿಂತ ಇಂದು ಮಾರಿದರೆ ${diff} ಹೆಚ್ಚು ಸಿಗಬಹುದು.`,
              )
            : t(
                "Both dates give the same estimated return. Waiting offers no extra income here.",
                "ಎರಡೂ ದಿನಗಳ ಅಂದಾಜು ಆದಾಯ ಸಮಾನ. ಕಾಯುವುದರಿಂದ ಹೆಚ್ಚುವರಿ ಆದಾಯವಿಲ್ಲ.",
              )) +
        "\n\n" +
        best +
        " " +
        t(
          "Check the actual rate before you arrange transport.",
          "ವಾಹನ ಏರ್ಪಡಿಸುವ ಮೊದಲು ನಿಜವಾದ ದರ ಖಚಿತಪಡಿಸಿ.",
        )
      );
    }
    case "why":
    case "compare": {
      const alt = n === b.mandi_name ? rows.find((o) => o.mandi_name !== n) : x;
      if (!alt)
        return (
          best +
          " " +
          t(
            "No other mandi qualified for comparison.",
            "ಹೋಲಿಸಲು ಬೇರೆ ಅರ್ಹ ಮಾರುಕಟ್ಟೆ ಇಲ್ಲ.",
          )
        );
      const delta = money(b.net_profit - alt.net_profit);
      return (
        best +
        "\n\n" +
        (b.net_profit === alt.net_profit
          ? t(
              `${catalogLabel(t, alt.mandi_name)} has the same estimated return.`,
              `${catalogLabel(t, alt.mandi_name)} ನಲ್ಲೂ ಅಷ್ಟೇ ಆದಾಯದ ಅಂದಾಜಿದೆ.`,
            )
          : t(
              `That’s ${delta} more than you’d keep at ${catalogLabel(t, alt.mandi_name)} on ${day(alt)} (${money(alt.net_profit)}).`,
              `${day(alt)} ರಂದು ${catalogLabel(t, alt.mandi_name)} ನಲ್ಲಿ ಸಿಗುವ ${money(alt.net_profit)} ಕ್ಕಿಂತ ಇದು ${delta} ಹೆಚ್ಚು.`,
            ))
      );
    }
    case "expenses":
      return (
        t(
          `For ${catalogLabel(t, n)}, your estimated costs come to ${money(x.total_expenses)}.`,
          `${catalogLabel(t, n)} ಗೆ ನಿಮ್ಮ ಅಂದಾಜು ವೆಚ್ಚ ${money(x.total_expenses)}.`,
        ) +
        (p?.transport_cost != null
          ? t(
              ` Transport accounts for ${money(p.transport_cost)}.`,
              ` ಇದರಲ್ಲಿ ಸಾರಿಗೆ ವೆಚ್ಚ ${money(p.transport_cost)}.`,
            )
          : "") +
        (p?.storage_cost != null
          ? t(
              ` Storage adds ${money(p.storage_cost)}.`,
              ` ಸಂಗ್ರಹ ವೆಚ್ಚ ${money(p.storage_cost)}.`,
            )
          : "") +
        "\n\n" +
        t(
          `That leaves an estimated ${money(x.net_profit)}. If your driver charges ₹100 more, you’d keep ₹100 less, all else equal.`,
          `ಅಂದಾಜು ${money(x.net_profit)} ಉಳಿಯುತ್ತದೆ. ಬೇರೆ ವೆಚ್ಚಗಳು ಬದಲಾಗದಿದ್ದರೆ ವಾಹನ ಬಾಡಿಗೆ ₹100 ಹೆಚ್ಚಾದರೆ ಆದಾಯ ₹100 ಕಡಿಮೆಯಾಗುತ್ತದೆ.`,
        )
      );
    case "risk":
      return t(
        `I’d treat the estimate for ${catalogLabel(t, n)} with some caution. The overall risk is ${level(risk(x))}. Price volatility risk is ${level(x.risk_assessment?.price_risk)} and data risk is ${level(x.risk_assessment?.data_risk)}. Call the mandi to check the rate for your grade before booking a vehicle.`,
        `${catalogLabel(t, n)} ನಲ್ಲಿ ಒಟ್ಟು ಅಪಾಯ ${level(risk(x))}. ಬೆಲೆ ಏರಿಳಿತದ ಅಪಾಯ ${level(x.risk_assessment?.price_risk)}. ಮಾಹಿತಿಯ ಅಪಾಯ ${level(x.risk_assessment?.data_risk)}. ವಾಹನ ಬುಕ್ ಮಾಡುವ ಮೊದಲು ನಿಮ್ಮ ಬೆಳೆಯ ಗುಣಮಟ್ಟಕ್ಕೆ ಸಿಗುವ ದರ ಕೇಳಿ.`,
      );
    case "safest": {
      const k = ["LOW", "MEDIUM", "HIGH"].find((v) =>
        rows.some((o) => risk(o) === v),
      );
      const o = rows.find((v) => risk(v) === k);
      if (!k || !o)
        return t(
          "I don’t have risk ratings for these sales.",
          "ಈ ಮಾರಾಟಗಳ ಅಪಾಯದ ಮಾಹಿತಿ ಇಲ್ಲ.",
        );
      return t(
        `The lowest risk rating I found is ${level(k)}. Among sales with that rating, ${catalogLabel(t, o.mandi_name)} on ${day(o)} ranks first with an estimated ${money(o.net_profit)} after costs.`,
        `ಅತ್ಯಂತ ಕಡಿಮೆ ಅಪಾಯದ ವರ್ಗ “${level(k)}”. ಅದರಲ್ಲಿ ${day(o)} ರಂದು ${catalogLabel(t, o.mandi_name)} ಮೊದಲ ಸ್ಥಾನದಲ್ಲಿದೆ. ವೆಚ್ಚ ಕಳೆದ ಬಳಿಕ ಅಂದಾಜು ಆದಾಯ ${money(o.net_profit)}.`,
      );
    }
    case "price":
      return x.data_source === "FORECAST"
        ? t(
            `For ${day(x)}, the forecast at ${catalogLabel(t, n)} is ${money(x.selling_price_per_quintal)} per quintal. The auction price could change.`,
            `${day(x)} ರಂದು ${catalogLabel(t, n)} ನಲ್ಲಿ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ${money(x.selling_price_per_quintal)} ಮುನ್ಸೂಚನೆ ಇದೆ. ಹರಾಜಿನ ದರ ಬದಲಾಗಬಹುದು.`,
          )
        : t(
            `The analysis used ${money(x.selling_price_per_quintal)} per quintal for ${catalogLabel(t, n)} on ${day(x)}. Please confirm the current rate.`,
            `${day(x)} ರಂದು ${catalogLabel(t, n)} ಗೆ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ${money(x.selling_price_per_quintal)} ಬಳಸಲಾಗಿದೆ. ಈಗಿನ ದರ ಖಚಿತಪಡಿಸಿ.`,
          );
    case "contact": {
      const c = d.contacts?.[n];
      return c && d.summary.mode === "real"
        ? [
            catalogLabel(t, n),
            ...c.phones.map((v: Row) => v.label),
            c.email,
            localAddress(t, c.address),
            t(
              "Please verify these details before travelling.",
              "ಪ್ರಯಾಣಕ್ಕೂ ಮೊದಲು ವಿವರ ಪರಿಶೀಲಿಸಿ.",
            ),
          ].join("\n")
        : t(
            "I don’t have contact details for this market.",
            "ಈ ಮಾರುಕಟ್ಟೆಯ ಸಂಪರ್ಕ ವಿವರ ಇಲ್ಲ.",
          );
    }
    default:
      return t(
        "I can help with this harvest. Try asking “What would I keep after transport?” or “Which mandi has the lowest risk?”",
        "ಈ ಬೆಳೆಯ ಬಗ್ಗೆ ಕೇಳಿ. ಉದಾಹರಣೆಗೆ “ಸಾರಿಗೆ ವೆಚ್ಚ ಎಷ್ಟು?” ಅಥವಾ “ಅಪಾಯ ಕಡಿಮೆ ಇರುವ ಮಾರುಕಟ್ಟೆ ಯಾವುದು?”",
      );
  }
}
type Turn = { q: string; topic: string; market: string; ai: boolean };
export function Assistant({ data: d }: { data: Row }) {
  const t = useT(),
    b = d.analytical_result.best_selling_option;
  const rows: Row[] = d.analytical_result.ranked_selling_options;
  const choices = rows.filter(
    (o, i) => rows.findIndex((y) => y.mandi_name === o.mandi_name) === i,
  );
  const [market, setMarket] = useState(b?.mandi_name || ""),
    [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState(""),
    [busy, setBusy] = useState(""),
    [ai, setAi] = useState(false);
  const [open, setOpen] = useState(false);
  const launch = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const title = t("Ask MandiMind AI", "ಮಂಡಿಮೈಂಡ್ ಎಐಗೆ ಕೇಳಿ");
  const minimize = t("Close chat", "ಚಾಟ್ ಮುಚ್ಚಿ");
  useEffect(() => {
    if (!open) return;
    close.current?.focus({ preventScroll: true });
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !e.defaultPrevented) setOpen(false);
    };
    const viewport = window.visualViewport;
    function fit() {
      const el = panel.current;
      if (!el) return;
      el.style.setProperty(
        "--visible",
        (viewport?.height ?? window.innerHeight) + "px",
      );
      el.style.setProperty(
        "--inset",
        Math.max(
          0,
          window.innerHeight -
            (viewport?.height ?? window.innerHeight) -
            (viewport?.offsetTop ?? 0),
        ) + "px",
      );
    }
    fit();
    viewport?.addEventListener("resize", fit);
    viewport?.addEventListener("scroll", fit);
    window.addEventListener("keydown", escape);
    return () => {
      viewport?.removeEventListener("resize", fit);
      viewport?.removeEventListener("scroll", fit);
      window.removeEventListener("keydown", escape);
      launch.current?.focus({ preventScroll: true });
    };
  }, [open]);
  const log = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [turns, busy, open]);
  async function ask(q: string, preset?: string) {
    q = q.trim();
    if (!q || busy) return;
    const previous = turns.at(-1)?.topic || "unknown";
    const mentioned = choices.filter((o) =>
      q
        .toLowerCase()
        .includes(o.mandi_name.toLowerCase().replace(/ apmc$/, "")),
    );
    const target =
      mentioned.find((o) => o.mandi_name !== b?.mandi_name) || mentioned[0];
    const focus = target?.mandi_name || market;
    setMarket(focus);
    setBusy(q);
    setText("");
    let remote = "";
    if (ai && !preset) {
      try {
        remote = (await api("ask", { question: q, previous })).topic || "";
      } catch {
        /* use local rules */
      }
    }
    const topic = preset || remote || localTopic(q, previous);
    setTurns((old) => [
      ...old.slice(-9),
      { q, topic, market: focus, ai: !!remote },
    ]);
    setBusy("");
  }
  const prompts = b
    ? [
        ["waiting", t("Should I wait?", "ಕಾಯಬೇಕೇ?")],
        ["compare", t("Compare mandis", "ಮಾರುಕಟ್ಟೆ ಹೋಲಿಸಿ")],
        ["expenses", t("What will I spend?", "ವೆಚ್ಚ ಎಷ್ಟು?")],
        ["risk", t("How risky is it?", "ಅಪಾಯ ಎಷ್ಟು?")],
        ["safest", t("Lowest risk?", "ಕನಿಷ್ಠ ಅಪಾಯ?")],
      ]
    : [["why", t("Why no recommendation?", "ಶಿಫಾರಸು ಏಕೆ ಇಲ್ಲ?")]];
  const clear = t("Clear chat", "ಸಂಭಾಷಣೆ ಅಳಿಸಿ");
  const send = t("Send", "ಕಳುಹಿಸಿ");
  return createPortal(
    <>
      <button
        ref={launch}
        type="button"
        className="mm-launch"
        aria-expanded={open}
        aria-controls="mm-panel"
        aria-label={title}
        hidden={open}
        onClick={() => setOpen(true)}
      >
        <span>{t("Ask me", "ನನ್ನನ್ನು ಕೇಳಿ")}</span>
        <Farmer />
        <b>
          <MessageCircleMore size={18} />
        </b>
      </button>
      <section
        ref={panel}
        id="mm-panel"
        hidden={!open}
        role="dialog"
        className="harvest-chat"
        aria-label={t("Ask MandiMind AI", "ಮಂಡಿಮೈಂಡ್ ಎಐಗೆ ಕೇಳಿ")}
      >
        <header>
          <span className="leaf">
            <Farmer />
          </span>
          <div>
            <h2>{t("Ask MandiMind AI", "ಮಂಡಿಮೈಂಡ್ ಎಐಗೆ ಕೇಳಿ")}</h2>
            <small>
              {d.summary.mode === "real"
                ? t("Your harvest assistant", "ನಿಮ್ಮ ಬೆಳೆ ಸಹಾಯಕ")
                : t("sim")}
            </small>
          </div>
          <button
            type="button"
            disabled={!!busy}
            title={clear}
            aria-label={clear}
            onClick={() => {
              setTurns([]);
              setText("");
              setMarket(b?.mandi_name || "");
            }}
          >
            <RotateCcw size={18} />
          </button>
          <button
            type="button"
            title={minimize}
            aria-label={minimize}
            ref={close}
            onClick={() => setOpen(false)}
          >
            <X size={20} />
          </button>
        </header>
        {b && (
          <div className="focus-market">
            <MapPin size={16} />
            {choices.length > 1 ? (
              <label>
                <select
                  aria-label={t("Select mandi", "ಮಾರುಕಟ್ಟೆ ಆಯ್ಕೆ")}
                  disabled={!!busy}
                  value={market}
                  onChange={(e) => setMarket(e.target.value)}
                >
                  {choices.map((o) => (
                    <option key={o.mandi_name} value={o.mandi_name}>{catalogLabel(t, o.mandi_name)}</option>
                  ))}
                </select>
                <ChevronDown size={16} />
              </label>
            ) : (
              market
            )}
          </div>
        )}
        <div role="log" ref={log} aria-live="polite">
          <div className="bot">
            <span>
              <Sprout size={18} />
            </span>
            <div>
              {b
                ? t(
                    "Hi! I’ve looked at your harvest results. Want to see why this mandi came first, or what you’d keep after costs?",
                    "ನಮಸ್ಕಾರ! ನಿಮ್ಮ ಬೆಳೆಯ ವಿಶ್ಲೇಷಣೆ ನೋಡಿದ್ದೇನೆ. ಈ ಮಾರುಕಟ್ಟೆ ಮೊದಲ ಸ್ಥಾನ ಪಡೆದದ್ದು ಏಕೆ ಅಥವಾ ವೆಚ್ಚ ಕಳೆದ ಬಳಿಕ ಎಷ್ಟು ಉಳಿಯುತ್ತದೆ ಎಂದು ತಿಳಿಯೋಣವೇ?",
                  )
                : t(
                    "Hi! Let’s look at what kept these markets out of your results.",
                    "ನಮಸ್ಕಾರ! ಈ ಮಾರುಕಟ್ಟೆಗಳು ಏಕೆ ಆಯ್ಕೆಯಾಗಲಿಲ್ಲ ಎಂದು ನೋಡೋಣ.",
                  )}
            </div>
          </div>
          {turns.map((v, i) => (
            <div key={i}>
              <div className="mine">{v.q}</div>
              <div className="bot">
                <span>
                  <Sprout size={18} />
                </span>
                <div>
                  {answer(
                    d,
                    v.topic,
                    choices.find((o) => o.mandi_name === v.market) || b,
                    t,
                  )
                    .split(/(₹[\d,]+\.\d\d)/)
                    .map((a, j) => (j % 2 ? <strong key={j}>{a}</strong> : a))}
                  <small>
                    {v.ai
                      ? t(
                          "Question interpreted by Gemini",
                          "ಪ್ರಶ್ನೆ ಅರ್ಥೈಸಿದವರು ಜೆಮಿನಿ",
                        )
                      : t("From your analysis", "ನಿಮ್ಮ ವಿಶ್ಲೇಷಣೆಯಿಂದ")}
                  </small>
                </div>
              </div>
            </div>
          ))}
          {busy && (
            <>
              <div className="mine">{busy}</div>
              <div className="bot">
                <span>
                  <Sprout size={18} />
                </span>
                <div className="dots" aria-label={t("loading")}>
                  <i />
                  <i />
                  <i />
                </div>
              </div>
            </>
          )}
        </div>
        <footer>
          <div className="quick">
            {prompts
              .filter(([id]) => id !== turns.at(-1)?.topic)
              .map(([id, q]) => (
                <button
                  key={id}
                  type="button"
                  disabled={!!busy}
                  onClick={() => ask(q, id)}
                >
                  {q}
                </button>
              ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              ask(text);
            }}
          >
            <input
              aria-label={t("Question", "ಪ್ರಶ್ನೆ")}
              placeholder={t("Ask about your harvest…", "ನಿಮ್ಮ ಬೆಳೆ ಕುರಿತು ಕೇಳಿ…")}
              maxLength={300}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button
              aria-label={send}
              title={send}
              disabled={!!busy || !text.trim()}
            >
              <ArrowUp size={22} />
            </button>
          </form>
          <div className="consent">
            <button
              type="button"
              role="switch"
              aria-checked={ai}
              onClick={() => setAi(!ai)}
            >
              <i />
              <Sparkles size={15} />
              {t("Use Gemini", "ಜೆಮಿನಿ ಬಳಸಿ")}
            </button>
            <small>
              {t(
                "Shares typed questions and the previous topic. Avoid personal details.",
                "ಟೈಪ್ ಮಾಡಿದ ಪ್ರಶ್ನೆ ಮತ್ತು ಹಿಂದಿನ ವಿಷಯ ಹಂಚಲಾಗುತ್ತದೆ. ವೈಯಕ್ತಿಕ ವಿವರ ಬೇಡ.",
              )}
            </small>
          </div>
        </footer>
      </section>
    </>,
    document.body,
  );
}

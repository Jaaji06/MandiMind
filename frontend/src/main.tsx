import { catalogLabel } from "./catalogLabels";
import { useState, useEffect, useRef, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  Link,
  NavLink,
  useNavigate,
  useLocation,
} from "react-router-dom";
import {
  Sprout,
  ArrowRight,
  ChartSpline,
  Scale,
  ShieldCheck,
  Store,
  History,
  House,
  UserRound,
  Wheat,
  FlaskConical,
} from "lucide-react";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/noto-sans-kannada";
import "./style.css";
import { Language, useT, type Lang } from "./i18n";
import { api, sb, blank, type Profile, type Catalog } from "./services";
import { money } from "./shared";
import { Harvest, type HarvestDraft } from "./harvest";
import { Login, ProfileForm } from "./account";
import type { Session } from "@supabase/supabase-js";
const Dashboard = lazy(() => import("./results"));
const links = [
  ["/", "home", House],
  ["/analyse", "analyse", Wheat],
  ["/markets", "markets", Store],
  ["/history", "history", History],
  ["/farm", "farm", UserRound],
] as const;
function Home() {
  const t = useT();
  return (
    <>
      <div className="hero">
        <div>
          <b className="eyebrow">
            <Sprout />{" "}
            {t("Welcome · Karnataka markets", "ಸ್ವಾಗತ · ಕರ್ನಾಟಕದ ಮಾರುಕಟ್ಟೆಗಳು")}
          </b>
          <h1>
            {t(
              "Where should you sell your harvest?",
              "ನಿಮ್ಮ ಬೆಳೆಯನ್ನು ಎಲ್ಲಿ ಮಾರಬೇಕು?",
            )}
          </h1>
          <p>
            {t(
              "Compare what you could take home from nearby mandis after travel, storage and spoilage.",
              "ಪ್ರಯಾಣ, ಸಂಗ್ರಹಣೆ ಮತ್ತು ಹಾಳಾಗುವ ನಷ್ಟ ಕಳೆದ ನಂತರ ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳಲ್ಲಿ ಸಿಗಬಹುದಾದ ಆದಾಯ ಹೋಲಿಸಿ.",
            )}
          </p>
          <div className="row">
            <Link className="button" to="/analyse">
              {t("search")}
              <ArrowRight />
            </Link>
            <Link className="light" to="/markets">
              {t("markets")}
            </Link>
          </div>
          <Link to="/demo" className="demo">
            <FlaskConical />
            {t("demo")}
          </Link>
        </div>
      </div>
      <h2>{t("How we compare your options", "ಆಯ್ಕೆಗಳನ್ನು ಹೋಲಿಸುವ ವಿಧಾನ")}</h2>
      <div className="features">
        {(
          [
            [
              Store,
              t("Market prices", "ಮಾರುಕಟ್ಟೆ ದರ"),
              t(
                "Check the source and date of each price.",
                "ಪ್ರತಿ ಬೆಲೆಯ ಮೂಲ ಮತ್ತು ದಿನಾಂಕ ನೋಡಿ.",
              ),
            ],
            [
              ChartSpline,
              t("Selling dates", "ಮಾರಾಟದ ದಿನಗಳು"),
              t(
                "See how prices may change if you wait.",
                "ಕಾದರೆ ಬೆಲೆ ಹೇಗೆ ಬದಲಾಗಬಹುದು ನೋಡಿ.",
              ),
            ],
            [
              Scale,
              t("Net return", "ನಿವ್ವಳ ಆದಾಯ"),
              t(
                "Compare proceeds after costs and losses.",
                "ವೆಚ್ಚ ಮತ್ತು ನಷ್ಟ ಕಳೆದ ಆದಾಯ ಹೋಲಿಸಿ.",
              ),
            ],
            [
              ShieldCheck,
              t("Risk", "ಅಪಾಯ"),
              t(
                "Know when to double-check a price.",
                "ಯಾವಾಗ ದರ ಮರುಪರಿಶೀಲಿಸಬೇಕು ತಿಳಿಯಿರಿ.",
              ),
            ],
          ] as const
        ).map(([Icon, title, desc]) => (
          <div key={title}>
            <Icon />
            <h3>{title}</h3>
            {desc}
          </div>
        ))}
      </div>
    </>
  );
}
function Markets({ catalog }: { catalog: Catalog }) {
  const t = useT(),
    [crop, set] = useState(
      catalog.crops.includes("Tomato") ? "Tomato" : catalog.crops[0],
    ),
    [district, filter] = useState(""),
    [rows, list] = useState<any[]>(),
    [bad, error] = useState(false);
  useEffect(() => {
    let current = true;
    list(undefined);
    error(false);
    api("markets?crop=" + encodeURIComponent(crop))
      .then((x) => {
        if (current) list(x);
      })
      .catch(() => {
        if (current) error(true);
      });
    return () => {
      current = false;
    };
  }, [crop]);
  const shown = rows?.filter((m) => !district || m.district === district);
  return (
    <>
      <h1>{t("markets")}</h1>
      <p className="warn">{t("historical")}</p>
      <div className="grid">
        <label>
          {t("crop")}
          <select value={crop} onChange={(e) => set(e.target.value)}>
            {catalog.crops.map((x) => (
              <option key={x} value={x}>{catalogLabel(t, x)}</option>
            ))}
          </select>
        </label>
        <label>
          {t("district")}
          <select value={district} onChange={(e) => filter(e.target.value)}>
            <option value="">{t("All districts", "ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು")}</option>
            {catalog.districts.map((x) => (
              <option key={x} value={x}>{catalogLabel(t, x)}</option>
            ))}
          </select>
        </label>
      </div>
      <h2>
        {t("Last recorded modal price", "ಕೊನೆಯ ದಾಖಲಾದ ಪ್ರಚಲಿತ ದರ")} · {t("unit")}
      </h2>
      {bad
        ? t("dataset")
        : !shown
          ? t("loading")
          : !shown.length
            ? t("unavailable")
            : shown.map((m) => (
                <article className="split" key={m.district + m.mandi}>
                  <div>
                    <strong>{catalogLabel(t, m.mandi)}</strong>
                    <br />
                    {catalogLabel(t, m.district)} · {m.date} · {m.source === "DAILY_CSV"
                      ? t("Today's CSV", "ಇಂದಿನ CSV") : t("Historical CSV", "ಹಿಂದಿನ CSV")}
                  </div>
                  <b>{money(m.price)}</b>
                </article>
              ))}
    </>
  );
}
type Snapshot = { data: any; draft?: HarvestDraft };
const recent = new Map<string, Snapshot>();
const localKey = "mmGuestDetailsV1";
function guestDetails(): any[] {
  try {
    const rows = JSON.parse(sessionStorage.getItem(localKey) || "[]");
    return Array.isArray(rows) ? rows : [];
  } catch { return []; }
}
function rememberAnalysis(data: any, draft: HarvestDraft | undefined, account: boolean) {
  const id = data.summary.analysis_id;
  if (!id) return;
  recent.set(id, { data, draft: data.summary.mode === "real" ? draft : undefined });
  if (recent.size > 30) recent.delete(recent.keys().next().value!);
  if (account) return;
  // The exact farm pin and editable form stay in memory. Keep guest records tab-local.
  const rows = [data, ...guestDetails().filter(row => row?.summary?.analysis_id !== id)].slice(0,30);
  while (rows.length) {
    try {
      const json = JSON.stringify(rows, (key,value) =>
        ["farmer_coordinates","farmer_location","farmer_lat","farmer_lon","farmer_latitude","farmer_longitude"].includes(key) ? undefined : value);
      sessionStorage.setItem(localKey, json);
      break;
    } catch { rows.pop(); }
  }
}

function Saved({ token, edit, fresh }: { token?: string; edit: (draft: HarvestDraft) => void; fresh: () => void }) {
  const location = useLocation();
  const selected = new URLSearchParams(location.search).get("id");
  useEffect(() => { window.scrollTo(0,0); }, [selected]);
  const localDetails = token ? [] : guestDetails();
  const snapshots = new Map<string, Snapshot>();
  for (const data of localDetails) {
    if (data?.summary?.analysis_id && data.analytical_result)
      snapshots.set(data.summary.analysis_id, {data});
  }
  recent.forEach((v,k) => snapshots.set(k,v));
  const t = useT(),
    [items, list] = useState<any[]>(),
    [status, msg] = useState("");
  useEffect(() => {
    let current = true;
    let previous: any[] = [];
    try { previous = JSON.parse(sessionStorage.mmRows || "[]"); } catch {}
    const local = Array.from(new Map([
      ...Array.from(recent.values()).reverse().map(v => v.data.summary),
      ...(token || !Array.isArray(previous) ? [] : previous)
    ].map(row => [row.analysis_id, row])).values()).slice(0,30);
    api(token ? "account/history" : "history", undefined, token)
      .then((r) => {
        if (current) {
          msg(r.available ? "" : "local");
          list(
            Array.from(
              new Map(
                [...local, ...r.items].map((x) => [x.analysis_id, x]),
              ).values(),
            ),
          );
        }
      })
      .catch((e) => {
        if (current) {
          msg(token ? e : "local");
          list(local);
        }
      });
    return () => {
      current = false;
    };
  }, [token]);
  if (selected) {
    const snapshot = snapshots.get(selected);
    const summary = snapshot?.data.summary || items?.find(x => x.analysis_id === selected);
    const draft = snapshot?.draft;
    return <>
      <div style={{display:"flex", gap:16, alignItems:"center", flexWrap:"wrap"}}>
        <Link to="/history">{t("← Analysis history", "← ವಿಶ್ಲೇಷಣೆ ಇತಿಹಾಸ")}</Link>
        {draft && <button className="light" onClick={() => edit(draft)}>
          {t("Edit inputs", "ವಿವರಗಳನ್ನು ಬದಲಿಸಿ")}
        </button>}
      </div>
      {!summary ? <p>{items ? t("This record is unavailable.", "ಈ ದಾಖಲೆ ಲಭ್ಯವಿಲ್ಲ.") : t("loading")}</p> : <>
        <p className="warn">{t("Saved analysis", "ಉಳಿಸಿದ ವಿಶ್ಲೇಷಣೆ")} · {new Date(summary.created_at).toLocaleString(document.documentElement.lang === "kn" ? "kn-IN" : "en-IN")} · {t("Prices may have changed.", "ಬೆಲೆಗಳು ಬದಲಾಗಿರಬಹುದು.")}</p>
        {snapshot ? <Suspense fallback={t("loading")}>
          <Dashboard key={selected} data={snapshot.data} busy={false} retry={fresh} />
        </Suspense> : <article>
          <h2>{catalogLabel(t,summary.crop)} · {catalogLabel(t,summary.district)}</h2>
          <h3>{summary.mandi ? catalogLabel(t,summary.mandi) + " · " + money(summary.profit) : t(summary.status === "NO_PROFITABLE_SELLING_OPTIONS" ? "profitable" : "eligible")}</h3>
          {summary.mode !== "real" && <p>{t("sim")}</p>}
          {typeof summary.explanation === "string" && <p style={{whiteSpace:"pre-line"}}>{summary.explanation}</p>}
          <p>{t("Only the summary is available for this record. Run a new analysis for current details.", "ಈ ದಾಖಲೆಯ ಸಾರಾಂಶ ಮಾತ್ರ ಲಭ್ಯವಿದೆ. ಇಂದಿನ ವಿವರಗಳಿಗೆ ಹೊಸ ವಿಶ್ಲೇಷಣೆ ಮಾಡಿ.")}</p>
          <button onClick={fresh}>{t("New analysis","ಹೊಸ ವಿಶ್ಲೇಷಣೆ")}</button>
        </article>}
      </>}
    </>;
  }
  return (
    <>
      <h1>{t("Analysis history", "ವಿಶ್ಲೇಷಣೆ ಇತಿಹಾಸ")}</h1>
      <p>
        {token
          ? t(
              "Private account summaries. Past prices may be outdated.",
              "ಖಾಸಗಿ ಖಾತೆ ದಾಖಲೆಗಳು. ಹಿಂದಿನ ಬೆಲೆ ಬದಲಾಗಿರಬಹುದು.",
            )
          : t(
              "Only this guest session. Sign in to save future analyses across devices.",
              "ಈ ಅತಿಥಿ ಅವಧಿಗೆ ಮಾತ್ರ. ಮುಂದಿನ ವಿಶ್ಲೇಷಣೆಗಳನ್ನು ಇತರ ಸಾಧನಗಳಲ್ಲೂ ನೋಡಲು ಲಾಗಿನ್ ಮಾಡಿ.",
            )}
      </p>
      {!token && <Link to="/farm">{t("signin")} →</Link>}
      {status && (
        <p className="warn">
          {status === "local"
            ? t(
                "Database unavailable or disabled. Showing local summaries.",
                "ದತ್ತಸಂಚಯ ಲಭ್ಯವಿಲ್ಲ. ಸ್ಥಳೀಯ ವಿವರಗಳನ್ನು ತೋರಿಸಲಾಗಿದೆ.",
              )
            : t(status)}
        </p>
      )}
      {!items ? (
        t("loading")
      ) : !items.length && !status.startsWith("error") ? (
        <p>{t("empty")}</p>
      ) : (
        items.map((x) => (
          <article key={x.analysis_id} style={{position:"relative"}}>
            <Link to={"/history?id="+encodeURIComponent(x.analysis_id)}
              aria-label={catalogLabel(t,x.crop)+" · "+catalogLabel(t,x.district)+" · "+x.created_at}
              style={{position:"absolute", inset:0, borderRadius:"inherit"}} />
            <small>
              {new Date(x.created_at).toLocaleString(
                document.documentElement.lang === "kn" ? "kn-IN" : "en-IN",
              )}
              {x.mode !== "real" ? " · " + t("sim") : ""}
            </small>
            <h3>
              {catalogLabel(t, x.crop)} · {catalogLabel(t, x.district)}
            </h3>
            {x.mandi
              ? catalogLabel(t, x.mandi) + " · " + money(x.profit)
              : t(
                  x.status === "NO_PROFITABLE_SELLING_OPTIONS"
                    ? "profitable"
                    : "eligible",
                )}
            {!!x.reliability?.historical && (
              <p>{t("Includes historical prices", "ಹಿಂದಿನ ಬೆಲೆಗಳನ್ನು ಒಳಗೊಂಡಿದೆ")}</p>
            )}
            <strong style={{display:"block",color:"var(--deep)",marginTop:12}}>
              {snapshots.has(x.analysis_id) ? t("View full analysis →","ಪೂರ್ಣ ವಿಶ್ಲೇಷಣೆ ನೋಡಿ →") : t("View summary →","ಸಾರಾಂಶ ನೋಡಿ →")}
            </strong>
          </article>
        ))
      )}
    </>
  );
}
function App({ lang, language }: { lang: Lang; language: (l: Lang) => void }) {
  const t = useT(),
    path = useLocation().pathname,
    nav = useNavigate();
  const [catalog, choices] = useState<Catalog>(),
    [accountState, setAccountState] = useState("loading"),
    [session, login] = useState<Session | null>(null),
    [profile, setProfile] = useState<Profile>(),
    [ready, loaded] = useState(false),
    [data, result] = useState<any>(),
    [busy, wait] = useState(false),
    [error, msg] = useState(""),
    [attempt, retry] = useState(0);
  const accounts = accountState === "ready";
  const token = session?.access_token,
    owner = session?.user.id,
    epoch = useRef(0),
    running = useRef(false),
    active = useRef<string | undefined>(undefined),
    lastHarvest = useRef<HarvestDraft | undefined>(undefined),
    lastRequest = useRef<any>(null);
  useEffect(() => {
    window.scrollTo(0, 0);
    msg("");
    lastRequest.current = null;
  }, [path]);
  useEffect(() => {
    choices(undefined);
    api("catalog")
      .then(choices)
      .catch(() => choices({ crops: [], districts: [] }));
    let current = true;
    setAccountState("loading");
    api("config")
      .then((v) => {
        if (current) setAccountState(!v.accounts ? "backend" : !sb ? "frontend" : "ready");
      })
      .catch(() => { if (current) setAccountState("offline"); });
    return () => { current = false; };
  }, [attempt]);
  useEffect(() => {
    if (!accounts || !sb) return;
    const { data } = sb.auth.onAuthStateChange((event, s) => {
      if (active.current !== s?.user.id) {
        recent.clear();
        active.current = s?.user.id;
        epoch.current++;
        lastHarvest.current = undefined;
        result(undefined);
        lastRequest.current = null;
        setProfile(undefined);
        loaded(false);
        if (!s) language(localStorage.mmLang === "kn" ? "kn" : "en");
      }
      login(s);
    });
    return () => data.subscription.unsubscribe();
  }, [accounts]);
  useEffect(() => {
    if (!token) return;
    let current = true;
    api("profile", undefined, token)
      .then((p) => {
        if (current) {
          setProfile(p || undefined);
          loaded(true);
          if (p) language(p.preferred_language);
        }
      })
      .catch((e) => {
        if (current) msg(e);
      });
    return () => {
      current = false;
    };
  }, [token, attempt]);
  async function save(p: Profile) {
    const id = epoch.current;
    if (!token) throw "expired";
    const updated = await api("profile", p, token);
    if (id === epoch.current) setProfile(updated);
  }
  async function switchLang(l: Lang) {
    language(l);
    if (!token) localStorage.mmLang = l;
    else if (ready)
      try {
        await save({ ...(profile || blank), preferred_language: l });
      } catch (e) {
        msg(String(e));
      }
  }
  async function logout() {
    epoch.current++;
    recent.clear();
    login(null);
    lastHarvest.current = undefined;
    result(undefined);
    setProfile(undefined);
    loaded(false);
    language(localStorage.mmLang === "kn" ? "kn" : "en");
    nav("/");
    try {
      const r = await sb?.auth.signOut({ scope: "local" });
      if (r?.error) throw r.error;
    } catch {
      sessionStorage.removeItem("mmAccount");
      window.location.replace(window.location.pathname);
      window.location.reload();
    }
  }
  async function run(body: any) {
    if (running.current) return;
    lastRequest.current = body;
    running.current = true;
    wait(true);
    msg("");
    const id = epoch.current;
    try {
      const d = await api("recommendation", body, token);
      if (id !== epoch.current) return;
      if (!token)
        try {
          sessionStorage.mmRows = JSON.stringify(
            [d.summary, ...JSON.parse(sessionStorage.mmRows || "[]")].slice(
              0,
              30,
            ),
          );
        } catch {}
      rememberAnalysis(d, lastHarvest.current, !!token);
      result(d);
      nav("/result");
    } catch (e) {
      if (id === epoch.current) {
        msg(String(e));
        window.scrollTo(0, 0);
      }
    } finally {
      running.current = false;
      wait(false);
    }
  }
  const options = [
    ["now", t("Sell immediately", "ತಕ್ಷಣ ಮಾರಾಟ")],
    ["wait", t("Wait and sell", "ಕಾದು ಮಾರಾಟ")],
    ["risk", t("Lower-risk alternative", "ಕಡಿಮೆ ಅಪಾಯದ ಆಯ್ಕೆ")],
    ["empty", t("No eligible market", "ಅರ್ಹ ಮಾರುಕಟ್ಟೆ ಇಲ್ಲ")],
    ["expand", t("Wider search", "ಹೆಚ್ಚಿನ ಮಾರುಕಟ್ಟೆ ಹುಡುಕಾಟ")],
  ];
  const needs = ["/analyse", "/markets"].includes(path);
  return (
    <>
      <header>
        <div className="bar">
          <Link to="/" className="brand">
            <Sprout />
            MandiMind
          </Link>
          <nav>
            {links.map(([to, k, Icon]) => (
              <NavLink key={to} to={to}>
                <Icon />
                {t(k)}
              </NavLink>
            ))}
          </nav>
          <div className="tools">
            <select
              aria-label="English / ಕನ್ನಡ"
              value={lang}
              onChange={(e) => switchLang(e.target.value as Lang)}
            >
              <option value="en">English</option>
              <option value="kn">ಕನ್ನಡ</option>
            </select>
            <Link to="/farm">{token ? t("Account", "ಖಾತೆ") : t("guest")}</Link>
          </div>
        </div>
      </header>
      <main key={owner || "guest"}>
        {busy && (
          <div className="sticky" role="status">
            {t(
              "Checking prices, routes and selling dates…",
              "ಬೆಲೆ, ರಸ್ತೆ ಮತ್ತು ಮಾರಾಟ ದಿನ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…",
            )}
          </div>
        )}
        {error && (
          <div role="alert" className="sticky">
            {t(error)}{" "}
            <button
              onClick={() => {
                msg("");
                if (lastRequest.current) run(lastRequest.current);
                else retry(attempt + 1);
              }}
            >
              {t("retry")}
            </button>
            {token && <button onClick={logout}>{t("signout")}</button>}
          </div>
        )}
        {needs && !catalog ? (
          t("loading")
        ) : needs && !catalog?.crops.length ? (
          <section>
            {t("dataset")}{" "}
            <button onClick={() => retry(attempt + 1)}>{t("retry")}</button>
          </section>
        ) : path === "/analyse" ? (
          <Harvest
            draft={lastHarvest.current}
            save={draft => { lastHarvest.current = draft; }}
            key={String(ready)}
            catalog={catalog!}
            profile={profile}
            run={run}
            busy={busy}
          />
        ) : path === "/markets" ? (
          <Markets catalog={catalog!} />
        ) : path === "/history" ? (
          <Saved key={owner || "guest"} token={token}
            edit={draft => {lastHarvest.current = draft; nav("/analyse");}}
            fresh={() => {lastHarvest.current = undefined; nav("/analyse");}} />
        ) : path === "/farm" ? (
          <div className="sheet">
            <h1>{t("farm")}</h1>
            {!token ? (
              <>
                {accountState === "loading" ? <p>{t("loading")}</p> :
                  <Login enabled={accounts} issue={accountState} retry={() => retry(x => x + 1)} />}
                <Link to="/analyse">
                  {t("Continue as guest", "ಅತಿಥಿಯಾಗಿ ಮುಂದುವರಿಯಿರಿ")} →
                </Link>
              </>
            ) : (
              <>
                <button className="light" onClick={logout}>
                  {t("signout")}
                </button>
                {ready && catalog ? (
                  <ProfileForm
                    profile={profile}
                    lang={lang}
                    districts={catalog.districts}
                    save={save}
                  />
                ) : (
                  <button onClick={() => retry(attempt + 1)}>
                    {t("retry")}
                  </button>
                )}
              </>
            )}
          </div>
        ) : path === "/demo" ? (
          <div className="sheet">
            <h1>{t("demo")}</h1>
            <p>
              {t(
                "Fixed example · 100 quintals of Tomato on 14 December 2026. Do not use these figures to sell.",
                "ಮಾದರಿ · 14 ಡಿಸೆಂಬರ್ 2026 ರಂದು 100 ಕ್ವಿಂಟಾಲ್ Tomato. ಈ ಅಂಕಿ ಆಧರಿಸಿ ಮಾರಾಟ ಮಾಡಬೇಡಿ.",
              )}
            </p>
            {options.map(([mode, label], i) => (
              <button
                key={mode}
                className="suggest"
                disabled={busy}
                onClick={() => run({ mode })}
              >
                0{i + 1} · {label}
                <ArrowRight />
              </button>
            ))}
          </div>
        ) : path === "/result" && data ? (
          <Suspense fallback={t("loading")}>
            {data.summary.mode === "real" && lastHarvest.current && (
              <button type="button" className="light" onClick={() => nav("/analyse")}>
                {t("← Edit inputs", "← ವಿವರಗಳನ್ನು ಬದಲಿಸಿ")}
              </button>
            )}
            <Dashboard
              data={data}
              busy={busy}
              retry={() => {
                if (data.summary.mode === "real") lastHarvest.current = undefined;
                nav(data.summary.mode === "real" ? "/analyse" : "/demo");
              }}
            />
          </Suspense>
        ) : (
          <Home />
        )}
        <footer>
          <Link to="/demo">{t("demo")}</Link> ·{" "}
          {t(
            "Check local prices before travelling.",
            "ಹೊರಡುವ ಮುನ್ನ ಸ್ಥಳೀಯ ದರ ಪರಿಶೀಲಿಸಿ.",
          )}
        </footer>
      </main>
    </>
  );
}
function Root() {
  const [lang, language] = useState<Lang>(
    localStorage.mmLang === "kn" ? "kn" : "en",
  );
  useEffect(() => {
    document.documentElement.lang = lang;
    document.title =
      lang === "kn"
        ? "MandiMind · ಕರ್ನಾಟಕ ಮಾರುಕಟ್ಟೆಗಳು"
        : "MandiMind · Karnataka markets";
  }, [lang]);
  return (
    <Language.Provider value={lang}>
      <HashRouter>
        <App lang={lang} language={language} />
      </HashRouter>
    </Language.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<Root />);

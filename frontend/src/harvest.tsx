import { catalogLabel } from "./catalogLabels";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { initial, PlacePicker } from "./place";
import { useT } from "./i18n";
import type { Catalog, Profile } from "./services";
export type HarvestDraft = {
  fields: Record<string,string>;
  place: import("./place").Place;
  unit: string;
  expanded: boolean;
};

function advance(e: React.KeyboardEvent<HTMLFormElement>, hasPin: boolean) {
  if (e.key !== "Enter" || e.nativeEvent.isComposing || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  const current = e.target;
  if (!(current instanceof HTMLInputElement || current instanceof HTMLSelectElement)) return;
  e.preventDefault();
  if (e.repeat || !current.reportValidity()) return;
  const form = e.currentTarget;
  if (current instanceof HTMLInputElement && current.type === "text" && !hasPin) {
    // Let the user choose the right village. Never auto-select a geocoder match.
    const suggestion = form.querySelector<HTMLButtonElement>("button.suggest");
    if (suggestion) suggestion.focus();
    else if (form.querySelector("[data-map-fallback]")) form.querySelector<HTMLElement>(".leaflet-container")?.focus();
    return;
  }
  const controls = Array.from(form.querySelectorAll<HTMLElement>("input:enabled, select:enabled, button:not([type]):enabled, button[type=submit]:enabled"))
    .filter(x => !x.closest(".leaflet-container"));
  const i = controls.indexOf(current);
  const next = controls[i+1];
  if (i < 0 || !next) return;
  const details = next.closest("details");
  if (details) details.open = true;
  next.focus();
  if (next instanceof HTMLInputElement && next.type === "number") next.select();
}

export function Harvest({
  draft,
  save,
  catalog,
  profile,
  run,
  busy,
}: {
  draft?: HarvestDraft;
  save: (draft: HarvestDraft) => void;
  catalog: Catalog;
  profile?: Profile;
  run: (body: any) => void;
  busy: boolean;
}) {
  const t = useT(),
    [place, set] = useState(draft?.place ?? initial(profile)),
    [invalid, flag] = useState(false),
    [unit, change] = useState(draft?.unit ?? "kg");
  function num(
    name: string,
    label: string,
    value?: number,
    min = 0,
    max = 1e12,
    step = "any",
  ) {
    return (
      <label>
        {label}
        <input
          name={name}
          type="number"
          inputMode="decimal"
          required
          min={min}
          max={max}
          step={step}
          defaultValue={draft?.fields[name] ?? value}
        />
        <small className="validation">
          {t("Enter a valid number", "ಸರಿಯಾದ ಸಂಖ್ಯೆ ನಮೂದಿಸಿ")} ({min}{" "}
          {max < 1000 ? "– " + max : "+"})
        </small>
      </label>
    );
  }
  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    flag(true);
    if (!place.point || !place.village.trim()) {
      document
        .querySelector(".leaflet-container")
        ?.scrollIntoView({ block: "center" });
      return;
    }
    const fields = new FormData(e.currentTarget),
      body: any = {
        mode: "real",
        farmer_location: place.village.trim(),
        farmer_district: place.district,
        farmer_coordinates: place.point,
        forecast_steps: 7,
      };
    fields.forEach(
      (v, k) =>
        (body[k] =
          k === "crop" || k === "harvest_date" ? v || null : Number(v)),
    );
    body.quantity_quintals = body.quantity / (unit === "kg" ? 100 : 1);
    delete body.quantity;
    body.daily_spoilage_rate /= 100;
    body.existing_spoilage_rate /= 100;
    const values: Record<string,string> = {};
    fields.forEach((value, key) => { values[key] = String(value); });
    save({fields: values, place, unit, expanded: !!e.currentTarget.querySelector("details")?.open});
    run(body);
  }
  return (
    <form
      onKeyDown={e => advance(e, !!place.point)}
      onSubmit={submit}
      onInvalid={(e) => {
        e.preventDefault();
        flag(true);
        const d = (e.target as HTMLElement).closest("details");
        if (d) d.open = true;
        requestAnimationFrame(() =>
          document.querySelector<HTMLElement>("form :invalid")?.focus(),
        );
      }}
      className={"sheet " + (invalid ? "checked" : "")}
    >
      <h1>{t("analyse")}</h1>
      <section>
        <h2>01 · {t("Your harvest", "ನಿಮ್ಮ ಬೆಳೆ")}</h2>
        <label>
          {t("crop")}
          <select defaultValue={draft?.fields.crop} name="crop" required aria-label={t("crop")}>
            <option value="">{t("select")}</option>
            {catalog.crops.map((c) => (
              <option key={c} value={c}>{catalogLabel(t, c)}</option>
            ))}
          </select>
          <small className="validation">
            {t("Select a crop", "ಬೆಳೆ ಆಯ್ಕೆ ಮಾಡಿ")}
          </small>
        </label>
        <div className="grid">
          {num("quantity", t("Quantity", "ಪ್ರಮಾಣ"), undefined, 0.001)}
          <label>
            {t("Unit", "ಘಟಕ")}
            <select value={unit} onChange={(e) => change(e.target.value)}>
              <option value="kg">{t("Kilograms", "ಕಿಲೋಗ್ರಾಂ")}</option>
              <option value="q">{t("Quintals", "ಕ್ವಿಂಟಾಲ್")}</option>
            </select>
          </label>
        </div>
        <small>{t("1 quintal = 100 kg", "1 ಕ್ವಿಂಟಾಲ್ = 100 ಕೆಜಿ")}</small>
        <label>
          {t("Harvest date (optional)", "ಕೊಯ್ಲು ದಿನಾಂಕ (ಐಚ್ಛಿಕ)")}
          <input type="date" name="harvest_date" defaultValue={draft?.fields.harvest_date} />
        </label>
        <small>
          {t(
            "For this result only. The calculation starts today.",
            "ಈ ಫಲಿತಾಂಶದ ದಾಖಲೆಗೆ ಮಾತ್ರ. ಲೆಕ್ಕಾಚಾರ ಇಂದಿನಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ.",
          )}
        </small>
      </section>
      <section>
        <h2>02 · {t("farm")}</h2>
        <PlacePicker
          districts={catalog.districts}
          value={place}
          set={set}
          invalid={invalid}
        />
        <small>
          {t(
            "Analysis sends the selected point to the road routing service. Check the pin before submitting.",
            "ವಿಶ್ಲೇಷಣೆಗಾಗಿ ಆಯ್ಕೆ ಮಾಡಿದ ಸ್ಥಳವನ್ನು ರಸ್ತೆ ಮಾರ್ಗ ಸೇವೆಗೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ. ಮೊದಲು ಗುರುತು ಪರಿಶೀಲಿಸಿ.",
          )}
        </small>
      </section>
      <section>
        <h2>03 · {t("Storage & travel", "ಸಂಗ್ರಹಣೆ ಮತ್ತು ಪ್ರಯಾಣ")}</h2>
        {num(
          "max_storage_days",
          t(
            "Days you can safely store the crop",
            "ಬೆಳೆ ಸುರಕ್ಷಿತವಾಗಿ ಇಡಬಹುದಾದ ದಿನಗಳು",
          ),
          7,
          0,
          7,
          "1",
        )}
        <small>
          {t(
            "0 means sell today only. The search covers up to 7 calendar days.",
            "0 ಎಂದರೆ ಇಂದಿನ ಮಾರಾಟ ಮಾತ್ರ. ಗರಿಷ್ಠ 7 ದಿನಗಳ ಆಯ್ಕೆ ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ.",
          )}
        </small>
        <div className="grid">
          {num(
            "existing_spoilage_rate",
            t("Already spoiled (%)", "ಈಗಾಗಲೇ ಹಾಳಾದ ಭಾಗ (%)"),
            2,
            0,
            100,
          )}
          {num(
            "daily_spoilage_rate",
            t("Loss per day (%)", "ದಿನದ ನಷ್ಟ (%)"),
            2,
            0,
            100,
          )}
        </div>
        <small>
          {t(
            "2% means 2 kg out of 100 kg. Enter what is already unsellable and the share you expect to lose each day.",
            "2% ಎಂದರೆ 100 ಕೆಜಿಯಲ್ಲಿ 2 ಕೆಜಿ. ಈಗ ಮಾರಲಾಗದ ಭಾಗ ಮತ್ತು ದಿನವೂ ಹಾಳಾಗುವ ಅಂದಾಜು ಭಾಗ ನಮೂದಿಸಿ.",
          )}
        </small>
        <details open={draft?.expanded}>
          <summary>
            {t("Travel limit & estimated expenses", "ಪ್ರಯಾಣ ಮಿತಿ ಮತ್ತು ಅಂದಾಜು ವೆಚ್ಚ")}
          </summary>
          <p>
            {t(
              "Check these estimates with your transporter and mandi.",
              "ಈ ಅಂದಾಜುಗಳನ್ನು ವಾಹನದವರು ಮತ್ತು ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
            )}
          </p>
          <div className="grid">
            {num(
              "max_distance_km",
              t("Maximum road distance (km)", "ಗರಿಷ್ಠ ರಸ್ತೆ ದೂರ (ಕಿ.ಮೀ.)"),
              50,
              0.001,
            )}
            {num(
              "fixed_transport_charge",
              t("Vehicle booking (₹)", "ವಾಹನ ಬಾಡಿಗೆ (₹)"),
              500,
            )}
            {num(
              "transport_cost_per_km",
              t("Travel per km (₹)", "ಪ್ರತಿ ಕಿ.ಮೀ. ವೆಚ್ಚ (₹)"),
              15,
            )}
            {num(
              "storage_cost_per_quintal_per_day",
              t(
                "Storage per quintal each day (₹)",
                "ದಿನಕ್ಕೆ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್ ಸಂಗ್ರಹ ವೆಚ್ಚ (₹)",
              ),
              3,
            )}
            {num(
              "handling_cost_per_quintal",
              t("Loading per quintal (₹)", "ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್ ಹೇರಿಕೆ ವೆಚ್ಚ (₹)"),
              5,
            )}
            {num(
              "other_costs",
              t(
                "Other charges for the whole load (₹)",
                "ಒಟ್ಟು ಸರಕಿಗೆ ಇತರ ವೆಚ್ಚ (₹)",
              ),
              100,
            )}
          </div>
        </details>
      </section>
      <button type="submit" disabled={busy}>
        {busy ? t("loading") : t("search")}
        <ArrowRight />
      </button>
    </form>
  );
}

import { catalogLabel } from "./catalogLabels";
import { useEffect, useRef, useState } from "react";
import { LocateFixed, MapPin } from "lucide-react";
import { FarmMap, type Point } from "./map";
import { api, type Profile } from "./services";
import { useT } from "./i18n";
export type Place = {
  district: string;
  village: string;
  point?: Point;
  source?: "pin" | "village" | "gps" | "saved";
};
export function initial(p?: Profile): Place {
  return {
    district: p?.district || "",
    village: p?.village || "",
    point: p?.location_consent ? [p.latitude!, p.longitude!] : undefined,
    source: p?.location_consent ? "saved" : undefined,
  };
}
export function PlacePicker({
  districts,
  value: v,
  set,
  required = true,
  invalid = false,
}: {
  districts: string[];
  value: Place;
  set: (v: Place) => void;
  required?: boolean;
  invalid?: boolean;
}) {
  const t = useT(),
    [rows, list] = useState<any[]>([]),
    [status, msg] = useState(""),
    gen = useRef(0);
  const { district, village, point } = v;
  useEffect(() => {
    const id = ++gen.current;
    list([]);
    msg("");
    if (!district || village.trim().length < 3 || point) return;
    const lookup = async (retry: boolean) => {
      msg("loading");
      try {
        const items = await api(
          "locations/search?" + new URLSearchParams({ district, q: village }),
        );
        if (gen.current === id) {
          list(items);
          msg(items.length ? "pick" : "none");
        }
      } catch (e) {
        if (gen.current !== id) return;
        if (e === "throttle" && retry)
          timer = setTimeout(() => lookup(false), 1100);
        else msg("failed");
      }
    };
    let timer = setTimeout(() => lookup(true), 450);
    return () => {
      clearTimeout(timer);
      gen.current++;
    };
  }, [district, village, point]);
  function pin(p: Point, source: Place["source"], name = village) {
    gen.current++;
    list([]);
    if (!(p[0] >= 11.4 && p[0] <= 18.6 && p[1] >= 74 && p[1] <= 78.7)) {
      msg("outside");
      return;
    }
    set({ ...v, point: p, source, village: name });
    msg("");
    return true;
  }
  async function choose(id: string) {
    const current = ++gen.current;
    msg("loading");
    try {
      const x = await api(
        "locations/resolve?" + new URLSearchParams({ district, id }),
      );
      if (current === gen.current) {
        return pin([x.latitude, x.longitude], "village", x.name);
      }
    } catch {
      if (current === gen.current) msg("failed");
    }
  }
  function gps() {
    const current = ++gen.current;
    msg("loading");
    if (!navigator.geolocation) return msg("gps");
    navigator.geolocation.getCurrentPosition(
      ({ coords: c }) => {
        if (current === gen.current) pin([c.latitude, c.longitude], "gps");
      },
      () => {
        if (current === gen.current) msg("gps");
      },
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }
  const notes: Record<string, string> = {
    loading: t("loading"),
    outside: t(
      "Choose a location within Karnataka.",
      "ಕರ್ನಾಟಕದೊಳಗಿನ ಸ್ಥಳ ಆಯ್ಕೆ ಮಾಡಿ.",
    ),
    pick: t(
      "Select the correct place. Check the district and pin.",
      "ಸರಿಯಾದ ಸ್ಥಳ ಆಯ್ಕೆ ಮಾಡಿ. ಜಿಲ್ಲೆ ಮತ್ತು ಗುರುತು ಪರಿಶೀಲಿಸಿ.",
    ),
    none: t(
      "No match. Check spelling or select on the map.",
      "ಸ್ಥಳ ಸಿಗಲಿಲ್ಲ. ಹೆಸರು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ನಕ್ಷೆಯಲ್ಲಿ ಆರಿಸಿ.",
    ),
    failed: t(
      "Search unavailable. Try again, select on the map or use GPS.",
      "ಹುಡುಕಾಟ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ, ನಕ್ಷೆ ಅಥವಾ GPS ಬಳಸಿ.",
    ),
    gps: t(
      "GPS denied or unavailable. Use village search or the map.",
      "GPS ಅನುಮತಿ ಇಲ್ಲ ಅಥವಾ ಲಭ್ಯವಿಲ್ಲ. ಗ್ರಾಮ ಹುಡುಕಿ ಅಥವಾ ನಕ್ಷೆ ಬಳಸಿ.",
    ),
  };
  return (
    <>
      <div className="grid">
        <label>
          {t("district")}
          <select
            aria-label={t("district")}
            required={required}
            value={district}
            onChange={(e) => set({ district: e.target.value, village: "" })}
          >
            <option value="">{t("select")}</option>
            {districts.map((x) => (
              <option key={x} value={x}>{catalogLabel(t, x)}</option>
            ))}
          </select>
          <small className="validation">
            {t("Select your district", "ಜಿಲ್ಲೆ ಆಯ್ಕೆ ಮಾಡಿ")}
          </small>
        </label>
        <label>
          {t("village")}
          <input
            required={required}
            disabled={!district}
            maxLength={120}
            autoComplete="off"
            value={village}
            onChange={(e) => set({ district, village: e.target.value })}
          />
          <small className="validation">
            {t("Enter a place name", "ಸ್ಥಳದ ಹೆಸರು ನಮೂದಿಸಿ")}
          </small>
        </label>
      </div>
      <small>
        {t(
          "Enter at least 3 characters. Place names go to the search provider. A village centre is approximate.",
          "ಕನಿಷ್ಠ 3 ಅಕ್ಷರ ನಮೂದಿಸಿ. ಸ್ಥಳದ ಹೆಸರು ಹುಡುಕಾಟ ಸೇವೆಗೆ ಹೋಗುತ್ತದೆ. ಗ್ರಾಮದ ಕೇಂದ್ರ ಅಂದಾಜು ಸ್ಥಳ ಮಾತ್ರ.",
        )}
      </small>
      {status && <p role="status" data-map-fallback={status === "none" || status === "failed" ? "yes" : undefined}>{notes[status]}</p>}
      {rows.map((x) => (
        <button
          className="suggest"
          type="button"
          key={x.id}
          onClick={async e => {
            const form = e.currentTarget.form;
            const keyboard = e.detail === 0;
            const selected = await choose(x.id);
            if (keyboard && selected) form?.querySelector<HTMLInputElement>('[name="max_storage_days"]')?.focus();
          }}
        >
          <MapPin />
          {x.display_name}
          {!x.district && t(" · Verify district", " · ಜಿಲ್ಲೆ ಪರಿಶೀಲಿಸಿ")}
        </button>
      ))}
      <div className="row">
        <button
          className="light"
          type="button"
          disabled={!district || !village.trim()}
          onClick={gps}
        >
          <LocateFixed />
          {t("Use GPS", "GPS ಬಳಸಿ")}
        </button>
        {point && (
          <strong>
            {v.source === "village"
              ? t("Approximate village centre", "ಅಂದಾಜು ಗ್ರಾಮ ಕೇಂದ್ರ")
              : t("Location selected", "ಸ್ಥಳ ಆಯ್ಕೆಯಾಗಿದೆ")}
          </strong>
        )}
      </div>
      {invalid && !point && (
        <p role="alert">
          {t(
            "Select a place, tap the map or use GPS.",
            "ಸ್ಥಳ ಆಯ್ಕೆ ಮಾಡಿ, ನಕ್ಷೆಯಲ್ಲಿ ಗುರುತಿಸಿ ಅಥವಾ GPS ಬಳಸಿ.",
          )}
        </p>
      )}
      <p>
        {t(
          "Enter your district and village, then tap the map or drag the blue pin to your farm. With a keyboard, pan with arrows and press Enter at the centre.",
          "ಜಿಲ್ಲೆ ಮತ್ತು ಗ್ರಾಮ ನಮೂದಿಸಿ. ನಕ್ಷೆಯಲ್ಲಿ ನಿಮ್ಮ ಹೊಲದ ಸ್ಥಳವನ್ನು ಸ್ಪರ್ಶಿಸಿ ಅಥವಾ ನೀಲಿ ಗುರುತನ್ನು ಅಲ್ಲಿಗೆ ಎಳೆಯಿರಿ. ಕೀಬೋರ್ಡ್‌ನಲ್ಲಿ ಬಾಣಗಳಿಂದ ಸರಿಸಿ, ಮಧ್ಯದಲ್ಲಿ Enter ಒತ್ತಿ.",
        )}
      </p>
      {point && <output style={{display:"block"}}>{t("Selected coordinates", "ಆಯ್ದ ಸ್ಥಳದ ಅಕ್ಷಾಂಶ ಮತ್ತು ರೇಖಾಂಶ")} · {point[0].toFixed(6)}, {point[1].toFixed(6)}</output>}
      <FarmMap
        point={point}
        select={district && village.trim() ? (p) => pin(p, "pin") : undefined}
      />
    </>
  );
}

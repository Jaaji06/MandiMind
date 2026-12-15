import { useState } from "react";
import { useT, type Lang } from "./i18n";
import { blank, sb, type Profile } from "./services";
import { initial, PlacePicker } from "./place";
export function Login({ enabled, issue, retry }: { enabled: boolean; issue: string; retry: () => void }) {
  const t = useT(),
    [number, phone] = useState(""),
    [code, otp] = useState(""),
    [sent, send] = useState(false),
    [busy, wait] = useState(false),
    [bad, error] = useState(false);
  return (
    <section>
      <h2>{t("signin")}</h2>
      <p>
        {t(
          "Optional · keep your history across devices. Guest activity stays separate.",
          "ಐಚ್ಛಿಕ · ಬೇರೆ ಸಾಧನಗಳಲ್ಲಿಯೂ ಇತಿಹಾಸ ನೋಡಿ. ಅತಿಥಿಯ ದಾಖಲೆ ಪ್ರತ್ಯೇಕವಾಗಿರುತ್ತದೆ.",
        )}
      </p>
      {!enabled ? (
        <>
          <p role="status">{issue === "offline" ? t("The account service is unreachable. You can continue as a guest.", "ಖಾತೆ ಸೇವೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಿಲ್ಲ. ಅತಿಥಿಯಾಗಿ ಮುಂದುವರಿಯಬಹುದು.") : t("noauth")}</p>
          <details>
            <summary>{t("Sign-in status", "ಲಾಗಿನ್ ಸ್ಥಿತಿ")}</summary>
            <p>{issue === "frontend" ? t("Missing or invalid web app settings. Check frontend/.env and restart Vite.", "ವೆಬ್ ಅಪ್ಲಿಕೇಶನ್ ಸೆಟ್ಟಿಂಗ್ ಪರಿಶೀಲಿಸಿ. frontend/.env ಸರಿಪಡಿಸಿ Vite ಮರುಪ್ರಾರಂಭಿಸಿ.")
              : issue === "backend" ? t("Server accounts are disabled or incomplete. Run setup_farm.py and restart both servers.", "ಸರ್ವರ್ ಖಾತೆ ಸೆಟ್ಟಿಂಗ್ ಅಪೂರ್ಣವಾಗಿದೆ. setup_farm.py ಚಲಾಯಿಸಿ ಎರಡೂ ಸರ್ವರ್ ಮರುಪ್ರಾರಂಭಿಸಿ.")
              : t("Check the backend connection.", "ಸರ್ವರ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ.")}</p>
          </details>
          <button type="button" className="light" onClick={retry}>{t("retry")}</button>
        </>
      ) : (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!sb || busy) return;
            wait(true);
            error(false);
            try {
              const result = sent
                ? await sb.auth.verifyOtp({
                    phone: "+91" + number,
                    token: code,
                    type: "sms",
                  })
                : await sb.auth.signInWithOtp({ phone: "+91" + number });
              if (result.error) throw result.error;
              send(true);
            } catch {
              error(true);
            } finally {
              wait(false);
            }
          }}
        >
          <label>
            {t("Mobile number (+91)", "ಮೊಬೈಲ್ ಸಂಖ್ಯೆ (+91)")}
            <input
              type="tel"
              autoComplete="tel-national"
              required
              pattern="[6-9][0-9]{9}"
              maxLength={10}
              disabled={sent}
              value={number}
              onChange={(e) => phone(e.target.value)}
            />
          </label>
          {sent && (
            <label>
              {t("Code sent by SMS", "SMS ಮೂಲಕ ಬಂದ ಕೋಡ್")}
              <input
                required
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9]{6,10}"
                value={code}
                onChange={(e) => otp(e.target.value)}
              />
            </label>
          )}
          {bad && (
            <p role="alert">
              {t(
                "Could not sign in. Check your number or code and retry later.",
                "ಲಾಗಿನ್ ವಿಫಲವಾಗಿದೆ. ಸಂಖ್ಯೆ ಅಥವಾ ಕೋಡ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
              )}
            </p>
          )}
          <button disabled={busy}>
            {busy
              ? t("loading")
              : sent
                ? t("signin")
                : t("Send OTP", "OTP ಕಳುಹಿಸಿ")}
          </button>
          {sent && (
            <button
              className="light"
              type="button"
              disabled={busy}
              onClick={() => {
                send(false);
                otp("");
                error(false);
              }}
            >
              {t("Change number or resend", "ಸಂಖ್ಯೆ ಬದಲಿಸಿ ಅಥವಾ ಮತ್ತೆ ಕಳುಹಿಸಿ")}
            </button>
          )}
        </form>
      )}
    </section>
  );
}
export function ProfileForm({
  profile,
  districts,
  save,
  lang,
}: {
  profile?: Profile;
  districts: string[];
  save: (p: Profile) => Promise<void>;
  lang: Lang;
}) {
  const t = useT(),
    [place, set] = useState(initial(profile)),
    [name, edit] = useState(profile?.farmer_name || ""),
    [consent, agree] = useState(!!profile?.location_consent),
    [busy, wait] = useState(false),
    [status, msg] = useState("");
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (consent && !place.point) return msg("invalid");
        wait(true);
        try {
          await save({
            ...blank,
            farmer_name: name,
            preferred_language: lang,
            district: place.district,
            village: place.village.trim(),
            location_consent: consent,
            latitude: consent ? place.point![0] : null,
            longitude: consent ? place.point![1] : null,
          });
          msg("ok");
        } catch {
          msg("error");
        } finally {
          wait(false);
        }
      }}
    >
      <section>
        <label>
          {t("Farmer name", "ರೈತರ ಹೆಸರು")}
          <input
            maxLength={80}
            value={name}
            onChange={(e) => edit(e.target.value)}
          />
        </label>
        <PlacePicker
          districts={districts}
          value={place}
          set={set}
          required={false}
          invalid={status === "invalid"}
        />
        <label className="row">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => agree(e.target.checked)}
          />
          {t(
            "Save this farm pin privately. Uncheck and save to remove it.",
            "ನನ್ನ ಹೊಲದ ಗುರುತನ್ನು ಖಾಸಗಿಯಾಗಿ ಉಳಿಸಿ. ತೆಗೆದುಹಾಕಲು ಆಯ್ಕೆ ರದ್ದುಮಾಡಿ ಉಳಿಸಿ.",
          )}
        </label>
        <button disabled={busy}>{t("save")}</button>
        {status && (
          <p role="status">
            {status === "ok" ? t("Saved", "ಉಳಿಸಲಾಗಿದೆ") : t(status)}
          </p>
        )}
      </section>
      <details>
        <summary>{t("Delete account", "ಖಾತೆ ಅಳಿಸಿ")}</summary>
        {t(
          "Ask the MandiMind project administrator to verify your registered number and delete your account, profile and account history. Never share your OTP.",
          "ನೋಂದಾಯಿತ ಸಂಖ್ಯೆ ಪರಿಶೀಲಿಸಿ ಖಾತೆ, ವಿವರ ಮತ್ತು ಇತಿಹಾಸ ಅಳಿಸಲು MandiMind ನಿರ್ವಾಹಕರನ್ನು ಸಂಪರ್ಕಿಸಿ. OTP ಯಾರಿಗೂ ನೀಡಬೇಡಿ.",
        )}
      </details>
    </form>
  );
}

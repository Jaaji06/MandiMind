import { createContext, useContext } from "react";
export type Lang = "en" | "kn";
export const Language = createContext<Lang>("en");
export const copy = {
  home: ["Home", "ಮುಖಪುಟ"],
  farm: ["My farm", "ನನ್ನ ಹೊಲ"],
  analyse: ["Analyse harvest", "ಬೆಳೆ ವಿಶ್ಲೇಷಣೆ"],
  markets: ["Market insights", "ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ"],
  history: ["History", "ಇತಿಹಾಸ"],
  demo: ["Simulated demo", "ಪ್ರಾತ್ಯಕ್ಷಿಕೆ · ಮಾದರಿ ದತ್ತಾಂಶ"],
  crop: ["Crop", "ಬೆಳೆ"],
  district: ["District", "ಜಿಲ್ಲೆ"],
  village: ["Village, town or city", "ಗ್ರಾಮ, ಪಟ್ಟಣ ಅಥವಾ ನಗರ"],
  loading: ["Please wait…", "ದಯವಿಟ್ಟು ಕಾಯಿರಿ…"],
  retry: ["Try again", "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ"],
  guest: ["Guest", "ಅತಿಥಿ"],
  save: ["Save profile", "ವಿವರ ಉಳಿಸಿ"],
  signin: ["Sign in", "ಲಾಗಿನ್ ಮಾಡಿ"],
  signout: ["Sign out", "ಲಾಗ್ ಔಟ್"],
  search: ["Find the best mandi", "ಉತ್ತಮ ಮಾರುಕಟ್ಟೆ ಹುಡುಕಿ"],
  historical: [
    "Daily CSV prices. Check each observation date. Confirm today’s rate before travelling.",
    "ದೈನಂದಿನ CSV ದರಗಳು. ದಾಖಲೆಯ ದಿನಾಂಕ ಪರಿಶೀಲಿಸಿ. ಹೊರಡುವ ಮುನ್ನ ಇಂದಿನ ದರ ಖಚಿತಪಡಿಸಿ.",
  ],
  unavailable: ["Unavailable", "ಲಭ್ಯವಿಲ್ಲ"],
  offline: [
    "Connection failed. Check your network and retry.",
    "ಸಂಪರ್ಕ ವಿಫಲವಾಗಿದೆ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
  ],
  expired: [
    "Session expired. Sign in again or continue as a guest.",
    "ಅವಧಿ ಮುಗಿದಿದೆ. ಮತ್ತೆ ಲಾಗಿನ್ ಮಾಡಿ ಅಥವಾ ಅತಿಥಿಯಾಗಿ ಮುಂದುವರಿಯಿರಿ.",
  ],
  noauth: [
    "Phone accounts are not configured. You can still use all analysis tools as a guest.",
    "ಫೋನ್ ಖಾತೆ ಸೌಲಭ್ಯ ಸಿದ್ಧವಾಗಿಲ್ಲ. ಅತಿಥಿಯಾಗಿ ಎಲ್ಲಾ ವಿಶ್ಲೇಷಣೆಗಳನ್ನು ಬಳಸಬಹುದು.",
  ],
  error: ["Service unavailable. Please try again.", "ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."],
  invalid: ["Check the highlighted fields.", "ಗುರುತಿಸಿದ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."],
  route: [
    "Routing unavailable or analysis timed out. Check the location and retry.",
    "ರಸ್ತೆ ಮಾರ್ಗ ಲಭ್ಯವಿಲ್ಲ ಅಥವಾ ಸಮಯ ಮೀರಿದೆ. ಸ್ಥಳ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
  ],
  busy: [
    "Another analysis is running. Please retry shortly.",
    "ಮತ್ತೊಂದು ವಿಶ್ಲೇಷಣೆ ನಡೆಯುತ್ತಿದೆ. ಸ್ವಲ್ಪ ಸಮಯದ ನಂತರ ಪ್ರಯತ್ನಿಸಿ.",
  ],
  dataset: [
    "Market dataset unavailable. Retry or open a demo.",
    "ಮಾರುಕಟ್ಟೆ ದತ್ತಾಂಶ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಮಾದರಿ ನೋಡಿ.",
  ],
  select: ["Select", "ಆಯ್ಕೆ ಮಾಡಿ"],
  empty: ["No analyses yet.", "ಇನ್ನೂ ವಿಶ್ಲೇಷಣೆಗಳಿಲ್ಲ."],
  unit: ["₹ per quintal", "₹ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್"],
  net: ["Estimated net return", "ಅಂದಾಜು ನಿವ್ವಳ ಆದಾಯ"],
  eligible: ["No eligible selling options", "ಮಾರಾಟಕ್ಕೆ ಅರ್ಹ ಆಯ್ಕೆಗಳಿಲ್ಲ"],
  profitable: ["No profitable selling options", "ಲಾಭದಾಯಕ ಆಯ್ಕೆಗಳಿಲ್ಲ"],
  risk: ["Overall risk", "ಒಟ್ಟು ಅಪಾಯ"],
  distance: ["Road distance", "ರಸ್ತೆ ದೂರ"],
  km: ["km", "ಕಿ.ಮೀ."],
  forecast: ["Price forecast", "ಬೆಲೆ ಮುನ್ಸೂಚನೆ"],
  expenses: ["Expenses", "ವೆಚ್ಚಗಳು"],
  sim: ["Simulated data · for practice only", "ಮಾದರಿ ದತ್ತಾಂಶ · ಅಭ್ಯಾಸಕ್ಕಾಗಿ ಮಾತ್ರ"],
} as const;
export type Key = keyof typeof copy;
export function useT() {
  const k = useContext(Language) === "kn";
  return (key: Key | string, kn?: string) =>
    kn !== undefined ? (k ? kn : key) : (copy[key as Key] || copy.error)[+k];
}

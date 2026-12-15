import { createClient } from "@supabase/supabase-js";
import type { Key } from "./i18n";
const session = (sessionStorage.mmKey ||= Array.from(
  crypto.getRandomValues(new Uint8Array(32)),
  (x) => x.toString(16).padStart(2, "0"),
).join(""));
const {
  VITE_SUPABASE_URL: url,
  VITE_SUPABASE_PUBLISHABLE_KEY: key,
  VITE_API_BASE_URL: base,
} = import.meta.env;
function init() {
  try {
    if (key?.startsWith("sb_secret_")) return null;
    if (key?.startsWith("eyJ")) {
      const payload = key.split(".")[1].replaceAll("-", "+").replaceAll("_", "/");
      if (JSON.parse(atob(payload)).role !== "anon") return null;
    }
    return url?.startsWith("https://") && key
      ? createClient(url, key, {
          auth: {
            detectSessionInUrl: false,
            storage: sessionStorage,
            storageKey: "mmAccount",
          },
        })
      : null;
  } catch {
    return null;
  }
}
export const sb = init();
export type Profile = {
  farmer_name: string;
  preferred_language: "kn" | "en";
  district: string;
  village: string;
  latitude: number | null;
  longitude: number | null;
  location_consent: boolean;
};
export const blank: Profile = {
  farmer_name: "",
  preferred_language: "en",
  district: "",
  village: "",
  latitude: null,
  longitude: null,
  location_consent: false,
};
export type Catalog = { crops: string[]; districts: string[] };
export async function api(path: string, body?: unknown, token?: string) {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-Session": session,
  };
  if (token) headers.Authorization = "Bearer " + token;
  let res: Response;
  try {
    res = await fetch((base || "") + "/api/" + path, {
      headers,
      method: body ? (path === "profile" ? "PUT" : "POST") : "GET",
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(path === "recommendation" ? 210000 : 14000),
    });
  } catch {
    throw "offline";
  }
  if (res.status === 429 && path.startsWith("locations/")) throw "throttle";
  if (!res.ok) {
    const detail = String((await res.json().catch(() => ({}))).detail || "");
    const reason: Key = [401, 403].includes(res.status)
      ? "expired"
      : res.status === 409
        ? "busy"
        : res.status === 422
          ? "invalid"
          : path === "catalog" || detail.includes("dataset unavailable")
            ? "dataset"
            : res.status === 504 || /routing/i.test(detail)
              ? "route"
              : "error";
    throw reason;
  }
  return res.json();
}

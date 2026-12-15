# Application integration

## Ownership and execution

~~~mermaid
flowchart TD
 U[React and TypeScript] --> A[FastAPI]
 A --> V[LangGraph validate]
 V -->|valid| E[Integrated search in one worker]
 V -->|invalid| F[Finish]
 E --> I[Member 3 run_profit_optimisation]
 subgraph Existing analytical pipeline
 I --> S[Intelligent search and decision engine]
 S --> M[Market intelligence and calendar]
 S --> P[Price forecasting]
 S --> C[Profit optimisation]
 S --> R[Risk assessment]
 end
 E -->|structured result| T[Evaluate status and data reliability]
 E -->|technical failure| F
 T -->|success| Y[Recommendation context]
 T -->|no eligible or profitable sale| N[No recommendation context]
 Y & N -->|configured| G[Gemini composition]
 Y & N -->|unconfigured| B[Template]
 G -->|invalid or failed| B
 G & B -->|valid explanation and storage enabled| D[Supabase insert]
 G & B -->|storage disabled| L[Session only]
 D -->|failure| L
 D -->|saved| F
 L --> F
 F --> U
~~~

Member 4 adds a typed StateGraph around the integrated pipeline. The four agents are inside one analytical node. The state contains the validated request, private session token, UUID, creation time, analytical payload and display metadata, reliability summary, facts, explanation and source, persistence, actual completed steps and error information. Only the response schema leaves the API. FastAPI rejects invalid body shapes before graph execution. The graph also validates direct invocations and supported choices.

The real worker calls profit_optimisation.integration.run_profit_optimisation once. The existing search loads Member 1's candidates, filters coordinates, uses road limits, requests Member 2's forecasts and applies Member 3's selling rules and risk integration. Observation wrappers forward the original arguments and returns and collect candidate, route, forecast and risk evidence. No chart triggers another search. The worker redirects prediction output to a temporary directory. One API worker permits one active analysis and rejects concurrent submissions. A fresh child process isolates the test fixtures, model memory and module globals. Its stdout is separated from member debug prints and discarded on failure. Do not enable external graph tracing on sensitive requests.

Market data comes from market_intelligence/data. The catalogue combines master commodities and districts with SURROUNDING_DISTRICTS. Member 1's historical market eligibility, trade calendars and verified coordinate checks still apply. The latest 90 observations per candidate are informational. The forecast tab shows captured predictions even when downstream actionability checks exclude them. Holdout MAE and RMSE use the matching crop, normalized market and selected model from multi_series_model_summary.csv. These errors describe historical tests. Forecast availability, model actionability and eligibility to sell are distinct.

Only routed markets within the limit with verified pins and a dated historical price can receive indicative proceeds. The adapter uses calculate_total_costs and calculate_net_profit with zero storage and existing spoilage. Expense parts for ranked options are shown only if the original calculator reconciles with the returned expense total within ₹0.001. The browser formats values and compares quantities. The original analytical_result is never rewritten.

Demo uses the fixed Member 3 test_search_orchestrator helper, controlled market, route, date, calendar and forecast inputs, and the real risk integration with simulated ratings. The simulated test calendar and distances do not describe actual travel. The inputs do not depend on the real form. No real failure activates a fixture.

## HTTP contract

Open http://127.0.0.1:8010/docs for interactive schemas. GET /health and GET /api/catalog are public. For POST /api/recommendation and GET /api/history send X-Session containing 32 cryptographically random bytes as 64 lowercase hexadecimal characters. React generates it in sessionStorage. Treat it as a bearer secret.

~~~json
{
  "mode":"real", "crop":"Tomato", "farmer_district":"Ramanagara",
  "farmer_location":"Ramanagara", "farmer_coordinates":[12.71690691108802,77.27503406080739],
  "harvest_date":"2026-12-01", "quantity_quintals":100,
  "existing_spoilage_rate":0.02, "daily_spoilage_rate":0.02, "max_storage_days":7,
  "fixed_transport_charge":500, "transport_cost_per_km":15,
  "storage_cost_per_quintal_per_day":3, "handling_cost_per_quintal":5,
  "other_costs":100, "max_distance_km":50, "forecast_steps":7
}
~~~

Coordinates are latitude then longitude. The form divides percentages by 100. Rates are fractions in [0,1]. The app limits storage to 0–7 calendar days for the requested MVP. The underlying spoilage utility accepts nonnegative integers and the forecast interface defaults to seven observations. There is no harvest-date adjustment. The browser accepts positive quantities and distances from 0.001 and caps numeric costs, quantities and distances at 10^12. Demo bodies contain only mode, one of now, wait, risk, empty or expand.

HTTP 200 includes analytical_result, inputs, markets, forecasts, breakdown, summary, persistence and steps. Null values indicate absence. NO_ELIGIBLE_SELLING_OPTIONS and NO_PROFITABLE_SELLING_OPTIONS remain distinct. Errors include detail with HTTP 422 for validation, 409 for an active request, 503 for failed execution and 504 for a worker timeout. GET /api/history returns available and items for this session, newest first. The app needs no standalone recomputation endpoints.

## Additional API routes

| Method and path | Identity | Contract |
|---|---|---|
| GET /api/config | Public | accounts flag based on server settings |
| GET /api/markets?crop=Tomato | Public | Latest historical modal observations per district and market with source, date and nullable price |
| GET /api/locations/search?district=Ramanagara&q=Bidadi | Public | Place suggestions with id, name, display_name, district if known, state, country, latitude and longitude |
| GET /api/locations/resolve?district=Ramanagara&id=... | Public | Full selected place or 410 for missing, expired or different-district keys |
| GET /api/profile | Verified bearer token | Own profile or null |
| PUT /api/profile | Verified bearer token | Full replacement of editable fields, authenticated upsert with owner derived on the server |
| GET /api/account/history | Verified bearer token | Latest 30 owned summaries by creation time |
| GET /api/history | X-Session only | Latest 30 session summaries, or available=false on storage failure |
| POST /api/recommendation | X-Session and optional bearer | Existing body. A verified account owns new summaries when present. The token never enters the worker. |

Example profile body without consent for exact storage

~~~json
{"farmer_name":"","preferred_language":"kn","district":"Ramanagara","village":"Bidadi","latitude":null,"longitude":null,"location_consent":false}
~~~

The UI waits 450 ms before searching. Provider points are longitude first and converted to latitude first for Leaflet and the analytical API. A district change clears the old village and pin. Village centre, GPS, manual map and saved points follow the same backend numeric and regional validation. The bounding rectangle is 11.4–18.6° N and 74–78.7° E. Place suggestions require an Indian country code and Karnataka state. The district field may be absent for taluks. Verify such suggestions manually. A refined or GPS point need not equal the suggested village centre. The server does not certify district polygons or land ownership. The map also accepts arrow keys and Enter to set the centre. Coordinates are never required as typed text.

Guest sessions use a random 32-byte X-Session. Accounts use Supabase signInWithOtp and verifyOtp. Authenticated requests include Authorization with a Bearer token. FastAPI calls the configured Supabase Auth user endpoint and requires a confirmed phone. Missing account authorization is rejected. The service role bypasses RLS, so the server derives ownership itself, rejects extra profile keys and filters every account read. Account login does not transfer guest activity. A profile may store a district and village independently of an exact location. Explicit consent and both numeric coordinates are required together.

## Output and privacy

Quantity in kg is divided by 100. Quintals pass through unchanged. A missing harvest date is accepted and never determines demo status. The original worker removes it before analysis. Public history has no raw input, GPS or route fields. A real result contains the submitting farmer's own inputs to render the private map. Do not publish or cache result responses. The UI keeps the current full analysis in memory and stores only guest summaries in sessionStorage. Account sessions use sessionStorage and can be re-established on another device via phone.

Gemini receives only sentence block keys, such as choice, reason, risk and check. It can order them but cannot supply factual text. The backend validates the permutation, renders grounded text locally, and falls back to a fixed order if needed. The response summary includes block_order for localized display. The existing analytical_result is left intact. Demo mode uses fixed inputs and a separate label.

An unconfigured database gives disabled persistence. A write outage gives failed persistence without discarding the analytical result. An unverifiable supplied bearer token never silently becomes a guest. The guest path remains usable by signing out. The geocoding adapter returns 429 on provider throttling and 503 on provider failure. The UI offers map and GPS fallback.

# Phase 9 • Mandi contacts and Ask MandiMind AI

Apply to the Phase 7 or 8 MandiMind folder containing run_app.ps1. This ZIP includes the revised Phase 8 files. It replaces whole source files. Back up any separate team edits first. No migrations, new packages or CSV replacements are required.

Stop both servers before extracting. In PowerShell from the project folder use the working Python environment in its parent directory.

    Expand-Archive -LiteralPath "$HOME\Downloads\MandiMind-Phase9.zip" -DestinationPath . -Force
    & ..\.venv\Scripts\python.exe .\check_gemini.py
    & ..\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8010 --workers 1

The optional check sends a synthetic focus-selection request using GEMINI_API_KEY and GEMINI_MODEL in backend/.env. It consumes quota. Keep secrets out of shared archives. In a second terminal in the same project folder start the frontend.

    Set-Location .\frontend
    npm.cmd run dev

Run a fresh real analysis. The main contact appears under the recommendation. Expand Mandi contact on each ranked card. The directory is read from market_intelligence/data/mandi_operating_days.csv for each analysis by exact mandi_name. Maintain unique names. Fields are address, contact_number, email and working_hours. Review provisional records before relying on them. Duplicate numbers within a row are collapsed. Check the Ramanagara and Mulbagal email spellings and the first Shivamogga phone number with the directory owner. Simulations hide real contact cards.

Under Decision, choose a question or type in English or Kannada. Select another mandi for its costs, price, risk or contact. Waiting and lowest-risk questions compare the whole analysis. The comparison uses the winner versus the selected mandi or the next distinct mandi. The panel keeps up to ten turns while mounted. Changing inputs requires a new analysis. Answers describe the evaluated options only.

Suggested questions work locally. Checking the Gemini box sends typed text and the previous topic through the backend for classification. Do not enter personal information. The server accepts only supported topic labels. Amounts and answers come from local analysis data. If Gemini is unavailable the app uses keyword matching. For a live chat check, enable the checkbox, type a question and look for “Gemini interpreted your question”. Each model call may consume quota. Before public deployment enforce request quotas at the gateway. The in-process concurrency and per-session checks are intended for a local demo.

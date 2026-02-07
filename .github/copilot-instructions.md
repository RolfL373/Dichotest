# Copilot instructions for Dichotica

## Big picture

- Flask app in `main.py` serves the full UI; no API layer or separate backend services.
- App state is primarily in Flask session plus module-level globals (`dicho_results`, `data_saved_flag`), so route handlers often mutate shared state.
- Audio stimuli and test metadata live in `dicho_data.py`; UI templates pull those through the routes.

## Data flow & domain rules

- Patient registration (`/register`) writes a CSV file with **patient header + patient row + blank row + test header** (see `patient_header`/`client_header` in `dicho_data.py`).
- Test flow (`/dicho_test` → `/play_dicho`) appends rows to `dicho_results`; `download_csv` streams a fresh CSV from session data and flips `data_saved_flag`.
- Analysis (`/select_data` → `/analyse`) handles two input types:
  - “Current session” CSV (test-only rows) using session patient data.
  - External archived CSV (patient + test data) detected by patient header presence.
- Plot output is always saved to `static/plot.png` via `plot_result` for display in `templates/show_data.html`.

## Key files & patterns

- `main.py`: all routes, CSV creation/reading, plotting, session/global state.
- `dicho_data.py`: sound lists (`sound_files`), test indices (`tr_index`, `di_index`), headers, and reference values used in analysis.
- `templates/dicho_test.html`: email workflow uses JS to download CSV then opens a `mailto:` link (no server-side email).
- `static/audio/`: audio files referenced by `sound_files` names; keep filenames in sync.

## Conventions to keep

- Use session keys: `user_data`, `index`, `index_list`, `n_dicho`, `n_valid`, `n_eliminated`.
- CSV headers must remain aligned with `client_header` / `patient_header` for analysis logic.
- Test “block” number is computed in `play_dicho` with `bloc_size` from `dicho_data.py`.

## Developer workflows

- App is run as a Flask script (`main.py`); production entrypoint is `web:gunicorn main:app` in `Procfile`.
- Dependencies are pinned in `requirements.txt` (Flask, pandas, matplotlib, gunicorn, psycopg2).

## Integration points

- No database usage in code despite `flask_sqlalchemy` in requirements.
- Email “sending” is client-side only via `mailto:`; see `EMAIL_SETUP_INSTRUCTIONS.txt` for UX details.

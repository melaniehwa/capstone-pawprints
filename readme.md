
# Pawprints: how the files fit together

| File                                   | Role                                                                                                                                                                                      |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `pawprints-supabase.html`            | The web page: login, milestones, photos, chart, sharing, learn tabs for 5 kinds of pet, AI Vet Helper with photo upload, find-help links                                                  |
| `main.py`                            | FastAPI server with two apps: `app` (API + page + Swagger, port 8000) and `frontend` (page only, port 5173). Routes: `/api/ai-vet`, `/health`, and `/api/dev/login` for testing |
| `supabase/functions/ai-vet/index.ts` | Serverless twin of `/api/ai-vet`. Use it **or** `main.py`, not both                                                                                                             |
| `supabase-setup.sql`                 | Tables `milestones` (incl. pet type) and `ai_usage`, table grants, security rules, `pet-photos` bucket. Safe to re-run                                                              |
| `.env.example` → `.env`           | Settings for `main.py`                                                                                                                                                                  |
| `openapi.json`                       | API spec for Swagger/Postman. Regenerate with `python export_openapi.py`                                                                                                                |
| `export_openapi.py`                  | Builds `openapi.json` from `main.py`                                                                                                                                                  |
| `requirements.txt`                   | Python packages for `main.py`                                                                                                                                                           |

## Setup order

1. Run `supabase-setup.sql` in the Supabase SQL Editor.
2. Use **Python 3.9 or newer**. `pip install -r requirements.txt`, copy `.env.example` to `.env` and fill it in, then run `python run.py` and open http://localhost:8000. Unzip into a **fresh folder, not your postlight/backend folder**, so no older copy or other project's `.env` is picked up. On a Mac the `.env` file is hidden in Finder: press Cmd+Shift+. to show it.
3. Start the server: `uvicorn main:app --reload --port 8000`, then open http://localhost:8000 (app) and http://localhost:8000/docs (Swagger).
   Optional second terminal for the page on its own port: `uvicorn main:frontend --reload --port 5173`, then open http://localhost:5173.
   Nothing listens on 5173 unless you start that second command.
4. Optional edge-function route: `supabase functions deploy ai-vet` and set its secrets (see the top of `index.ts`).
   The page uses `main.py` when served by it, and the edge function when the HTML is hosted on its own.

## Settings

| Name                                       | Used by                                                                                    | Where to set                        | Default                                                       |
| ------------------------------------------ | ------------------------------------------------------------------------------------------ | ----------------------------------- | ------------------------------------------------------------- |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`    | `main.py` (also injected into the page)                                                  | `.env`                            | required                                                      |
| `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) | `main.py`, edge function                                                                 | `.env` / `supabase secrets set` | needed for the AI Vet Helper (without it the app still opens) |
| `GEMINI_MODEL`                           | both                                                                                       | same                                | `gemini-3.8-flash`                                          |
| `GEMINI_FALLBACK_MODEL`                  | both                                                                                       | same                                | `gemini-3.7-flash` (used when the main model is overloaded) |
| `AI_REQUESTS_PER_HOUR`                   | both (counted in the `ai_usage` table)                                                   | same                                | `10`                                                        |
| `ENABLE_DEV_LOGIN`                       | `main.py` only                                                                           | `.env`                            | off                                                           |
| `FRONTEND_ORIGIN`                        | `main.py` (CORS: who may call the API)                                                   | `.env`                            | `http://localhost:5173`                                     |
| `API_SERVES_PAGE`                        | `main.py` (`true` = also serve the page on the API port; `run.py --no-5173` sets it) | `.env`                            | off                                                           |
| `API_ORIGIN`                             | `main.py` `frontend` app (where the 5173 page finds the API)                           | `.env`                            | `http://localhost:8000`                                     |

## Keys: which is which

- `SUPABASE_ANON_KEY` is sent to every visitor, so it must be the **publishable/anon** key. `main.py` refuses to start with a `service_role` or `sb_secret_` key.
- Secret keys, the database password (`SUPABASE_DB_URL`) and your Gemini key must stay server-side. Only the Gemini key is used here, and only by the server.

## AI Vet Helper

- The page's **AI Vet Helper** tab: choose a pet from your milestones and its animal type and age load automatically (type and birthday come from the **Pet type** and **Pet's birthday** fields on your milestones). Describe the issue, optionally upload a photo, and Gemini answers with an urgency level, what it can see in the photo, the possible issues, a suggested fix for each, and when to see a vet.
- The request goes to `POST /api/ai-vet` with the pet type, name, age, breed, the description and the optional photo.
- Photos are shrunk in the browser, sent as base64, and must be a real JPG, PNG or WebP of 4 MB or less (checked on the server, not just the file label). They are sent to Google, and the page says so.
- Old milestones without a pet type or birthday still work: choose the type and age by hand. Typing a pet you already have in the milestone form fills in its type and birthday.
- Renamed from `dog-helper` to `ai-vet` (route, edge function folder). If you deployed the old function, remove it with `supabase functions delete dog-helper`.

## If the AI Vet Helper does not work

1. Start the server on **Python 3.9 or newer** (`python3 --version`), then `uvicorn main:app --reload --port 8000`, and open http://localhost:8000.
2. Open http://localhost:8000/docs, run `POST /api/dev/login`, copy the token, click **Authorize**, then run `GET /api/ai-vet/check`. It tests, in order, your login, the `ai_usage` table and a tiny real question to Gemini, and tells you which step fails (a wrong model name or bad key shows Google's own message). It needs `ENABLE_DEV_LOGIN=true` and uses none of your hourly questions.
3. The terminal running `uvicorn` also prints Google's reason whenever a question fails.
4. If the page is opened on another localhost port (for example Vite), it sends AI requests to `http://localhost:8000/api/ai-vet`; that port must be listed in `FRONTEND_ORIGIN`.

## What must stay in sync

- `BUCKET` in the HTML = the bucket in the SQL (`pet-photos`).
- Table `milestones` columns in the SQL = the fields the page reads and writes.
- The three lines `var SUPABASE_URL = ...;`, `var SUPABASE_ANON_KEY = ...;` and `var AI_URL = ...;` at the top of the HTML script are overwritten by `main.py` with the `.env` values (`.env` wins, with a warning if they differ). `main.py` refuses to start if any line goes missing. Opened on its own, the page uses the values written in the file.
- The section labels the AI is told to use are the ones the page turns into cards. The AI prompt, pet types, photo rules, limits and error messages in `main.py` and `index.ts` are identical, and the pet types match the list in the page and the `species` check in the SQL.
- After changing a route in `main.py`, run `python export_openapi.py`.

## Notes

- `main.py` reads only the `.env` next to it. Accepted aliases: `GOOGLE_API_KEY` for `GEMINI_API_KEY`, `GEMINI_CHAT_MODEL` for `GEMINI_MODEL`.
- If `SUPABASE_ANON_KEY` is a service_role / `sb_secret_` key, it is ignored with an error in the terminal (it would be sent to every visitor) and the publishable key written in the HTML is used instead.
- Pawprints has no Vite and no `VITE_` variables. `VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY` belong only in a separate Vite/React project (such as postlight): find them in Supabase > Project Settings > API Keys (Project URL and the publishable key).

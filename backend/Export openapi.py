"""Regenerates openapi.json from main.py. Run after changing any route:  python export_openapi.py
No real keys are needed; placeholders are used just to import the app."""
import json
import os

for key in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "GEMINI_API_KEY"):
    os.environ.setdefault(key, "placeholder")

import main  # noqa: E402

spec = main.app.openapi()
spec["servers"] = [{"url": "http://localhost:8000", "description": "Local dev (uvicorn main:app --reload)"}]
with open("openapi.json", "w", encoding="utf-8") as f:
    json.dump(spec, f, indent=2, ensure_ascii=False)
print("openapi.json written:", ", ".join(spec["paths"]))

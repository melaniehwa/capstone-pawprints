"""Starts Pawprints and explains, in plain English, anything that stops it.

    python run.py                  API + Swagger on http://localhost:8000/docs  AND the page on http://localhost:5173
    python run.py --port 8001      use another API port if 8000 is taken
    python run.py --no-5173        skip 5173 and serve the page on the API port instead

Run it from the folder that contains main.py, .env and pawprints-supabase.html.
"""
import argparse
import os
import socket
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)


def stop(problem: str, fix: str) -> None:
    print(f"\nX  {problem}\n   Fix: {fix}\n")
    sys.exit(1)


def port_busy(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-5173", action="store_true")
    args = ap.parse_args()

    if sys.version_info < (3, 9):
        stop(f"Python {sys.version.split()[0]} is too old.", "install Python 3.9 or newer")
    for module, package in (("fastapi", "fastapi"), ("uvicorn", "uvicorn"), ("httpx", "httpx"), ("dotenv", "python-dotenv")):
        try:
            __import__(module)
        except ImportError:
            stop(f"The package '{package}' is not installed for this Python ({sys.executable}).",
                 "activate your virtual environment, then run:  pip install -r requirements.txt")
    for name in ("main.py", "pawprints-supabase.html"):
        if not (HERE / name).exists():
            stop(f"{name} is not in {HERE}.", "put main.py, .env and pawprints-supabase.html in the same folder, then run this again from there")
    env_file = HERE / ".env"
    if not env_file.exists():
        print(f"!  No .env file in {HERE}. Using the Supabase values written in pawprints-supabase.html.")
        print("   The AI Vet Helper needs a Gemini key: copy .env.example to .env and add GEMINI_API_KEY.\n")
    else:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        if not (os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip()):
            print("!  No GEMINI_API_KEY (or GOOGLE_API_KEY) in .env. The app will open, but the AI Vet Helper will not answer.\n")
    if args.no_5173:
        os.environ["API_SERVES_PAGE"] = "true"  # no separate page server, so the API port serves the page
    if args.port != 8000:
        os.environ["API_ORIGIN"] = f"http://localhost:{args.port}"

    for port in [args.port] + ([5173] if (not args.no_5173) else []):
        if port_busy(port):
            stop(f"Port {port} is already in use by another program (for example another dev server).",
                 (f"stop whatever is using port {port} (for example the postlight 'npm run dev'), then run this again"
                 if port == 5173 else f"stop that program, or run:  python run.py --port {port + 1}"))

    try:
        import main  # also checks the page file; uses only the .env next to it
    except RuntimeError as e:
        stop(str(e), "correct it in .env or the page file and run this again")
    except Exception as e:  # noqa: BLE001
        stop(f"main.py could not start: {type(e).__name__}: {e}", "send this message to whoever is helping you")

    import uvicorn

    if (not args.no_5173):
        second = uvicorn.Server(uvicorn.Config(main.frontend, host="127.0.0.1", port=5173, log_level="warning"))
        threading.Thread(target=second.run, daemon=True).start()
    print("\nPawprints is starting.")
    print(f"  Page file : {main.PAGE}")
    print(f"  Build     : {main.page_build()}  (saved {main.page_saved()}, Python {sys.version.split()[0]})")
    print(f"  Gemini    : {'key found, model ' + main.GEMINI_MODEL if main.GEMINI_API_KEY else 'NO KEY (AI Vet Helper off)'}")
    if not args.no_5173:
        print("  Frontend  : http://localhost:5173")
    print(f"  Swagger   : http://localhost:{args.port}/docs")
    if args.no_5173:
        print(f"  Page      : http://localhost:{args.port}")
    print("  Stop      : press Ctrl+C\n")
    uvicorn.run(main.app, host="127.0.0.1", port=args.port, log_level="info")


if __name__ == "__main__":
    main()
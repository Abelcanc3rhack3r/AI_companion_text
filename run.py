"""Standalone launcher — this is what gets frozen into the .exe.
Starts the FastAPI server and opens the default browser to it automatically,
so a non-technical user can just double-click the .exe."""

import os
import threading
import time
import webbrowser

import uvicorn

from paths import app_dir

HOST = "127.0.0.1"
PORT = 8001


def _ensure_env_file():
    env_path = os.path.join(app_dir(), ".env")
    if not os.path.exists(env_path):
        with open(env_path, "w", encoding="utf-8") as f:
            f.write("GEMINI_API_KEY=\nGEMINI_MODEL=gemini-2.5-flash\n")
        print(
            f"No .env found — created one at {env_path}.\n"
            "Paste your GEMINI_API_KEY into it and restart AICompanion.exe to enable the real Gemini brain.\n"
            "Running now in offline Week-1 fallback mode.\n"
        )


def _open_browser():
    time.sleep(1.5)
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    _ensure_env_file()
    from main import app  # imported after _ensure_env_file so gemini_client's load_dotenv() sees the new file

    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT)

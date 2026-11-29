"""Entry point for Survey Result Explorer.

Run with:   python main.py
(This starts the Streamlit web app defined in app.py and opens your browser.)
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent / "app.py"


def main() -> int:
    if importlib.util.find_spec("streamlit") is None:
        print("Streamlit is not installed.\n"
              "Install the requirements first:\n"
              "    pip install -r requirements.txt")
        return 1
    port = sys.argv[1] if len(sys.argv) > 1 else "8501"
    cmd = [sys.executable, "-m", "streamlit", "run", str(APP), "--server.port", port]
    print(f"Starting Survey Result Explorer at http://localhost:{port}  (Ctrl+C to stop)")
    try:
        return subprocess.call(cmd)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())

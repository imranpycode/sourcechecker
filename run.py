"""One-command local setup and launch: python run.py."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def run(args, cwd=ROOT):
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description="Set up and run SourceCheck locally.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--setup-only", action="store_true")
    parser.add_argument("--rebuild", action="store_true", help="Force a frontend build")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535.")
    isolated = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not isolated.exists():
        print("1/3 Creating a local Python environment...", flush=True)
        venv.create(ROOT / ".venv", with_pip=True)
    requirements = ROOT / ("requirements.lock.txt" if (ROOT / "requirements.lock.txt").exists() else "requirements.txt")
    stamp = ROOT / ".venv" / ".sourcecheck-requirements"
    if not stamp.exists() or stamp.read_text() != requirements.read_text():
        print("1/3 Installing Python dependencies (first run needs internet)...", flush=True)
        run([isolated, "-m", "pip", "install", "-r", requirements])
        stamp.write_text(requirements.read_text())
    frontend = ROOT / "frontend"
    built = frontend / "dist" / "index.html"
    sources = [frontend / "package.json", frontend / "index.html", frontend / "vite.config.js", *list((frontend / "src").rglob("*"))]
    lock = frontend / "package-lock.json"
    if lock.exists():
        sources.append(lock)
    needs_build = args.rebuild or not built.exists() or any(p.is_file() and p.stat().st_mtime > built.stat().st_mtime for p in sources)
    if needs_build:
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise RuntimeError("Install Node.js 22.12+ (or 24+) and restart your terminal, then run python run.py again.")
        print("2/3 Installing and building the React interface...", flush=True)
        run([npm, "ci" if lock.exists() else "install", "--no-fund", "--no-audit"], frontend)
        run([npm, "run", "build"], frontend)
    if args.setup_only:
        print("Setup complete. Run python run.py to start the website.")
        return
    print(f"3/3 SourceCheck is starting at http://127.0.0.1:{args.port}\nPress Ctrl+C to stop.", flush=True)
    run([isolated, "-m", "uvicorn", "backend.api:app", "--host", "127.0.0.1", "--port", args.port])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSourceCheck stopped.")
    except (subprocess.CalledProcessError, OSError, RuntimeError) as exc:
        print(f"Setup/start failed: {exc}\nCheck your internet connection and Python/Node installation, then retry.", file=sys.stderr)
        sys.exit(1)

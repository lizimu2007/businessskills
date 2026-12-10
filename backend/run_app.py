"""Double-click entry point for the packaged desktop-style app.

Starts the FastAPI server (with the built React SPA embedded), chooses a free
port, opens the default browser and keeps running until the window is closed.
"""
from __future__ import annotations

import argparse
import logging
import os
import socket
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path


APP_TITLE = "AI Commerce Studio"


def default_data_dir() -> Path:
    explicit = os.getenv("APP_DATA_DIR")
    if explicit:
        return Path(explicit).expanduser()
    if getattr(sys, "frozen", False):
        base = os.getenv("LOCALAPPDATA") or os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        return Path(base) / "AICommerceStudio"
    return Path(__file__).resolve().parent / "data"


def pick_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def open_when_ready(port: int, timeout: float = 45.0) -> None:
    deadline = time.time() + timeout
    url = f"http://127.0.0.1:{port}/"
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1.5) as response:
                if response.status == 200:
                    webbrowser.open(url)
                    return
        except Exception:
            time.sleep(0.4)
    webbrowser.open(url)


def set_console_title() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.kernel32.SetConsoleTitleW(f"{APP_TITLE} - 关闭此窗口即退出")
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description=APP_TITLE)
    parser.add_argument("--port", type=int, default=int(os.getenv("APP_PORT", "8000")))
    parser.add_argument("--no-browser", action="store_true", help="不要自动打开浏览器")
    args = parser.parse_args()

    data_dir = default_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("APP_DATA_DIR", str(data_dir))

    # Keep seeding on first launch, but never reset an existing database automatically.
    os.environ.setdefault("SEED_DEMO_RUN", "true")
    os.environ.setdefault("RESET_DB_ON_START", "false")

    log_path = data_dir / "app.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(log_path, encoding="utf-8")],
    )
    logger = logging.getLogger("launcher")

    set_console_title()
    print("=" * 68)
    print(f"  {APP_TITLE}  v1.0.0")
    print("  模拟 AI 电商平台 · Mock 模式开箱即用 · 关闭窗口即退出")
    print("=" * 68)
    print(f"  数据目录: {data_dir}")
    print(f"  运行日志: {log_path}")
    print()

    try:
        from app.config import settings
        from app.main import app as fastapi_app
        import uvicorn

        port = pick_port(args.port)
        url = f"http://127.0.0.1:{port}/"
        print(f"  前端界面: {url}")
        print(f"  接口文档: {url}docs")
        print(f"  数据库  : {settings.DATABASE_URL}")
        if settings.FRONTEND_DIST.is_dir():
            print(f"  前端资源: {settings.FRONTEND_DIST}")
        print()
        print("  正在启动，浏览器会自动打开。按 Ctrl+C 或直接关闭窗口退出。")
        print("-" * 68)
        logger.info("Starting %s on port %s (data=%s)", APP_TITLE, port, data_dir)

        if not args.no_browser:
            threading.Thread(target=open_when_ready, args=(port,), daemon=True).start()

        uvicorn.run(
            fastapi_app,
            host="127.0.0.1",
            port=port,
            log_level="info",
            access_log=False,
            log_config=None,
        )
        return 0
    except KeyboardInterrupt:
        print("\n已停止。")
        return 0
    except Exception:
        logger.exception("启动失败")
        traceback.print_exc()
        if getattr(sys, "frozen", False):
            try:
                input("\n启动失败，按 Enter 关闭窗口…")
            except EOFError:
                pass
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

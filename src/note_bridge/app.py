"""Desktop entry point. Only the installed, trusted UI receives a Python bridge."""

from __future__ import annotations

import argparse
import logging
import multiprocessing
import sys
import threading
import time
from pathlib import Path

from .bridge import Bridge
from .desktop import gtk_runtime, show_message
from .paths import AppPaths


def frontend_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "ui" / "index.html"
    return Path(__file__).resolve().parents[2] / "ui" / "dist" / "index.html"


def main():
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(description="笔记互迁")
    parser.add_argument("--check", action="store_true", help="检查本地安装资源，不启动窗口")
    parser.add_argument("--smoke-test", action="store_true", help="验证真实窗口和桥接后退出，不进行平台登录")
    args = parser.parse_args()
    index = frontend_path()
    if args.check:
        print("frontend=present" if index.is_file() else "frontend=missing")
        return 0 if index.is_file() else 1
    if sys.platform not in ("win32", "linux"):
        raise SystemExit("当前桌面版本支持 Windows 10／11 和 Linux。")
    linux = sys.platform == "linux"
    if not index.is_file():
        show_message("缺少界面资源。请先运行系统对应的准备脚本；安装版本请重新安装。")
        return 1

    if linux:
        try:
            Gtk = gtk_runtime()
        except (ImportError, ValueError):
            print("缺少 GTK 3 或 WebKitGTK 4.1（2.42 或更高版本）。请按 README-development.md 安装 Linux 依赖。", file=sys.stderr)
            return 1
        if not Gtk.init_check()[0]:
            print("无法连接图形桌面。请在 Linux 桌面会话中启动笔记互迁。", file=sys.stderr)
            return 1

    logging.getLogger("pywebview").setLevel(logging.CRITICAL)
    paths = AppPaths.default()
    paths.prepare()
    from .instance import InstanceLock

    instance = InstanceLock(paths.root)
    if instance.already_running:
        instance.close()
        show_message("笔记互迁已在运行，请切回已打开的窗口。", error=False)
        return 0

    import webview

    bridge = Bridge(paths)
    window = webview.create_window(
        "笔记互迁",
        str(index),
        js_api=bridge,
        width=1200,
        height=850,
        min_size=(900, 650),
        frameless=not linux,
        easy_drag=False,
        background_color="#f4f5f7",
        text_select=True,
    )
    bridge._bind(window)
    window.events.closing += bridge._closing
    window.events.closed += bridge._shutdown
    smoke = {"ok": False}

    def smoke_test():
        try:
            if not window.events.loaded.wait(30):
                raise RuntimeError("window_not_loaded")
            ready = "Boolean(window.pywebview?.api?.get_app_state && document.querySelector('main'))"
            if linux:
                ready += " && !document.querySelector('.window-actions')"
            for _ in range(30):
                if window.evaluate_js(ready):
                    break
                time.sleep(0.2)
            else:
                raise RuntimeError("desktop_ui_not_ready")
            completed = threading.Event()

            def receive(result):
                smoke["ok"] = bool(
                    result and result.get("ok") and len(result.get("data", {}).get("platforms", [])) == 7
                )
                completed.set()

            window.evaluate_js("window.pywebview.api.get_app_state()", callback=receive)
            completed.wait(15)
            print("native_bridge=" + ("passed" if smoke["ok"] else "failed"), flush=True)
        except Exception as error:
            print("native_bridge_error=" + type(error).__name__, flush=True)
        finally:
            window.destroy()

    try:
        webview.start(
            func=smoke_test if args.smoke_test else None,
            gui="gtk" if linux else "edgechromium",
            debug=False,
            private_mode=True,
            storage_path=None if linux else str(paths.root / "browser-session"),
        )
    except Exception as error:
        runtime = "GTK 3 和 WebKitGTK 4.1（2.42 或更高版本）" if linux else "Microsoft Edge WebView2 Runtime"
        show_message(f"桌面窗口启动失败（{type(error).__name__}）。请确认已安装 {runtime}。")
        return 1
    finally:
        bridge._shutdown()
        instance.close()
    return 0 if not args.smoke_test or smoke["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

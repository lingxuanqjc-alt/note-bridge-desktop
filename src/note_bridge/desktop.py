"""Operating system integration for the desktop and login windows."""

import ctypes
import os
import sys
from pathlib import Path

from .errors import BridgeError


def gtk_runtime():
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("WebKit2", "4.1")
    gi.require_version("Soup", "3.0")
    from gi.repository import Gtk, WebKit2

    if not hasattr(WebKit2.CookieManager, "get_all_cookies"):
        raise ValueError("WebKitGTK 2.42 or later is required")
    return Gtk


def show_message(message: str, *, error: bool = True) -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(None, message, "笔记互迁", 0x10 if error else 0x40)
        return
    print(message, file=sys.stderr)
    try:
        Gtk = gtk_runtime()
    except (ImportError, ValueError):
        return
    if Gtk.init_check()[0]:
        dialog = Gtk.MessageDialog(
            title="笔记互迁",
            message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text=message,
        )
        dialog.run()
        dialog.destroy()


def open_folder(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(path))
        return

    from gi.repository import Gio, GLib

    try:
        Gio.AppInfo.launch_default_for_uri(path.resolve().as_uri())
    except GLib.Error:
        raise BridgeError("open_directory_failed", "无法打开目录，请确认系统已设置默认文件管理器。") from None

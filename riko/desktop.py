"""Explicit Windows app, media and foreground browser commands."""
import ctypes
from ctypes import wintypes
from atexit import register
import csv
import io
import os
import re
import subprocess
from pathlib import Path

from riko import web

_KEYS = {
    "volume up": (0xAF,), "volume down": (0xAE,), "mute volume": (0xAD,), "toggle mute": (0xAD,),
    "pause music": (0xB3,), "resume music": (0xB3,), "next track": (0xB0,), "previous track": (0xB1,),
    "show desktop": (0x5B, 0x44), "minimize all windows": (0x5B, 0x4D),
}
_BROWSER_KEYS = {
    "new tab": (0x11, 0x54), "close tab": (0x11, 0x57), "next tab": (0x11, 0x09),
    "previous tab": (0x11, 0x10, 0x09), "go back": (0x12, 0x25), "go forward": (0x12, 0x27),
    "refresh page": (0x74,), "scroll up": (0x21,), "scroll down": (0x22,),
    "scroll to top": (0x11, 0x24), "scroll to bottom": (0x11, 0x23),
    "zoom in": (0x11, 0xBB), "zoom out": (0x11, 0xBD), "reset zoom": (0x11, 0x30),
    "find on page": (0x11, 0x46),
}
_APP_URIS = {"spotify": "spotify:", "steam": "steam:", "roblox": "roblox:",
             "whatsapp": "whatsapp:", "telegram": "tg:", "settings": "ms-settings:",
             "wifi settings": "ms-settings:network-wifi", "bluetooth settings": "ms-settings:bluetooth",
             "display settings": "ms-settings:display", "sound settings": "ms-settings:sound",
             "minecraft": "minecraft:"}
_APPS = {
    "task manager": ("Taskmgr.exe", r"System32\Taskmgr.exe"),
    "snipping tool": ("SnippingTool.exe", r"System32\SnippingTool.exe"),
    "discord": ("Discord.exe", r"Discord\Update.exe"),
    "epic games": ("EpicGamesLauncher.exe", r"Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe"),
    "vscode": ("Code.exe", r"Programs\Microsoft VS Code\Code.exe"),
    "visual studio code": ("Code.exe", r"Programs\Microsoft VS Code\Code.exe"),
    "cursor": ("Cursor.exe", r"Programs\cursor\Cursor.exe"),
    "vlc": ("vlc.exe", r"VideoLAN\VLC\vlc.exe"),
    "anki": ("anki.exe", r"Anki\anki.exe"),
    "postman": ("Postman.exe", r"Postman\Postman.exe"),
    "virtualbox": ("VirtualBox.exe", r"Oracle\VirtualBox\VirtualBox.exe"),
    "ollama": ("ollama app.exe", r"Programs\Ollama\ollama app.exe"),
    "vtube studio": ("VTube Studio.exe", r"Steam\steamapps\common\VTube Studio\VTube Studio.exe"),
    "desktop mate": ("DesktopMate.exe", r"Steam\steamapps\common\Desktop Mate\DesktopMate.exe"),
    "obs studio": ("obs64.exe", r"obs-studio\bin\64bit\obs64.exe"),
    "pycharm": ("pycharm64.exe", r"JetBrains\PyCharm\bin\pycharm64.exe"),
}
_GAME_NAMES = {"robloxplayerbeta.exe": "Roblox", "minecraft.windows.exe": "Minecraft",
               "valorant-win64-shipping.exe": "Valorant", "gta5.exe": "GTA V",
               "cs2.exe": "Counter-Strike 2", "fortniteclient-win64-shipping.exe": "Fortnite",
               "eldenring.exe": "Elden Ring", "steam.exe": "Steam"}
_POWER = {"shutdown": "/s", "restart": "/r", "sleep pc": None, "hibernate": None,
          "empty recycle bin": None}


def _keys(chord):
    for key in chord:
        ctypes.windll.user32.keybd_event(key, 0, 0, 0)
    for key in reversed(chord):
        ctypes.windll.user32.keybd_event(key, 0, 2, 0)


def _foreground_browser():
    user, kernel = ctypes.windll.user32, ctypes.windll.kernel32
    user.GetForegroundWindow.restype = wintypes.HWND
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD))
    process_id = wintypes.DWORD()
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    user.GetWindowThreadProcessId(user.GetForegroundWindow(), ctypes.byref(process_id))
    process = kernel.OpenProcess(0x1000, False, process_id)
    if not process:
        return False
    try:
        filename = ctypes.create_unicode_buffer(2048)
        size = wintypes.DWORD(len(filename))
        if kernel.QueryFullProcessImageNameW(process, 0, filename, ctypes.byref(size)):
            supported = {exe.casefold() for exe, _ in web._BROWSERS.values()}
            return Path(filename.value).name.casefold() in supported
        return False
    finally:
        kernel.CloseHandle(process)


def active_games():
    if os.name != "nt":
        return []
    tasklist = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tasklist.exe"
    result = subprocess.run([tasklist, "/FO", "CSV", "/NH"], check=True,
                            stdout=subprocess.PIPE, text=True, errors="replace", timeout=5,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    processes = {row[0].casefold() for row in csv.reader(io.StringIO(result.stdout)) if row}
    return sorted(game for exe, game in _GAME_NAMES.items() if exe in processes)


def _open(app):
    if app in _APP_URIS:
        os.startfile(_APP_URIS[app])
        return f"I asked Windows to open {app}, senpai."
    executable, relative = _APPS[app]
    for root in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "SystemRoot"):
        folder = os.getenv(root)
        if not folder:
            continue
        path = Path(folder) / relative
        if path.is_file():
            arguments = [path, "--processStart", "Discord.exe"] if app == "discord" else [path]
            subprocess.Popen(arguments, cwd=path.parent)
            return f"I opened {app}, senpai."
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            registered, _ = web._registered_app(winreg, hive, executable)
            path = Path(registered)
            if path.is_file():
                subprocess.Popen([path], cwd=path.parent)
                return f"I opened {app}, senpai."
        except OSError:
            continue
    return f"I couldn't locate {app}, senpai. Make sure it's installed."


def _confirm_system_action(command):
    accepted = ctypes.windll.user32.MessageBoxW(
        None, f"Allow Riruru to {command}?", "Confirm Windows action", 0x10124
    )
    if accepted != 6:  # IDYES. No is the default button.
        return "Canceled, senpai."
    if command == "empty recycle bin":
        result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1)
        return "I emptied the Recycle Bin, senpai." if result == 0 else "Windows couldn't empty the Recycle Bin."
    if command in {"sleep pc", "hibernate"}:
        suspend = ctypes.windll.powrprof.SetSuspendState
        suspend.argtypes = (ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_ubyte)
        suspend.restype = ctypes.c_ubyte
        return "Done, senpai." if suspend(command == "hibernate", 0, 0) else "Windows couldn't change its power state."
    shutdown = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "shutdown.exe"
    subprocess.run([shutdown, _POWER[command], "/t", "0"], check=True, timeout=5, capture_output=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    return "Windows accepted the request."


def start_mate():
    configured = os.getenv("RIRURU_MATE_ENGINE_EXE")
    if not configured:
        raise ValueError("Set RIRURU_MATE_ENGINE_EXE to your installed Mate Engine executable.")
    path = Path(configured).expanduser().resolve()
    if not path.is_file() or path.suffix.casefold() != ".exe":
        raise ValueError("RIRURU_MATE_ENGINE_EXE must point to an installed Windows executable.")
    child = subprocess.Popen([path], cwd=path.parent)

    def close():
        if child.poll() is None:
            child.terminate()

    register(close)


def _brightness(delta):
    powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / (
        "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    script = (
        "$ErrorActionPreference='Stop'; "
        "$current=Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness "
        "| Where-Object Active | Select-Object -First 1; "
        "if ($null -eq $current) {exit 2}; "
        "$method=Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods "
        "| Where-Object InstanceName -eq $current.InstanceName | Select-Object -First 1; "
        f"$level=[byte][Math]::Max(0,[Math]::Min(100,[int]$current.CurrentBrightness + ({delta}))); "
        "$response=Invoke-CimMethod -InputObject $method -MethodName WmiSetBrightness "
        "-Arguments @{Timeout=[uint32]1;Brightness=$level}; if ($response.ReturnValue -ne 0) {exit 2}"
    )
    subprocess.run([powershell, "-NoProfile", "-NonInteractive", "-Command", script],
                   check=True, timeout=6, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return "Brightness adjusted, senpai."


def reply(text):
    command = re.sub(r"^(?:please |(?:can|could|would) you |can )", "", text.strip(), flags=re.I).casefold().rstrip(" .?!")
    if re.fullmatch(r"(?:open|show|click(?: on)?) (?:the )?(?:users|performance|processes|details|startup apps|services)(?: tab)?(?: and check it)?", command):
        return "I can open Task Manager, but I can't inspect or switch its tabs from this voice command yet, senpai."
    command = {
        "increase volume": "volume up", "decrease volume": "volume down", "turn up the volume": "volume up",
        "increase the volume": "volume up", "decrease the volume": "volume down",
        "turn down the volume": "volume down", "increase brightness": "brightness up",
        "decrease brightness": "brightness down", "lower brightness": "brightness down",
        "increase the brightness": "brightness up", "decrease the brightness": "brightness down",
    }.get(command, command)
    app = re.fullmatch(r"(?:open|launch|start) (?:the )?(.+)", command)
    name = app[1] if app else ""
    snapshot = command in {"take a screenshot", "quick screenshot"}
    brightness = command in {"brightness up", "brightness down"}
    if command not in _KEYS and command not in _BROWSER_KEYS and command not in {
        "what game am i playing", "detect games", "lock screen", "lock my pc",
    } and command not in _POWER and name not in _APPS and name not in _APP_URIS and not (snapshot or brightness):
        return None
    if os.name != "nt":
        return "That shortcut requires Windows, senpai."
    try:
        if command in _POWER:
            return _confirm_system_action(command)
        if brightness:
            return _brightness(10 if command.endswith("up") else -10)
        if command in _KEYS:
            _keys(_KEYS[command])
            if command in {"mute volume", "toggle mute"}:
                return "I toggled the mute setting, senpai."
            return "Done, senpai."
        if command in _BROWSER_KEYS:
            if not _foreground_browser():
                return "Bring the browser you want to control to the foreground, senpai."
            _keys(_BROWSER_KEYS[command])
            return "Done, senpai."
        if command in {"what game am i playing", "detect games"}:
            games = active_games()
            return f"I detected {', '.join(games)}, senpai." if games else "I don't see a supported game running."
        if command in {"lock screen", "lock my pc"}:
            if ctypes.windll.user32.LockWorkStation():
                return "Locking Windows, senpai."
            return "Windows didn't lock, senpai."
        if snapshot:
            os.startfile("ms-screenclip:")
            return "Choose what to capture in the Windows snipping overlay."
        return _open(name)
    except (OSError, subprocess.SubprocessError):
        return "Windows couldn't complete that action, senpai."

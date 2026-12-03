"""Read-before-write Windows settings with the shared undo journal."""
import os
import re
import subprocess
from contextlib import contextmanager

from riko import files


@contextmanager
def _endpoint():
    import comtypes
    from pycaw.pycaw import AudioUtilities
    comtypes.CoInitialize()
    try:
        yield AudioUtilities.GetSpeakers().EndpointVolume
    finally:
        comtypes.CoUninitialize()


def volume():
    with _endpoint() as endpoint:
        return endpoint.GetMasterVolumeLevelScalar(), bool(endpoint.GetMute())


def set_volume(level, mute):
    with _endpoint() as endpoint:
        previous = endpoint.GetMasterVolumeLevelScalar(), endpoint.GetMute()
        try:
            endpoint.SetMasterVolumeLevelScalar(level, None)
            endpoint.SetMute(mute, None)
        except Exception:
            endpoint.SetMasterVolumeLevelScalar(previous[0], None)
            endpoint.SetMute(previous[1], None)
            raise


def brightness():
    import screen_brightness_control as sbc
    return sbc.get_brightness(display=0)[0]


def set_brightness(level):
    import screen_brightness_control as sbc
    sbc.set_brightness(level, display=0)


def theme(values=None):
    import winreg
    path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    keys = ["AppsUseLightTheme", "SystemUsesLightTheme"]
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        if values is not None:
            for name, value in zip(keys, values):
                if value is None:
                    try:
                        winreg.DeleteValue(key, name)
                    except FileNotFoundError:
                        pass
                else:
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
            return
        result = []
        for name in keys:
            try:
                result.append(winreg.QueryValueEx(key, name)[0])
            except FileNotFoundError:
                result.append(None)
        return result


def reply(text):
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).casefold().rstrip(" .!?")
    aliases = {"increase volume": "volume up", "decrease volume": "volume down",
               "increase brightness": "brightness up", "decrease brightness": "brightness down",
               "mute": "mute volume", "unmute": "unmute volume"}
    command = aliases.get(command, command)
    volume_match = re.fullmatch(r"set (?:the )?volume (?:to )?(\d{1,3})(?: percent|%)?", command)
    bright_match = re.fullmatch(r"set (?:the )?brightness (?:to )?(\d{1,3})(?: percent|%)?", command)
    vol = command in {"volume up", "volume down", "mute volume", "unmute volume"}
    bright = command in {"brightness up", "brightness down"}
    themed = command in {"dark mode", "light mode", "enable dark mode", "disable dark mode"}
    wifi = command in {"toggle wifi", "wifi on", "wifi off", "enable wifi", "disable wifi"}
    if not (volume_match or bright_match or vol or bright or themed or wifi):
        return None
    if os.name != "nt":
        return "Native system settings currently require Windows, senpai."
    try:
        if volume_match or vol:
            before = volume()
            level, muted = before
            if volume_match:
                if int(volume_match[1]) > 100:
                    return "Choose a volume from 0 to 100 percent."
                level = int(volume_match[1]) / 100
            elif command.endswith("up"):
                level = min(1, level + .05)
            elif command.endswith("down"):
                level = max(0, level - .05)
            else:
                muted = command == "mute volume"
            set_volume(level, muted)
            after = (level, bool(muted))
            def reverse():
                current = volume()
                if abs(current[0] - after[0]) > .002 or current[1] != after[1]:
                    raise ValueError("Volume changed after Riruru's action.")
                set_volume(*before)
            files.remember("volume change", reverse)
            return f"Volume is {round(level*100)} percent{' and muted' if muted else ''}, senpai. Say undo to restore it."
        if bright_match or bright:
            before = brightness()
            level = int(bright_match[1]) if bright_match else max(0, min(100, before + (10 if command.endswith("up") else -10)))
            if not 0 <= level <= 100:
                return "Choose brightness from 0 to 100 percent."
            set_brightness(level)
            def reverse():
                if brightness() != level:
                    raise ValueError("Brightness changed after Riruru's action.")
                set_brightness(before)
            files.remember("brightness change", reverse)
            return f"Brightness is {level} percent, senpai. Say undo to restore it."
        if themed:
            before = theme()
            after = [int(command in {"light mode", "disable dark mode"})] * 2
            try:
                theme(after)
            except OSError:
                theme(before)
                raise
            def reverse():
                if theme() != after:
                    raise ValueError("Theme changed after Riruru's action.")
                theme(before)
            files.remember("theme change", reverse)
            return "Windows theme updated, senpai. Say undo to restore it."
        if wifi:
            import ctypes
            answer = ctypes.windll.user32.MessageBoxW(None, "Allow Riruru to change Wi-Fi? This can disconnect your session.",
                                                       "Confirm Wi-Fi change", 0x10124)
            if answer != 6:
                return "Canceled, senpai."
            script = "$ErrorActionPreference='Stop'; $wifi=@(Get-NetAdapter -Physical | Where-Object { $_.NdisPhysicalMedium -eq 9 }); if (!$wifi.Count) {throw 'No Wi-Fi adapter found'}; "
            if command in {"wifi on", "enable wifi"}:
                script += "$wifi | Enable-NetAdapter -Confirm:$false"
            elif command in {"wifi off", "disable wifi"}:
                script += "$wifi | Disable-NetAdapter -Confirm:$false"
            else:
                script += "foreach($w in $wifi){if($w.Status -eq 'Disabled'){$w|Enable-NetAdapter -Confirm:$false}else{$w|Disable-NetAdapter -Confirm:$false}}"
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                           check=True, capture_output=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW)
            return "Wi-Fi setting updated, senpai."
    except Exception as exc:
        return f"Windows couldn't change that setting ({type(exc).__name__}). Check optional dependencies and device support."
    return None

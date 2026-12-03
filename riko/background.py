"""Windows login startup and reminder notifications independent of the chat process."""
import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from riko.config import ROOT


def _task(name, when, arguments, *, logon=False):
    if os.name != "nt":
        return False
    task = ET.Element("Task", version="1.2", xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task")
    trigger = ET.SubElement(ET.SubElement(task, "Triggers"), "LogonTrigger" if logon else "TimeTrigger")
    if not logon:
        ET.SubElement(trigger, "StartBoundary").text = when.isoformat(timespec="seconds")
    ET.SubElement(trigger, "Enabled").text = "true"
    settings = ET.SubElement(task, "Settings")
    ET.SubElement(settings, "StartWhenAvailable").text = "true"
    ET.SubElement(settings, "DisallowStartIfOnBatteries").text = "false"
    ET.SubElement(settings, "StopIfGoingOnBatteries").text = "false"
    action = ET.SubElement(ET.SubElement(task, "Actions"), "Exec")
    ET.SubElement(action, "Command").text = sys.executable
    ET.SubElement(action, "Arguments").text = arguments
    ET.SubElement(action, "WorkingDirectory").text = str(ROOT)
    folder = ROOT / ".riruru"
    folder.mkdir(exist_ok=True)
    xml = folder / (name.replace("\\", "-") + ".xml")
    ET.ElementTree(task).write(xml, encoding="utf-16", xml_declaration=True)
    try:
        subprocess.run(["schtasks.exe", "/Create", "/TN", name, "/XML", str(xml), "/F"],
                       check=True, timeout=10, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return True
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        xml.unlink(missing_ok=True)


def schedule(identifier, due):
    return _task("Riruru-Reminder-" + str(identifier), datetime.fromtimestamp(due),
                 "-m riko.background --reminder " + str(int(identifier)))


def cancel(identifier):
    if os.name == "nt":
        subprocess.run(["schtasks.exe", "/Delete", "/TN", "Riruru-Reminder-" + str(int(identifier)), "/F"],
                       timeout=10, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


def autostart(enabled):
    if os.name != "nt":
        return "Login startup integration currently requires Windows, senpai."
    if enabled:
        okay = _task("Riruru-Startup", None, subprocess.list2cmdline([str(ROOT / "main.py"), "--lite"]), logon=True)
        return "Riruru will start at your next Windows login." if okay else "Windows couldn't register login startup."
    result = subprocess.run(["schtasks.exe", "/Delete", "/TN", "Riruru-Startup", "/F"],
                            timeout=10, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return "Login startup disabled." if result.returncode == 0 else "No startup task was removed."


def deliver(identifier):
    from riko import memory
    with memory._database() as db:
        rows = db.execute("DELETE FROM reminders WHERE id=? AND due<=? RETURNING message",
                          (identifier, datetime.now().timestamp() + 1)).fetchall()
    if rows and os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, rows[0][0], "Riruru reminder", 0x10040)
    cancel(identifier)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reminder", type=int, required=True)
    deliver(parser.parse_args().reminder)

"""Measure read-only doctor startup without audio capture or network checks."""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

import psutil


ROOT = Path(__file__).resolve().parents[1]


def sample_once():
    started = time.perf_counter()
    child = subprocess.Popen([sys.executable, str(ROOT / 'main.py'), '--doctor'],
                             cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
    process = psutil.Process(child.pid)
    peak = 0
    while child.poll() is None:
        try:
            family = [process, *process.children(recursive=True)]
            peak = max(peak, sum(member.memory_info().rss for member in family if member.is_running()))
        except psutil.Error:
            break
        time.sleep(.01)
    out, err = child.communicate(timeout=5)
    elapsed = time.perf_counter() - started
    if child.returncode:
        raise RuntimeError(f'Doctor exited {child.returncode}: {err.decode(errors="replace")[-500:]}')
    return {'seconds': round(elapsed, 3), 'sampled_peak_mib': round(peak / 1048576, 1),
            'checks': out.count(b'[')}


if __name__ == '__main__':
    runs = [sample_once() for _ in range(3)]
    print(json.dumps({'runs': runs,
                      'median_seconds': statistics.median(row['seconds'] for row in runs),
                      'median_sampled_peak_mib': statistics.median(row['sampled_peak_mib'] for row in runs)},
                     indent=2))

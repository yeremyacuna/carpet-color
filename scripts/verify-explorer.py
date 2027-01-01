"""Exercise a real Explorer window using only disposable folders and a private profile."""

import argparse
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from PIL import ImageGrab

from src.core.folder_manager import FolderManager
from src.core.windows_files import identity, unlink_owned

# Client crop and reference/target sample positions for the tested 100% DPI view.
SAMPLES = {
    32: ((57, 24), (57, 70)),
    48: ((37, 29), (134, 29)),
    96: ((69, 50), (187, 50)),
    256: ((143, 132), (438, 132)),
}


def powershell(script):
    return subprocess.check_output(["pwsh", "-NoProfile", "-Command", script], text=True).strip()


def measure(hwnd, size, name, operation, expected, output):
    reference, target = SAMPLES[size]
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=1) as worker:
        task = worker.submit(operation)
        while True:
            image = ImageGrab.grab(window=hwnd).crop((195, 140, 795, 470))
            elapsed = time.perf_counter() - start
            original = image.getpixel(reference)
            if size == 32 and image.getpixel(target) == image.getpixel((0, 0)):
                # Explorer can arrange small icons horizontally in a wide window.
                target = (366, 24)
            actual = image.getpixel(target)
            if original[0] <= original[1] or original[1] <= original[2]:
                raise RuntimeError("Reference pixel is outside the yellow icon. Check DPI and layout.")
            yellow = actual[0] > actual[1] > actual[2] and actual[1] - actual[2] > 55
            matches = yellow if expected is None else (
                not yellow and actual[expected] > max(actual[i] for i in range(3) if i != expected))
            if matches or elapsed >= 2:
                break
            time.sleep(.025)
    result = task.result()
    if not result.success:
        raise RuntimeError(result.error)
    status = "PASS" if matches and elapsed < 2 else "FAIL"
    print(size, name, f"{elapsed:.3f}", status, actual,
          f"operation={time.perf_counter()-start:.3f}", flush=True)
    image.save(output / f"{size}-{name}.png")
    return result, status == "PASS"


def run(output):
    passed = True
    with tempfile.TemporaryDirectory(prefix="ColorFold-QA-") as temp, patch.dict(os.environ, LOCALAPPDATA=temp):
        root = Path(temp) / "Design"
        studio = root / "Studio"
        studio.mkdir(parents=True)
        (root / "Reference").mkdir()
        powershell(f'$shell=New-Object -ComObject Shell.Application; $shell.Explore("{root}")')
        time.sleep(2)
        query = ('$shell=New-Object -ComObject Shell.Application; '
                 f'$window=$shell.Windows() | Where-Object {{$_.Document.Folder.Self.Path -eq "{root}"}}; ')
        hwnd = int(powershell(query + "$window.HWND"))
        try:
            for size in SAMPLES:
                powershell(query + f"$window.Document.CurrentViewMode=1; $window.Document.IconSize={size}")
                time.sleep(.8)
                previous = None
                for color, name, channel in (("#EF4444", "red", 0), ("#14B8A6", "teal", 1),
                                             ("#3B82F6", "blue", 2), (None, "undo", 1),
                                             (None, "restore", None)):
                    if color:
                        operation = lambda: FolderManager.apply_color(str(studio), color)
                    elif name == "undo":
                        operation = lambda: FolderManager.undo(previous.undo)
                    else:
                        operation = lambda: FolderManager.restore_folder(str(studio))
                    previous, ok = measure(hwnd, size, name, operation, channel, output)
                    passed &= ok
                    time.sleep(.25)
            _, ok = measure(hwnd, size, "manual-before",
                                 lambda: FolderManager.apply_color(str(studio), "#EF4444"), 0, output)
            passed &= ok
            ini = studio / "desktop.ini"
            unlink_owned(ini, identity(ini.stat()))
            time.sleep(.7)
            image = ImageGrab.grab(window=hwnd).crop((195, 140, 795, 470))
            image.save(output / "manual-deletion.png")
            reference, target = SAMPLES[size]
            print("manual-deletion", image.getpixel(target), image.getpixel(reference), flush=True)
            powershell(query + "$window.Refresh()")
            time.sleep(.45)
            image = ImageGrab.grab(window=hwnd).crop((195, 140, 795, 470))
            image.save(output / "manual-refresh.png")
            print("manual-refresh", image.getpixel(target), image.getpixel(reference), flush=True)
            _, ok = measure(hwnd, size, "manual-cleanup", lambda: FolderManager.restore_folder(str(studio)),
                            None, output)
            passed &= ok and not list(studio.iterdir())
        finally:
            powershell(query + "$window.Quit()")
    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    raise SystemExit(0 if run(args.output) else 1)

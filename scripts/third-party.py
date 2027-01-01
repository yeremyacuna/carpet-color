"""Collect the license notices shipped with the exact build environment."""

import sys
from importlib.metadata import distribution
from pathlib import Path


def main(output):
    notices = ["Carpet Color · Third-party notices",
               "Color Fold by Yeremy Acuña Chavez. Folder artwork is provided by Windows.",
               "Inno Setup · https://jrsoftware.org/files/is/license.txt",
               "Tcl/Tk · https://www.tcl-lang.org/software/tcltk/license.html"]
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    for notice in sorted(Path("assets/symbols").glob("*-LICENSE.txt")):
        notices.append(notice.stem+"\n"+notice.read_text(encoding="utf-8"))
    if python_license.is_file():
        notices.append("Python\n" + python_license.read_text(encoding="utf-8"))
    for name in ("customtkinter", "Pillow", "tkinterdnd2", "darkdetect", "packaging", "pyinstaller",
                 "pyinstaller-hooks-contrib", "altgraph", "pefile", "pywin32-ctypes", "setuptools"):
        package = distribution(name)
        notices.append(f"{name} {package.version}")
        for entry in package.files or ():
            if entry.name.upper().startswith(("COPYING", "LICENSE", "NOTICE")) and ".dist-info" in str(entry):
                notices.append(entry.locate().read_text(encoding="utf-8", errors="replace"))
    output.write_text("\n\n".join(notices), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

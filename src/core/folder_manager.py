from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from src.core.icon_generator import FolderIconGenerator, IconGenerationError, normalize_hex_color


ICON_FILE_NAME = ".carpet-color.ico"


@dataclass(frozen=True)
class FolderColorResult:
    success: bool
    message: str
    folder_path: Path | None = None
    icon_path: Path | None = None
    error: str | None = None


class FolderManager:
    """Windows folder customization operations."""

    @staticmethod
    def apply_color(folder_path: str, hex_color: str) -> FolderColorResult:
        try:
            target_dir = FolderManager._validate_folder(folder_path)
            color = normalize_hex_color(hex_color)
            icon_path = target_dir / ICON_FILE_NAME

            if icon_path.exists():
                FolderManager._attrib(icon_path, "-h", "-s")

            FolderIconGenerator.generate(color, icon_path)
            FolderManager._write_desktop_ini(target_dir, icon_path)
            FolderManager._attrib(icon_path, "+h", "+s")
            FolderManager._attrib(target_dir, "+r")

            return FolderColorResult(
                success=True,
                message="Color aplicado correctamente. Actualiza el Explorador con F5 si no ves el cambio de inmediato.",
                folder_path=target_dir,
                icon_path=icon_path,
            )
        except (OSError, subprocess.CalledProcessError, IconGenerationError, ValueError) as exc:
            return FolderColorResult(
                success=False,
                message="No se pudo aplicar el color a la carpeta.",
                error=str(exc),
            )

    @staticmethod
    def restore_folder(folder_path: str) -> FolderColorResult:
        try:
            target_dir = FolderManager._validate_folder(folder_path)
            ini_file = target_dir / "desktop.ini"
            icon_file = target_dir / ICON_FILE_NAME

            if ini_file.exists():
                FolderManager._attrib(ini_file, "-h", "-s")
                ini_file.unlink()

            if icon_file.exists():
                FolderManager._attrib(icon_file, "-h", "-s")
                icon_file.unlink()

            FolderManager._attrib(target_dir, "-r")
            return FolderColorResult(
                success=True,
                message="La carpeta se restauró correctamente. Actualiza el Explorador con F5 si hace falta.",
                folder_path=target_dir,
            )
        except (OSError, subprocess.CalledProcessError, ValueError) as exc:
            return FolderColorResult(
                success=False,
                message="No se pudo restaurar la carpeta.",
                error=str(exc),
            )

    @staticmethod
    def _validate_folder(folder_path: str) -> Path:
        if not folder_path or not folder_path.strip():
            raise ValueError("Selecciona una carpeta válida.")

        target_dir = Path(folder_path).expanduser().resolve()
        if not target_dir.exists():
            raise ValueError("La carpeta seleccionada no existe.")
        if not target_dir.is_dir():
            raise ValueError("La ruta seleccionada no es una carpeta.")

        return target_dir

    @staticmethod
    def _write_desktop_ini(target_dir: Path, icon_path: Path) -> None:
        ini_file = target_dir / "desktop.ini"

        if ini_file.exists():
            FolderManager._attrib(ini_file, "-h", "-s")

        payload = "[.ShellClassInfo]\n" f"IconResource={icon_path},0\n"
        ini_file.write_text(payload, encoding=FolderManager._windows_text_encoding(), newline="\r\n")
        FolderManager._attrib(ini_file, "+h", "+s")

    @staticmethod
    def _attrib(path: Path, *attributes: str) -> None:
        command = ["attrib", *attributes, str(path)]
        subprocess.run(command, check=True, capture_output=True, text=True)

    @staticmethod
    def _windows_text_encoding() -> str:
        return "mbcs" if sys.platform == "win32" else "utf-8"

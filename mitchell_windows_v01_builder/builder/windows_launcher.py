"""Windows desktop bootstrap for Mitchell Lab Analysis v0.1.

This EXE is produced by PyInstaller on Windows. The companion runtime ZIP
contains Python, R and all analysis libraries. No download on first launch.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import time
import traceback
import zipfile

VERSION = "0.1.0"
RUNTIME_ZIP_NAME = "runtime-win-64.zip"
APP_NAME = "Mitchell Lab Analysis"


def source_folder() -> Path:
    return Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def data_root() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "MitchellLabAnalysis" / VERSION


def windows_message(message: str, is_error: bool = True) -> None:
    try:
        flags = (0x10 if is_error else 0x40) | 0x0
        ctypes.windll.user32.MessageBoxW(None, str(message), APP_NAME, flags)
    except Exception:
        print(message, file=sys.stderr)


def verify_hash(archive: Path, expected_file: Path) -> None:
    expected = expected_file.read_text(encoding="ascii").split()[0].lower()
    if len(expected) != 64 or not all(c in "0123456789abcdef" for c in expected):
        raise RuntimeError("Runtime checksum file is invalid")
    h = hashlib.sha256()
    with archive.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    if h.hexdigest() != expected:
        raise RuntimeError("Runtime checksum mismatch. Re-extract the complete release ZIP")


def rscript_candidates(prefix: Path):
    """Conda-forge R on Windows may place Rscript under Library/bin or Scripts."""
    for relative in (
        "Scripts/Rscript.exe", "Library/bin/Rscript.exe",
        "Library/lib/R/bin/Rscript.exe", "Library/lib/R/bin/x64/Rscript.exe",
        "bin/Rscript.exe", "Rscript.exe",
    ):
        yield prefix / relative
    # Only use a fallback if package layout changes in a future conda release.
    for item in prefix.rglob("Rscript.exe"):
        yield item


def find_rscript(prefix: Path) -> Path:
    for candidate in rscript_candidates(prefix):
        if candidate.is_file():
            return candidate
    raise RuntimeError("Bundled Rscript.exe not found after extraction")


def environment(prefix: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([
        str(prefix), str(prefix / "Library" / "bin"),
        str(prefix / "Scripts"), str(prefix / "Library" / "usr" / "bin"),
        env.get("PATH", ""),
    ])
    env.pop("PYTHONHOME", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["RSCRIPT_PATH"] = str(find_rscript(prefix))
    env.pop("R_HOME", None)
    env.pop("R_LIBS_USER", None)
    return env


def extract_runtime(archive: Path, prefix: Path) -> None:
    with zipfile.ZipFile(archive) as zf:
        for item in zf.infolist():
            pure = PurePosixPath(item.filename.replace("\\", "/"))
            if pure.is_absolute() or ".." in pure.parts or ":" in pure.parts[0]:
                raise RuntimeError("Unsafe runtime archive member detected")
        zf.extractall(prefix)


def unpack_script(prefix: Path) -> Path:
    candidates = [
        prefix / "Scripts" / "conda-unpack-script.py",
        prefix / "Scripts" / "conda-unpack.py",
        prefix / "conda-unpack",
    ]
    for item in candidates:
        if item.is_file():
            return item
    raise RuntimeError("conda-unpack script missing from Windows runtime package")


def run_unpacked_python(prefix: Path, script: Path, env: dict[str, str]):
    p = subprocess.run([str(prefix / "python.exe"), str(script)], cwd=str(prefix),
                       env=env, capture_output=True, text=True, timeout=900)
    if p.returncode:
        raise RuntimeError("Conda runtime relocation failed: " + (p.stderr or p.stdout)[-1500:])


def init_runtime(source: Path, target: Path):
    archive = source / RUNTIME_ZIP_NAME
    checksum = source / "runtime.sha256"
    if not archive.is_file() or not checksum.is_file():
        raise RuntimeError("Runtime ZIP/checksum is missing. Keep all extracted release files together")
    complete = target / ".mitchell_runtime_ready"
    if complete.is_file() and (target / "pythonw.exe").is_file():
        return

    lock = target.parent / ".runtime_setup_lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(180):
        try:
            lock.mkdir()
            break
        except FileExistsError:
            if complete.is_file():
                return
            time.sleep(1)
    else:
        raise RuntimeError("Another first-launch setup is still running. Close it and try again")

    try:
        if complete.is_file():
            return
        windows_message("First launch will extract the bundled Python and R runtimes. This may take several minutes.\n\nNo internet connection or separate installation is required.", False)
        verify_hash(archive, checksum)
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)
        extract_runtime(archive, target)
        python = target / "python.exe"
        pythonw = target / "pythonw.exe"
        if not python.is_file() or not pythonw.is_file():
            raise RuntimeError("Bundled Python executables are missing")
        env = environment(target)
        run_unpacked_python(target, unpack_script(target), env)
        subprocess.run([str(python), "-c", "import tkinter,pandas,numpy,openpyxl,xlrd"],
                       env=env, check=True, timeout=90, capture_output=True)
        # Verify that R really starts from the relocated directory.
        subprocess.run([str(find_rscript(target)), "--vanilla", "-e",
                        'stopifnot(requireNamespace("readxl",quietly=TRUE));cat("R OK\\n")'],
                       env=env, check=True, timeout=120, capture_output=True)
        complete.write_text("0.1.0\n", encoding="utf-8")
    except Exception:
        # Preserve failure state for inspection; next run will retry extraction.
        raise
    finally:
        try:
            lock.rmdir()
        except OSError:
            pass


def main():
    source = source_folder()
    application = source / "app" / "desktop_app.py"
    if not application.is_file():
        raise RuntimeError("The app/desktop_app.py file is missing from the release folder")
    prefix = data_root() / "runtime"
    init_runtime(source, prefix)
    env = environment(prefix)
    pythonw = prefix / "pythonw.exe"
    if not pythonw.is_file():
        raise RuntimeError("Bundled pythonw.exe missing")
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen([str(pythonw), str(application)], cwd=str(application.parent),
                     env=env, **kwargs)


if __name__ == "__main__":
    log_file = data_root() / "Logs" / "WindowsLauncher.log"
    try:
        main()
    except Exception as exc:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        with log_file.open("a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
            f.write(traceback.format_exc() + "\n")
        windows_message(f"The app could not start:\n\n{exc}\n\nDiagnostic log:\n{log_file}")
        sys.exit(1)

"""Fail-closed development isolation.

A DEV build must never read or write the installed application's settings,
recent files, signatures, search index, form autosave, IPC endpoint, default
reader association or update state.  The launcher names an absolute dev root
through ``OPENREADER_DEV_ROOT``; this module configures every persistent path
before the GUI, settings or IPC are created and refuses to start if anything
escapes that root.

Production behaviour is unchanged when the environment variable is absent and
the source tree has no ``DEV_BUILD`` marker.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

DEV_ENV = "OPENREADER_DEV_ROOT"
DEV_MARKER = "DEV_BUILD"
PROD_APP_NAME = "OpenReader"
DEV_APP_NAME = "OpenReader DEV v1.3.0"
PROD_IPC = "OpenReader-IPC"
DEV_IPC = "OpenReader-DEV-v1.3.0-IPC"
ORG = "Sparsh Sam"
APP = "OpenReader"


class DevIsolationError(RuntimeError):
    """Raised when a DEV launch cannot be proven to be isolated."""


_runtime: dict[str, Any] = {
    "configured": False,
    "dev": False,
    "root": None,
    "home": None,
    "config": None,
    "logs": None,
}


def _reset_for_tests() -> None:
    _runtime.update(
        configured=False, dev=False, root=None, home=None, config=None, logs=None
    )


def is_dev() -> bool:
    if _runtime.get("configured"):
        return bool(_runtime.get("dev"))
    return bool(os.environ.get(DEV_ENV))


def dev_root() -> Path | None:
    root = _runtime.get("root")
    if root is not None:
        return Path(root)
    env_root = os.environ.get(DEV_ENV)
    return Path(env_root).expanduser().resolve() if env_root else None


def app_name() -> str:
    return DEV_APP_NAME if is_dev() else PROD_APP_NAME


def ipc_name() -> str:
    return DEV_IPC if is_dev() else PROD_IPC


def allow_default_reader_prompt() -> bool:
    return not is_dev()


def allow_update_checks() -> bool:
    return not is_dev()


def allow_file_associations() -> bool:
    return not is_dev()


def settings():
    """Return QSettings bound to the active (isolated or real) profile."""
    from PySide6.QtCore import QSettings

    if is_dev():
        return QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, ORG, APP
        )
    return QSettings(ORG, APP)


def log_dir() -> Path:
    """Directory for updater/diagnostic logs.

    DEV logs stay inside the isolated development root; production keeps the
    existing per-user temporary directory.
    """
    root = dev_root()
    if is_dev() and root is not None:
        path = root / "logs" / "updates"
    else:
        path = Path(tempfile.gettempdir()) / "PDFReader-Updates"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _patch_search_index(home: Path) -> Path:
    library = home / ".pdfreader" / "library"
    try:
        from pdfreader_lib import search_index

        search_index.LIBRARY_DIR = library
        search_index.DB_PATH = library / "index.db"
    except Exception:
        pass
    return library


def enforce(source_dir: Path | str | None = None) -> None:
    """Configure and verify isolation before any persistent service starts."""
    if _runtime.get("configured"):
        return

    source = (
        Path(source_dir).expanduser().resolve()
        if source_dir is not None
        else Path(__file__).resolve().parents[1]
    )
    env_root = os.environ.get(DEV_ENV)

    if not env_root:
        if (source / DEV_MARKER).exists():
            raise DevIsolationError(
                "This is a DEV build but OPENREADER_DEV_ROOT is not set. "
                "Launch it with the isolated development launcher; refusing to "
                "start and touch the installed application's settings."
            )
        _runtime.update(
            configured=True,
            dev=False,
            root=None,
            home=Path.home(),
            config=None,
            logs=None,
        )
        return

    root = Path(env_root).expanduser().resolve()
    if not root.is_dir():
        raise DevIsolationError(f"OPENREADER_DEV_ROOT does not exist: {root}")

    state = root / "state"
    home = state / "home"
    config = state / "config"
    logs = root / "logs"
    for path in (
        home / "AppData" / "Roaming",
        home / "AppData" / "Local",
        config,
        logs,
    ):
        path.mkdir(parents=True, exist_ok=True)

    os.environ["USERPROFILE"] = str(home)
    os.environ["HOME"] = str(home)
    os.environ["APPDATA"] = str(home / "AppData" / "Roaming")
    os.environ["LOCALAPPDATA"] = str(home / "AppData" / "Local")

    from PySide6.QtCore import QCoreApplication, QSettings

    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(config)
    )
    QCoreApplication.setOrganizationName(ORG)
    QCoreApplication.setApplicationName(DEV_APP_NAME)

    _runtime.update(
        configured=True,
        dev=True,
        root=root,
        home=home,
        config=config,
        logs=logs,
    )
    _patch_search_index(home)

    report = verify()
    problems = []
    for key in ("home", "settings_file", "app_data", "search_index"):
        value = report.get(key)
        if not value:
            problems.append(f"{key} could not be resolved")
            continue
        try:
            resolved = Path(value).resolve()
        except OSError:
            problems.append(f"{key} is not a filesystem path: {value!r}")
            continue
        if not resolved.is_relative_to(root):
            problems.append(f"{key} escapes the dev root: {resolved}")
    if problems:
        raise DevIsolationError(
            "Development isolation failed:\n  - " + "\n  - ".join(problems)
        )


def verify() -> dict[str, Any]:
    """Return the resolved persistent paths for the active profile."""
    from PySide6.QtCore import QStandardPaths

    if not _runtime.get("configured"):
        enforce()

    home = Path(_runtime.get("home") or Path.home())
    library = _patch_search_index(home)
    app_data = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )
    return {
        "dev": is_dev(),
        "root": str(_runtime.get("root") or ""),
        "home": str(home),
        "config": str(_runtime.get("config") or ""),
        "settings_file": str(settings().fileName()),
        "app_data": app_data,
        "search_index": str(library),
        "log_dir": str(log_dir()),
        "app_name": app_name(),
        "ipc": ipc_name(),
        "allow_default_reader_prompt": allow_default_reader_prompt(),
        "allow_update_checks": allow_update_checks(),
        "allow_file_associations": allow_file_associations(),
    }

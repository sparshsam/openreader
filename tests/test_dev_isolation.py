"""Fail-closed development isolation tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from pdfreader_lib import dev_isolation


@pytest.fixture(autouse=True)
def reset_isolation():
    dev_isolation._reset_for_tests()
    yield
    dev_isolation._reset_for_tests()


def _make_root(tmp_path: Path) -> Path:
    root = tmp_path / "devroot"
    (root / "source").mkdir(parents=True)
    (root / "state").mkdir()
    (root / "logs").mkdir()
    return root


def test_dev_root_isolates_settings_and_fails_closed(tmp_path, monkeypatch):
    root = _make_root(tmp_path)
    monkeypatch.setenv("OPENREADER_DEV_ROOT", str(root))

    dev_isolation.enforce(source_dir=root / "source")

    assert dev_isolation.is_dev() is True
    assert dev_isolation.dev_root() == root.resolve()
    assert Path.home().is_relative_to(root.resolve())
    settings_file = Path(dev_isolation.settings().fileName())
    assert settings_file.is_relative_to(root.resolve())
    assert dev_isolation.ipc_name() == "OpenReader-DEV-v1.3.0-IPC"
    assert dev_isolation.app_name() == "OpenReader DEV v1.3.0"
    assert dev_isolation.allow_default_reader_prompt() is False
    assert dev_isolation.allow_update_checks() is False
    assert dev_isolation.allow_file_associations() is False
    report = dev_isolation.verify()
    assert Path(report["search_index"]).is_relative_to(root.resolve())
    assert Path(report["settings_file"]).is_relative_to(root.resolve())


def test_dev_build_marker_without_root_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENREADER_DEV_ROOT", raising=False)
    source = tmp_path / "source"
    source.mkdir()
    (source / "DEV_BUILD").write_text("dev", encoding="utf-8")

    with pytest.raises(dev_isolation.DevIsolationError):
        dev_isolation.enforce(source_dir=source)


def test_plain_source_without_marker_is_production(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENREADER_DEV_ROOT", raising=False)
    source = tmp_path / "source"
    source.mkdir()

    dev_isolation.enforce(source_dir=source)

    assert dev_isolation.is_dev() is False
    assert dev_isolation.allow_default_reader_prompt() is True
    assert dev_isolation.allow_update_checks() is True
    assert dev_isolation.app_name() == "OpenReader"
    assert dev_isolation.ipc_name() == "OpenReader-IPC"


def test_invalid_dev_root_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENREADER_DEV_ROOT", str(tmp_path / "missing"))
    with pytest.raises(dev_isolation.DevIsolationError):
        dev_isolation.enforce(source_dir=tmp_path)


def test_dev_log_dir_stays_inside_the_root(tmp_path, monkeypatch):
    root = _make_root(tmp_path)
    monkeypatch.setenv("OPENREADER_DEV_ROOT", str(root))
    dev_isolation.enforce(source_dir=root / "source")
    assert dev_isolation.log_dir().is_relative_to(root.resolve())

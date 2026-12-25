"""Malformed config, bad scale values, IPC handler errors, chat-log replay."""

from __future__ import annotations

import socket
import threading
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from personal_assistant_dashboard import config, config_manager, ipc
from personal_assistant_dashboard.chat_tab import _CHAT_LOG_ENTRY
from personal_assistant_dashboard.dpi import apply_dpi_scaling, detect_scale_factor


def test_pa_config_non_dict_is_empty(tmp_path: Path) -> None:
    cfg = tmp_path / "c.json"
    cfg.write_text("[1, 2]", encoding="utf-8")
    with patch.object(config, "_PA_CONFIG", cfg):
        assert config._load_pa_config() == {}


def test_pa_config_bad_utf8_is_empty(tmp_path: Path) -> None:
    cfg = tmp_path / "c.json"
    cfg.write_bytes(b"\xff\xfe\x00")
    with patch.object(config, "_PA_CONFIG", cfg):
        assert config._load_pa_config() == {}


def test_load_config_replaces_wrong_typed_sections(tmp_path: Path) -> None:
    path = config_manager._config_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("jira:\ngithub:\ncalendars: x\n", encoding="utf-8")
    cfg = config_manager.load_config(repo_path=tmp_path)
    assert cfg == config_manager._empty_config()


def test_load_config_drops_jira_entries_without_key(tmp_path: Path) -> None:
    path = config_manager._config_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("jira:\n  - key: A-1\n  - foo: bar\n  - 3\n", encoding="utf-8")
    cfg = config_manager.load_config(repo_path=tmp_path)
    assert cfg["jira"] == [{"key": "A-1"}]


@pytest.mark.parametrize("bad", ["0", "-1", "nan", "inf"])
def test_env_scale_rejects_non_positive_or_non_finite(bad: str) -> None:
    root = MagicMock()
    root.winfo_screenmmwidth.return_value = 0
    with patch.dict("os.environ", {"PA_DASHBOARD_SCALE": bad}, clear=True):
        with patch("personal_assistant_dashboard.dpi.sys.platform", "darwin"):
            assert detect_scale_factor(root) == 1.0


@pytest.mark.parametrize("bad", [0.0, -2.0, float("nan"), float("inf")])
def test_apply_override_rejects_bad_factor(bad: float) -> None:
    root = MagicMock()
    root.tk.call.return_value = 1.0
    assert apply_dpi_scaling(root, override=bad) == 1.0


def test_chat_log_entry_survives_h2_in_response() -> None:
    log = "## You (10:00)\nhi\n## Claude (10:01)\n## Heading\ntext\n## You (10:02)\nx\n"
    found = _CHAT_LOG_ENTRY.findall(log)
    assert [f[0] for f in found] == ["You", "Claude", "You"]
    assert "## Heading" in found[1][2]


@pytest.mark.skipif(not hasattr(socket, "AF_UNIX"), reason="needs AF_UNIX")
def test_ipc_survives_handler_exception(tmp_path: Path) -> None:
    path = tmp_path / "pa.sock"
    calls: list[str] = []
    done = threading.Event()

    def on_request(command: str, tab: int | None) -> None:
        calls.append(command)
        if len(calls) == 1:
            raise RuntimeError("boom")
        done.set()

    server = ipc.serve(on_request, path)
    try:
        assert ipc.send("show", path).startswith("error:")
        assert ipc.send("show", path) == "ok"
        assert done.wait(2)
    finally:
        ipc.close(server, path)


def test_mutating_config_refuses_to_overwrite_malformed_file(tmp_path: Path) -> None:
    path = config_manager._config_path(tmp_path)
    path.parent.mkdir(parents=True)
    text = "jira:\n- tier: active\n- key: A-1\n"
    path.write_text(text)
    with pytest.raises(ValueError):
        config_manager.add_calendar("x", repo_path=tmp_path)
    assert path.read_text() == text

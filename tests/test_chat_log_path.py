"""The checkpoint exclude and the chat-log directory share one constant."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from personal_assistant_dashboard import checkpoint, config
from personal_assistant_dashboard.chat_tab import CHAT_LOG_DIR


def test_checkpoint_exclude_matches_chat_log_dir() -> None:
    assert CHAT_LOG_DIR == config.WORK_DIR / config.CHAT_LOG_RELPATH
    with patch.object(checkpoint, "run_cmd") as run:
        run.return_value = MagicMock(returncode=1, stderr="")
        checkpoint.run_checkpoint(Path("."))
    assert run.call_args_list[0].args[0] == [
        "git",
        "add",
        ".",
        f":(exclude){config.CHAT_LOG_RELPATH}",
    ]
    assert config.CHAT_LOG_RELPATH == "scratch/chat-log"

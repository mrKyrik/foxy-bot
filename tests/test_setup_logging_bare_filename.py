"""setup_logging bare-filename repro: dirname('discord.log') == '' must not crash.

Regression test for core/logger.py:35
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
which raised FileNotFoundError when log_file had no directory component.
"""

import logging

import core.logger as logger_module
from core.logger import setup_logging


def test_setup_logging_bare_filename(tmp_path, monkeypatch):
    root = logging.getLogger()
    saved_handlers = root.handlers[:]
    saved_level = root.level
    saved_discord_levels = {
        name: logging.getLogger(name).level
        for name in ("discord", "discord.http", "discord.gateway")
    }
    saved_configured = logger_module._CONFIGURED

    monkeypatch.setattr(logger_module, "_CONFIGURED", False)
    monkeypatch.chdir(tmp_path)
    try:
        # Must not raise FileNotFoundError on empty dirname.
        setup_logging("discord.log")
        assert (tmp_path / "discord.log").is_file()
    finally:
        for handler in root.handlers[:]:
            if handler not in saved_handlers:
                root.removeHandler(handler)
                handler.close()
        root.setLevel(saved_level)
        for name, level in saved_discord_levels.items():
            logging.getLogger(name).setLevel(level)
        logger_module._CONFIGURED = saved_configured


def test_setup_logging_with_directory_still_creates_dir(tmp_path, monkeypatch):
    """Path-with-dirname behaviour is unchanged: missing dir is created."""
    root = logging.getLogger()
    saved_handlers = root.handlers[:]
    saved_level = root.level
    saved_configured = logger_module._CONFIGURED

    monkeypatch.setattr(logger_module, "_CONFIGURED", False)
    monkeypatch.chdir(tmp_path)
    try:
        setup_logging("sub/dir/app.log")
        assert (tmp_path / "sub" / "dir" / "app.log").is_file()
    finally:
        for handler in root.handlers[:]:
            if handler not in saved_handlers:
                root.removeHandler(handler)
                handler.close()
        root.setLevel(saved_level)
        logger_module._CONFIGURED = saved_configured

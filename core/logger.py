from __future__ import annotations
"""
core/logger.py
--------------
Central logging configuration.

Usage (in every module):
    import logging
    log = logging.getLogger(__name__)
    log.info("A message")
"""

import logging
import os
from logging.handlers import RotatingFileHandler

_CONFIGURED = False


def setup_logging(log_file: str = "Data/discord.log", level: int = logging.INFO) -> None:
    """
    Sets up the application's logging infrastructure once.
    Repeated calls are no-ops: only the first call takes effect.

    Args:
        log_file: Path of the log file.
        level:    Root logger level (default INFO).
    """
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True

    # Create the Data/ directory if missing (bare filename -> dirname '' -> '.')
    os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)

    # -------------------------------------------------------
    # Format
    # -------------------------------------------------------
    fmt = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # -------------------------------------------------------
    # File handler — 5 MB x 3 backups, UTF-8
    # -------------------------------------------------------
    file_handler = RotatingFileHandler(
        filename=log_file,
        encoding="utf-8",
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        mode="a",
    )
    file_handler.setFormatter(fmt)
    file_handler.setLevel(logging.DEBUG)  # Write everything to the file

    # -------------------------------------------------------
    # Console handler — INFO and above only
    # -------------------------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    console_handler.setLevel(logging.INFO)

    # -------------------------------------------------------
    # Root logger
    # -------------------------------------------------------
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)  # Child handlers filter
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    # Keep discord.py's own logs at WARNING instead of DEBUG
    # (otherwise the log file fills up with discord-internal messages)
    logging.getLogger("discord").setLevel(logging.WARNING)
    logging.getLogger("discord.http").setLevel(logging.WARNING)
    logging.getLogger("discord.gateway").setLevel(logging.WARNING)

    logging.getLogger(__name__).info("Logging system started -> %s", log_file)

"""core.logger.setup_logging dogrudan testleri (yalniz yeni test dosyasi).

setup_logging kok logger'a global yan etki yapar (handler ekler, seviyeleri
degistirir, _CONFIGURED'i True yapar). Bu yuzden her test setUp'ta mevcut
durumu snapshot'lar, tearDown/try-finally ile handlers + seviyeler +
_CONFIGURED'i eski haline getirir ve eklenen dosya handler'ini kapatir.
Siralamaya bagimli olmamak icin setUp _CONFIGURED'i False'a zorlar
(onceki test main.py'yi import edip setup_logging'i zaten cagirmis olabilir).
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler
from pathlib import Path

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import core.logger as core_logger  # noqa: E402
from core.logger import setup_logging  # noqa: E402

_DISCORD_LOGGERS = ("discord", "discord.http", "discord.gateway")


class SetupLoggingTest(unittest.TestCase):
    def setUp(self):
        self._root = logging.getLogger()
        self._saved_handlers = list(self._root.handlers)
        self._saved_root_level = self._root.level
        self._saved_discord_levels = {
            name: logging.getLogger(name).level for name in _DISCORD_LOGGERS
        }
        self._saved_configured = core_logger._CONFIGURED
        core_logger._CONFIGURED = False
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def tearDown(self):
        self._restore()

    def _restore(self):
        # Eklenen handler'lari once kapat (Windows'ta tmp temizligi icin),
        # sonra kok logger'i snapshot'a cek.
        for handler in list(self._root.handlers):
            if handler not in self._saved_handlers:
                try:
                    handler.flush()
                except Exception:
                    pass
                try:
                    handler.close()
                except Exception:
                    pass
        self._root.handlers[:] = self._saved_handlers
        self._root.setLevel(self._saved_root_level)
        for name, level in self._saved_discord_levels.items():
            logging.getLogger(name).setLevel(level)
        core_logger._CONFIGURED = self._saved_configured

    @contextmanager
    def _preserved(self):
        try:
            yield
        finally:
            self._restore()

    def _new_handlers(self):
        return [h for h in self._root.handlers if h not in self._saved_handlers]

    def test_creates_missing_directory_and_tmp_log_file(self):
        log_file = self.tmpdir / "logs" / "nested" / "discord.log"
        self.assertFalse(log_file.parent.exists())
        with self._preserved():
            setup_logging(str(log_file))
            self.assertTrue(log_file.parent.is_dir())
            self.assertTrue(log_file.is_file())

            file_handlers = [
                h for h in self._new_handlers()
                if isinstance(h, RotatingFileHandler)
            ]
            self.assertEqual(len(file_handlers), 1)
            handler = file_handlers[0]
            self.assertEqual(
                Path(handler.baseFilename).resolve(), log_file.resolve()
            )
            self.assertEqual(handler.maxBytes, 5 * 1024 * 1024)
            self.assertEqual(handler.backupCount, 3)
            self.assertEqual(handler.level, logging.DEBUG)

            for h in self._new_handlers():
                h.flush()
            content = log_file.read_text(encoding="utf-8")
            self.assertIn("Logging sistemi başlatıldı", content)
            self.assertIn(str(log_file), content)

    def test_first_call_adds_two_handlers_and_sets_root_debug(self):
        log_file = self.tmpdir / "discord.log"
        before = len(self._saved_handlers)
        with self._preserved():
            setup_logging(str(log_file))
            self.assertEqual(len(self._root.handlers), before + 2)
            self.assertTrue(core_logger._CONFIGURED)
            self.assertEqual(self._root.level, logging.DEBUG)

            new = self._new_handlers()
            self.assertEqual(len(new), 2)
            file_handlers = [
                h for h in new if isinstance(h, RotatingFileHandler)
            ]
            console_handlers = [
                h for h in new if not isinstance(h, RotatingFileHandler)
            ]
            self.assertEqual(len(file_handlers), 1)
            self.assertEqual(len(console_handlers), 1)
            self.assertIsInstance(console_handlers[0], logging.StreamHandler)
            self.assertEqual(console_handlers[0].level, logging.INFO)

    def test_second_call_is_noop_via_configured_guard(self):
        first_log = self.tmpdir / "first" / "discord.log"
        second_log = self.tmpdir / "second" / "discord.log"
        with self._preserved():
            setup_logging(str(first_log))
            handlers_after_first = list(self._root.handlers)
            self.assertTrue(core_logger._CONFIGURED)

            setup_logging(str(second_log))

            # Guard erken doner: yeni handler yok, ikinci yol yaratilmaz.
            self.assertEqual(list(self._root.handlers), handlers_after_first)
            self.assertFalse(second_log.parent.exists())
            self.assertFalse(second_log.exists())
            self.assertTrue(core_logger._CONFIGURED)

    def test_discord_loggers_set_to_warning(self):
        # setup_logging oncesi seviyeler farkli olsun ki WARNING atamasi gozlemlensin.
        for name in _DISCORD_LOGGERS:
            logging.getLogger(name).setLevel(logging.DEBUG)
        log_file = self.tmpdir / "discord.log"
        with self._preserved():
            setup_logging(str(log_file))
            for name in _DISCORD_LOGGERS:
                self.assertEqual(
                    logging.getLogger(name).level,
                    logging.WARNING,
                    f"{name} WARNING olmali",
                )


if __name__ == "__main__":
    unittest.main()

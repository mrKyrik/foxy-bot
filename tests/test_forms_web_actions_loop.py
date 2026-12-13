import asyncio
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import Commands.forms as forms_module
from Commands.forms import FormsCog


class TestWebActionsLoopOuterExcept(unittest.TestCase):
    def test_db_error_logged_once_and_loop_continues(self):
        # fetchall (forms.py:626) is outside the inner per-action try, so a
        # failure there lands in the outer except. The outer handler must
        # log via log.exception (same pattern as the inner :675-676) and
        # must not raise / kill the loop: a second iteration still runs.
        db = SimpleNamespace(
            fetchall=AsyncMock(side_effect=[RuntimeError("db down"), []])
        )
        cog = FormsCog.__new__(FormsCog)  # skip __init__: loop.start() at :582
        cog.bot = SimpleNamespace(db=db)

        async def run_twice():
            with patch.object(forms_module, "log") as mock_log:
                await cog.web_actions_loop()  # must not raise
                await cog.web_actions_loop()  # loop continues: fetchall -> []
            return mock_log

        mock_log = asyncio.run(run_twice())
        mock_log.exception.assert_called_once()
        self.assertEqual(db.fetchall.call_count, 2)


if __name__ == "__main__":
    unittest.main()

"""FINAL5-G6 tests: setup application-panel bugfix (setup.py 'app' vs 'form')."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock

from Commands.administration.setup import SetupDropdown


def _mock_interaction() -> MagicMock:
    interaction = MagicMock()
    interaction.response.edit_message = AsyncMock()
    interaction.response.send_message = AsyncMock()
    return interaction


def _set_values(dropdown: SetupDropdown, value: str) -> None:
    dropdown._values = [value]  # discord.py Select.values is read-only; backing field is _values


class TestSetupDropdownApplicationRouting(unittest.TestCase):
    def test_application_option_value_routes_to_form_view(self) -> None:
        dropdown = SetupDropdown(MagicMock())
        option = next(o for o in dropdown.options if o.label == "Başvuru Sistemi")
        _set_values(dropdown, option.value)
        interaction = _mock_interaction()

        asyncio.run(dropdown.callback(interaction))

        # Routed to a setup view (edit_message), not the "module not loaded" fallback.
        interaction.response.edit_message.assert_awaited_once()
        interaction.response.send_message.assert_not_awaited()

    def test_every_option_value_has_a_route(self) -> None:
        dropdown = SetupDropdown(MagicMock())
        for option in dropdown.options:
            with self.subTest(value=option.value):
                _set_values(dropdown, option.value)
                interaction = _mock_interaction()
                asyncio.run(dropdown.callback(interaction))
                interaction.response.edit_message.assert_awaited_once()
                interaction.response.send_message.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()

"""Config flow for Foll smart."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .const import CATEGORIES, CONF_CATEGORIES, DOMAIN


def _schema(default: list[str]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_CATEGORIES, default=default): SelectSelector(
                SelectSelectorConfig(options=CATEGORIES, multiple=True, translation_key=CONF_CATEGORIES)
            )
        }
    )


class FollSmartConfigFlow(ConfigFlow, domain=DOMAIN):
    """Single-instance setup; the user only picks categories (manifest: single_config_entry)."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input[CONF_CATEGORIES]:
                return self.async_create_entry(title="Foll smart Fulda", data=user_input)
            errors["base"] = "no_categories"
        return self.async_show_form(step_id="user", data_schema=_schema(CATEGORIES), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FollSmartOptionsFlow:
        return FollSmartOptionsFlow()


class FollSmartOptionsFlow(OptionsFlowWithReload):
    """Change the selected categories."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            if user_input[CONF_CATEGORIES]:
                return self.async_create_entry(data=user_input)
            errors["base"] = "no_categories"
        current = self.config_entry.options.get(
            CONF_CATEGORIES, self.config_entry.data.get(CONF_CATEGORIES, CATEGORIES)
        )
        return self.async_show_form(step_id="init", data_schema=_schema(current), errors=errors)

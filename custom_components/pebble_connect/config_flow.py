"""Confirm experimental name-based candidates or manually select an address."""

from __future__ import annotations

import math
from time import monotonic

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS

from .const import DOMAIN, RECENT_SECONDS
from .observation import is_pebble_candidate, normalize_address


class PebbleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """No entry is created without explicit user confirmation."""

    VERSION = 1

    def __init__(self) -> None:
        self._address: str | None = None

    def _seen_recently(self, address: str) -> bool:
        info = bluetooth.async_last_service_info(
            self.hass, address, connectable=False
        )
        if info is None or not math.isfinite(info.time):
            return False
        return 0 <= monotonic() - info.time <= RECENT_SECONDS

    async def async_step_bluetooth(
        self, discovery_info: bluetooth.BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Offer a discovery candidate, never assert identity from its name."""
        if not is_pebble_candidate(discovery_info.name):
            return self.async_abort(reason="not_candidate")
        try:
            self._address = normalize_address(discovery_info.address)
        except ValueError:
            return self.async_abort(reason="invalid_address")
        await self.async_set_unique_id(self._address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Require user confirmation before tracking an observed address."""
        if self._address is None:
            return self.async_abort(reason="invalid_address")
        errors = {}
        if user_input is not None:
            if self._seen_recently(self._address):
                return self._create_entry()
            errors["base"] = "not_seen"
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({}),
            errors=errors,
            description_placeholders={"address": self._address},
        )

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Allow explicit selection when the watch does not advertise its name."""
        errors = {}
        if user_input is not None:
            try:
                address = normalize_address(user_input[CONF_ADDRESS])
            except (KeyError, ValueError):
                errors[CONF_ADDRESS] = "invalid_address"
            else:
                if not self._seen_recently(address):
                    errors["base"] = "not_seen"
                else:
                    self._address = address
                    await self.async_set_unique_id(address)
                    self._abort_if_unique_id_configured()
                    return self._create_entry()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): str}),
            errors=errors,
        )

    def _create_entry(self) -> ConfigFlowResult:
        assert self._address is not None
        return self.async_create_entry(
            title=f"Pebble candidate {self._address[-5:]}",
            data={CONF_ADDRESS: self._address},
        )

"""Config flow: the add-on's address and token, checked with one hello/welcome; the welcome's DID is the unique id."""
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN
from homeassistant.helpers import config_validation as cv

from . import DOMAIN
from .relay_core import handshake


class MowerLocalBleConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_bluetooth(self, discovery_info) -> ConfigFlowResult:
        # shortcut: the advert's DID can not be split from the rest ("dreamebt-123-..."), so one discovery flow at most
        await self._async_handle_discovery_without_unique_id()
        return await self.async_step_user()

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            try:
                _, writer, did = await handshake(user_input[CONF_HOST], user_input[CONF_PORT], user_input[CONF_TOKEN])
                writer.close()
            except PermissionError:
                errors["base"] = "invalid_auth"
            except (OSError, TimeoutError, ValueError):
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(did)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=f"Dreame mower {did}", data={**user_input, "did": did})
        schema = vol.Schema({
            vol.Required(CONF_HOST, default="127.0.0.1"): str,
            vol.Required(CONF_PORT, default=19978): cv.port,
            vol.Required(CONF_TOKEN): str,
        })
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
                                    errors=errors)

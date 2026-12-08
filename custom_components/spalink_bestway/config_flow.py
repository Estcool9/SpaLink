import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import network
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector
from homeassistant.core import callback

from .const import (
    AUTH_ACCOUNT,
    AUTH_LEGACY,
    AUTH_LOCAL,
    CONF_LOCAL_IP,
    HYDROJET_PRO_PRODUCT_KEY,
    CONF_AUTH_METHOD,
    CONF_EMAIL,
    CONF_MAC,
    CONF_PASSWORD,
    CONF_PRODUCT_KEY,
    CONF_REGION,
    CONF_USE_LOCAL_LAN,
    CONF_CLOUD_FALLBACK,
    CONF_SCAN_INTERVAL,
    poll_interval,
    DOMAIN,
    supports_local_lan,
)
from .discovery import broadcast_targets, discover_devices, local_address, normalize_mac
from .local_api import BestwayLocalAPI, BestwayLocalError
from .spa_api import ACCOUNT_ENDPOINTS, BestwayAccountAPI, BestwayApiError, BestwayAuthError

_LOGGER = logging.getLogger(__name__)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 3

    def __init__(self):
        self._account = {}
        self._devices = []
        self._local_devices = []
        self._broadcasts = []

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(step_id="user", menu_options=["local", "account", "legacy"])

    def _duplicate_mac(self, mac):
        """Detect old account entries too, including differing MAC formatting."""
        return any(normalize_mac(entry.data.get(CONF_MAC) or entry.unique_id) == mac for entry in self._async_current_entries(include_ignore=False))

    async def _discover_local(self, host=None):
        self._broadcasts = broadcast_targets(await network.async_get_adapters(self.hass))
        return await self.hass.async_add_executor_job(
            lambda: discover_devices(self._broadcasts, host=host, product_key=HYDROJET_PRO_PRODUCT_KEY)
        )

    @staticmethod
    def _local_data(device):
        return {CONF_AUTH_METHOD: AUTH_LOCAL, CONF_MAC: device["mac"], CONF_PRODUCT_KEY: device["product_key"], CONF_LOCAL_IP: device["local_ip"], CONF_USE_LOCAL_LAN: True}

    async def _verify_local(self, device):
        if not supports_local_lan(device.get("product_key")):
            raise BestwayLocalError("Unsupported spa model")
        api = BestwayLocalAPI(self._local_data(device), broadcasts=self._broadcasts, require_identity=True)
        status = await api.get_status()
        if not isinstance(status, dict) or any(status.get(k) is None for k in ("power_state", "heater_state", "filter_state", "water_temperature", "temperature_setting")):
            raise BestwayLocalError("Incomplete spa status")

    async def async_step_local(self, user_input=None):
        errors = {}
        if user_input is not None:
            raw = str(user_input.get(CONF_LOCAL_IP, "")).strip()
            host = local_address(raw) if raw else None
            if raw and not host:
                errors[CONF_LOCAL_IP] = "invalid_local_ip"
            else:
                try:
                    self._local_devices = await self._discover_local(host)
                except (OSError, BestwayLocalError):
                    errors["base"] = "cannot_connect"
                else:
                    if self._local_devices:
                        return await self.async_step_local_device()
                    errors["base"] = "no_local_spas"
        return self.async_show_form(step_id="local", data_schema=vol.Schema({
            vol.Optional(CONF_LOCAL_IP, default=user_input.get(CONF_LOCAL_IP, "") if user_input else ""): str,
        }), errors=errors)

    async def async_step_local_device(self, user_input=None):
        errors = {}
        devices = {d["mac"]: d for d in self._local_devices}
        if not devices:
            return await self.async_step_local()
        if user_input is not None:
            device = devices.get(user_input.get(CONF_MAC))
            if device is None:
                errors["base"] = "no_local_spas"
            elif self._duplicate_mac(device["mac"]):
                return self.async_abort(reason="already_configured")
            else:
                try:
                    await self._verify_local(device)
                except (OSError, BestwayLocalError):
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(device["mac"])
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title=user_input["device_name"].strip() or "Hydrojet Pro", data=self._local_data(device))
        choices = {mac: f"Hydrojet Pro ({d['local_ip']}, …{mac[-4:].upper()})" for mac, d in devices.items()}
        first = next(iter(devices))
        return self.async_show_form(step_id="local_device", data_schema=vol.Schema({
            vol.Required(CONF_MAC, default=first): vol.In(choices),
            vol.Required("device_name", default=f"Hydrojet Pro-{first[-4:].upper()}"): str,
        }), errors=errors)

    async def async_step_reconfigure(self, user_input=None):
        """Convert the same spa to LAN-only or update its IP, preserving entry IDs."""
        entry = self._get_reconfigure_entry()
        already_local = entry.data.get(CONF_AUTH_METHOD) == AUTH_LOCAL
        expected = normalize_mac(entry.data.get(CONF_MAC))
        if not expected or not supports_local_lan(entry.data.get(CONF_PRODUCT_KEY)):
            return self.async_abort(reason="lan_unsupported")
        errors = {}
        if user_input is not None:
            raw = str(user_input.get(CONF_LOCAL_IP, "")).strip()
            host = local_address(raw) if raw else None
            if raw and not host:
                errors[CONF_LOCAL_IP] = "invalid_local_ip"
            elif not already_local and not user_input.get("confirm_local_only"):
                errors["base"] = "local_confirmation_required"
            else:
                try:
                    devices = await self._discover_local(host)
                    device = next((d for d in devices if d["mac"] == expected), None)
                    if device is None:
                        errors["base"] = "same_spa_not_found"
                    else:
                        await self._verify_local(device)
                except (OSError, BestwayLocalError):
                    errors["base"] = "cannot_connect"
                if not errors:
                    # Intentionally replace the old data, not merge: no cloud credentials remain.
                    options = {**entry.options, CONF_USE_LOCAL_LAN: True, CONF_CLOUD_FALLBACK: False}
                    if entry.unique_id:
                        await self.async_set_unique_id(entry.unique_id)
                        self._abort_if_unique_id_mismatch()
                    return self.async_update_reload_and_abort(entry, data=self._local_data(device), options=options)
        fields = {vol.Optional(CONF_LOCAL_IP, default=entry.data.get(CONF_LOCAL_IP, "")): str}
        if not already_local:
            fields[vol.Required("confirm_local_only", default=False)] = bool
        return self.async_show_form(step_id="reconfigure_local" if already_local else "reconfigure", data_schema=vol.Schema(fields), errors=errors)

    async def async_step_reconfigure_local(self, user_input=None):
        return await self.async_step_reconfigure(user_input)

    # ------------------------------------------------------------ account

    async def _login_and_list(self, account):
        """Return (devices, error_key)."""
        api = BestwayAccountAPI(async_get_clientsession(self.hass), account)
        try:
            await api.login()
            devices = await api.list_devices()
        except BestwayAuthError as err:
            _LOGGER.warning("Bestway login failed: %s", err)
            return [], "invalid_auth"
        except BestwayApiError as err:
            _LOGGER.warning("Bestway connection failed: %s", err)
            return [], "cannot_connect"
        except Exception:  # pylint: disable=broad-except
            _LOGGER.exception("Unexpected error during Bestway login")
            return [], "unknown"
        if not devices:
            # A wrong region logs in fine but returns no device
            return [], "no_devices"
        return devices, None

    async def async_step_account(self, user_input=None):
        errors = {}

        if user_input is not None:
            account = {
                CONF_EMAIL: user_input[CONF_EMAIL].strip(),
                CONF_PASSWORD: user_input[CONF_PASSWORD],
                CONF_REGION: user_input[CONF_REGION],
            }
            devices, error = await self._login_and_list(account)
            if error == "no_devices":
                # Accounts are often registered in another region than expected
                for region in ACCOUNT_ENDPOINTS:
                    if region == account[CONF_REGION]:
                        continue
                    other = {**account, CONF_REGION: region}
                    other_devices, other_error = await self._login_and_list(other)
                    if not other_error:
                        _LOGGER.info("Spa found in region %s instead of %s", region, account[CONF_REGION])
                        account, devices, error = other, other_devices, None
                        break
            if error:
                errors["base"] = error
            else:
                self._account = account
                self._devices = devices
                return await self.async_step_device()

        schema = vol.Schema({
            vol.Required(CONF_EMAIL): str,
            vol.Required(CONF_PASSWORD): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required(CONF_REGION, default="EU"): vol.In(list(ACCOUNT_ENDPOINTS)),
        })
        return self.async_show_form(step_id="account", data_schema=schema, errors=errors)

    async def async_step_device(self, user_input=None):
        by_mac = {d["mac"]: d for d in self._devices}

        if user_input is not None:
            device = by_mac[user_input[CONF_MAC]]
            mac = normalize_mac(device["mac"])
            if not mac:
                return self.async_abort(reason="invalid_device_identity")
            if self._duplicate_mac(mac):
                return self.async_abort(reason="already_configured")
            await self.async_set_unique_id(mac)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input["device_name"],
                data={
                    CONF_AUTH_METHOD: AUTH_ACCOUNT,
                    **self._account,
                    CONF_PRODUCT_KEY: device["product_key"],
                    CONF_MAC: mac,
                    CONF_USE_LOCAL_LAN: supports_local_lan(device["product_key"]),
                    "device_name": user_input["device_name"],
                },
            )

        choices = {
            mac: f"{d['name']} ({mac}{'' if d['online'] else ', offline'})"
            for mac, d in by_mac.items()
        }
        first = self._devices[0]
        schema = vol.Schema({
            vol.Required(CONF_MAC, default=first["mac"]): vol.In(choices),
            vol.Required("device_name", default=first["name"]): str,
        })
        return self.async_show_form(step_id="device", data_schema=schema)

    # ------------------------------------------------------------- reauth

    async def async_step_reauth(self, entry_data):
        if entry_data.get(CONF_AUTH_METHOD) == AUTH_LOCAL:
            return self.async_abort(reason="local_no_reauth")
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        entry = self._get_reauth_entry()

        if user_input is not None:
            account = {
                CONF_EMAIL: entry.data[CONF_EMAIL],
                CONF_PASSWORD: user_input[CONF_PASSWORD],
                CONF_REGION: entry.data[CONF_REGION],
            }
            devices, error = await self._login_and_list(account)
            if not error and not any(normalize_mac(device.get("mac")) is not None and normalize_mac(device.get("mac")) == normalize_mac(entry.data.get(CONF_MAC)) and str(device.get("product_key", "")).casefold() == str(entry.data.get(CONF_PRODUCT_KEY, "")).casefold() for device in devices):
                error = "spa_not_found"
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}),
            description_placeholders={"email": entry.data[CONF_EMAIL]},
            errors=errors,
        )

    # ------------------------------------------------------------- legacy

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return BestwaySpaOptionsFlow()

    async def async_step_legacy(self, user_input=None):
        errors = {}

        if user_input is not None:
            return self.async_create_entry(
                title=user_input["device_name"],
                data={CONF_AUTH_METHOD: AUTH_LEGACY, **user_input},
            )

        schema = vol.Schema({
            vol.Required("device_name"): str,
            vol.Required("visitor_id"): str,
            vol.Required("registration_id"): str,
            vol.Optional("device_id"): str,
            vol.Optional("product_id"): str,
            vol.Optional("push_type", default="fcm"): vol.In(["fcm", "apns"]),
            vol.Optional("client_id"): str,
            vol.Optional("api_host", default="smarthub-eu.bestwaycorp.com"): str,
            vol.Optional("location", default="GB"): str
        })

        return self.async_show_form(step_id="legacy", data_schema=schema, errors=errors)


class BestwaySpaOptionsFlow(config_entries.OptionsFlowWithReload):
    """Options flow to enable the experimental model-specific LAN backend."""

    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        local_only = entry.data.get(CONF_AUTH_METHOD) == AUTH_LOCAL
        supported = supports_local_lan(entry.data.get(CONF_PRODUCT_KEY)) and bool(entry.data.get(CONF_MAC))
        if user_input is not None:
            updated = {**entry.options, **user_input}
            if local_only:
                updated[CONF_USE_LOCAL_LAN] = True
                updated[CONF_CLOUD_FALLBACK] = False
            elif not supported:
                updated[CONF_USE_LOCAL_LAN] = False
            enabled = supported and updated.get(CONF_USE_LOCAL_LAN, entry.data.get(CONF_USE_LOCAL_LAN, False))
            updated[CONF_SCAN_INTERVAL] = poll_interval(updated, enabled)
            return self.async_create_entry(title="", data=updated)
        enabled = local_only or (supported and entry.options.get(CONF_USE_LOCAL_LAN, entry.data.get(CONF_USE_LOCAL_LAN, False)))
        fields = {}
        if supported and not local_only:
            fields[vol.Required(CONF_USE_LOCAL_LAN, default=enabled)] = bool
            fields[vol.Required(CONF_CLOUD_FALLBACK, default=entry.options.get(CONF_CLOUD_FALLBACK, True))] = bool
        fields[vol.Required(CONF_SCAN_INTERVAL, default=poll_interval(entry.options, enabled))] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=15 if supported else 30, max=120, step=5, mode=selector.NumberSelectorMode.BOX, unit_of_measurement="s")
        )
        return self.async_show_form(step_id="init", data_schema=vol.Schema(fields))

"""Prefer the validated LAN, recover automatically, never replay a write."""
import asyncio
import logging
import time
from .local_api import BestwayLocalError
from .spa_api import BestwayApiError, BestwayAuthError

_LOGGER = logging.getLogger(__name__)


class PreferredLanAPI:
    """LAN commands only; cloud shadow is an explicitly marked read-only fallback."""

    prefers_lan = True
    writes_are_local = True
    v01 = True

    def __init__(self, local, cloud, *, allow_cloud_fallback=True):
        self.local = local
        self.cloud = cloud
        self.allow_cloud_fallback = allow_cloud_fallback
        self._cloud_retry_at = 0.0
        self._active_local = False
        self._cloud_available = False
        self._lock = asyncio.Lock()
        self._reported_failure = False
        self.product_key = cloud.product_key

    @property
    def is_local(self):
        return self._active_local

    @property
    def control_available(self):
        return self._active_local

    @property
    def transport(self):
        if self._active_local:
            return "LAN (Gizwits)"
        if self._cloud_available:
            return "Cloud (LAN unavailable; read-only)"
        return "LAN unavailable"

    async def get_status(self):
        async with self._lock:
            try:
                status = await self.local.get_status()
            except (BestwayLocalError, OSError) as err:
                self._active_local = False
                if not self._reported_failure:
                    _LOGGER.warning("SpaLink LAN unavailable (%s); retrying LAN on next poll", type(err).__name__)
                    self._reported_failure = True
                if not self.allow_cloud_fallback or time.monotonic() < self._cloud_retry_at:
                    self._cloud_available = False
                    raise BestwayLocalError("LAN unavailable; cloud fallback disabled or cooling down") from err
                try:
                    status = await self.cloud.get_status()
                    self._cloud_available = True
                    self._cloud_retry_at = 0.0
                    return status
                except (BestwayApiError, BestwayAuthError, OSError) as cloud_err:
                    self._cloud_available = False
                    self._cloud_retry_at = time.monotonic() + 120
                    # Do not disable LAN recovery just because cloud auth failed.
                    raise BestwayLocalError("Both LAN and cloud status unavailable") from cloud_err
            self._active_local = True
            if self._reported_failure:
                _LOGGER.info("SpaLink recovered local LAN connection")
                self._reported_failure = False
            return status

    async def set_state(self, key, value):
        async with self._lock:
            if not self._active_local:
                raise BestwayLocalError("LAN unavailable; commands blocked during cloud fallback")
            # Never switch backend or retry after an uncertain command.
            try:
                result = await self.local.set_state(key, value)
                if not isinstance(result, dict):
                    self._active_local = False
                    self._cloud_available = False
                return result
            except (BestwayLocalError, OSError):
                self._active_local = False
                self._cloud_available = False
                raise

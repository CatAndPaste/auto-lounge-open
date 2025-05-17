from __future__ import annotations

import json

import aiohttp
import asyncio
import hashlib
import time
from typing import Any, Dict, Optional, List, Union

__all__ = [
    "VinformerClient",
    "VinformerError",
    "AuthenticationError",
    "APIRequestError",
]


class VinformerError(Exception):
    pass


class AuthenticationError(VinformerError):
    """Raised when authentication fails (e.g. payment required)"""


class APIRequestError(VinformerError):
    """Raised on HTTP errors or API responses with status == 'ERROR'"""


class VinformerClient:
    """
    Async Vinformer Client. Courtesy of Alskarie
    Built on top of aiohttp
    Automagically handles authentication, key generation and refreshes it transparently before it expires
    Thread-safe, no race conditions
    """

    BASE_URL = "https://api.vinformer.online/v8/"

    def __init__(
        self,
        partner_id: str,
        secret_key: str,
        service: str = "decoder",
        *,
        session: Optional[aiohttp.ClientSession] = None,
        precision_default: str = "super",
    ) -> None:
        self.partner_id = partner_id
        self.secret_key = secret_key
        self.service = service
        self._session: aiohttp.ClientSession = session or aiohttp.ClientSession()
        self._own_session: bool = session is None   # external or self-made
        self._key: Optional[str] = None
        self._best_before: float = 0.0
        self._key_lock = asyncio.Lock()
        self.precision_default = precision_default

    async def __aenter__(self) -> "VinformerClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    async def close(self) -> None:
        """Close underlying HTTP session if we created it."""
        if self._own_session and not self._session.closed:
            await self._session.close()

    async def _request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        async with self._session.get(self.BASE_URL, params=params) as resp:
            if resp.status != 200:
                raise APIRequestError(f"HTTP {resp.status}: {await resp.text()}")
            try:
                data: Dict[str, Any] = await resp.json(content_type=None)
            except Exception as exc:
                raise APIRequestError(f"Cannot parse JSON: {exc}") from exc
            return data

    async def _authenticate(self) -> None:
        """Obtains str4key and computes MD5-key"""
        params = {"id": self.partner_id, "auth": "", self.service: ""}
        data = await self._request(params)
        if data.get("status") != "OK":
            raise AuthenticationError(data.get("errors"))
        access = data["access"]
        raw_key = f"{access['str4key']}{self.secret_key}"
        self._key = hashlib.md5(raw_key.encode()).hexdigest()
        self._best_before = float(access["bestBefore"])  # unix ts

    async def _ensure_key(self) -> None:
        if self._key is None or time.time() >= self._best_before - 10:
            async with self._key_lock:
                if self._key is None or time.time() >= self._best_before - 10:
                    await self._authenticate()


    async def decode(
        self,
        vin: str,
        *,
        precision: Optional[str] = None,
        joint_report: bool = True,
        insur_report: Optional[str] = None,     # 'osago'
        **extra_params: Any,
    ) -> Dict[str, Any]:
        """
        Decodes VIN with desired precision (defaults to super)
        """
        await self._ensure_key()
        params: Dict[str, Any] = {"id": self.partner_id, "vin": vin, "key": self._key, self.service: "",
                                  "precision": precision or self.precision_default}
        if joint_report:
            params["jointReport"] = ""
        if insur_report:
            params["insurReport"] = insur_report
        params.update(extra_params)
        data = await self._request(params)
        if data.get("status") != "OK":
            raise APIRequestError(json.dumps(data, ensure_ascii=False, indent=2))
        return data

    async def get_dictionary(
            self,
            dictid: Optional[str] = None,
            *,
            lng: str = "ru",
    ) -> Dict[str, Any]:
        await self._ensure_key()
        params: Dict[str, Any] = {
            "id": self.partner_id,
            "key": self._key,
            "dictionary": "",
            "lng": lng,
        }
        if dictid is not None:
            params["dictid"] = dictid
        data = await self._request(params)
        if data.get("status") != "OK":
            raise APIRequestError(json.dumps(data, ensure_ascii=False, indent=2))
        return data

    async def get_dictionary_list(self) -> List[str]:
        """Return a list of available dictionary IDs"""
        await self._ensure_key()
        params = {"id": self.partner_id, "key": self._key, "dictionary": ""}
        data = await self._request(params)
        if data.get("status") != "OK":
            raise APIRequestError(json.dumps(data, ensure_ascii=False, indent=2))
        entries: List[Union[str, Dict[str, Any]]] = data.get("dictionary") or []
        result: List[str] = []
        for entry in entries:
            if isinstance(entry, str):
                result.append(entry)
            elif isinstance(entry, dict):
                key = entry.get("dictID") or entry.get("value")
                if key:
                    result.append(key)
        return result

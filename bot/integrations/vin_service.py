from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from contextlib import asynccontextmanager
from typing import Any, Callable, Awaitable, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from shared.models import VINRequest
from bot.integrations.vinformer import VinformerClient, APIRequestError
from bot.integrations.vinformer_parse import humanize_top_level


class VINServiceError(RuntimeError):
    pass


class VINDecodeError(VINServiceError):
    pass


class VINService:
    """
    High-level service, calls client, parses data
    decode VIN → (raw, humanized), cache, race-protected
    """

    def __init__(
        self,
        partner_id: str,
        secret_key: str,
        db_factory: async_sessionmaker[AsyncSession],
        *,
        precision_default: str = "super",
        client_factory: Callable[[], VinformerClient] | None = None,
    ) -> None:
        self._partner_id = partner_id
        self._secret_key = secret_key
        self._db_factory = db_factory
        self._precision_default = precision_default
        self._client_factory = client_factory or (
            lambda: VinformerClient(partner_id, secret_key, precision_default=precision_default)
        )

        self._client: VinformerClient | None = None
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def decode(
        self,
        vin: str,
        *,
        precision: str | None = None,
        force_refresh: bool = False,
        joint_report: bool = True,
        session: AsyncSession | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """
        vin 17 symbols str code -> (raw, humanized) reports
        Raises VINDecodeError, Returns (dict, dict)
        """
        vin = vin.upper()
        lock = self._locks[vin]

        async with lock:
            if not force_refresh:
                raw_json = await self._get_cached(vin, session)
                if raw_json:
                    raw: dict[str, Any] = json.loads(raw_json)
                    return raw, humanize_top_level(raw)
            async with self._ensure_client() as client:
                try:
                    raw = await client.decode(
                        vin,
                        precision=precision or self._precision_default,
                        joint_report=joint_report,
                    )
                except APIRequestError as exc:
                    raise VINDecodeError(str(exc)) from exc

            await self._save_cache(vin, raw, session)
            return raw, humanize_top_level(raw)

    async def _get_cached(
        self, vin: str, ext_session: AsyncSession | None = None
    ) -> str | None:
        async with self._ensure_session(ext_session) as db:
            stmt = select(VINRequest.response).where(VINRequest.vin == vin)
            return await db.scalar(stmt)

    async def _save_cache(
        self,
        vin: str,
        raw: dict[str, Any],
        ext_session: AsyncSession | None = None,
    ) -> None:
        async with self._ensure_session(ext_session) as db:
            db.add(VINRequest(vin=vin, response=json.dumps(raw, ensure_ascii=False)))
            await db.commit()

    @asynccontextmanager
    async def _ensure_client(self):
        if self._client is None:
            self._client = self._client_factory()
        try:
            yield self._client
        finally:
            pass

    @asynccontextmanager
    async def _ensure_session(self, ext_session: AsyncSession | None):
        if ext_session is not None:
            yield ext_session
            return
        async with self._db_factory() as s:
            yield s

    def _first(self, items: list[dict] | None) -> dict[str, Any] | None:
        return items[0] if items else None

    def extract_brand_model_year(self, raw: dict[str, Any]) -> Tuple[Optional[str], Optional[str], Optional[int]]:
        """
        raw response -> (brand, model, year)
        """
        brand: str | None = None
        model: str | None = None
        year: int | None = None

        data = (raw.get("jointReport") or {}).get("data")

        if not data:
            data = self._first(raw.get("reports")).get("data") if raw.get("reports") else None

        if data:
            brand = data.get("brand")
            model = data.get("model")
            year = data.get("modelYear") or data.get("startYear")

            # numeric
            if isinstance(year, str) and year.isdigit():
                year = int(year)
            elif not isinstance(year, int):
                year = None

        # fallback
        if not brand or not model:
            for entry in raw.get("brandsAndModels", []):
                if models := entry.get("models"):
                    m0 = models[0]
                    if not brand:
                        brand = entry.get("brandName")
                    if not model:
                        model = m0.get("name")
                    break

        return brand, model, year


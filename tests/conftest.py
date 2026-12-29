"""Fixtures of the WLED More-Info tests."""

from __future__ import annotations

from collections.abc import AsyncGenerator, Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_mock_service

from custom_components.wled_more_info.const import DOMAIN

MAC = "48e729941908"
HOST = "192.168.3.17"

FXDATA = ["", "!,!;!,!;!;01"]
STATE = {
    "on": True,
    "seg": [
        {"id": 0, "col": [[255, 0, 0], [0, 0, 255], [0, 0, 0]], "fx": 1, "pal": 2},
        {"id": 1, "col": [[0, 255, 0], [0, 0, 0], [0, 0, 0]], "fx": 0, "pal": 0},
    ],
}


def _device_answer(uri: str, method: str = "GET", data: Any = None, **kwargs: Any):
    if uri == "/json/info":
        return {"ver": "14.7.3"}
    if uri == "/json/eff":
        return ["Solid", "Blink"]
    if uri == "/json/fxdata":
        return FXDATA
    if uri == "/json/pal":
        return ["Default", "* Random Cycle", "Party"]
    if uri == "/json/palx":
        page = kwargs["params"]["page"]
        return {"m": 1, "p": {str(page): [[0, 255, 0, 0]]}}
    if uri == "/json/state":
        return STATE
    raise AssertionError(f"Unexpected request {uri}")


@pytest.fixture
def wled_client() -> AsyncMock:
    """The integration's own client of the device."""
    client = AsyncMock()
    client.request = AsyncMock(side_effect=_device_answer)
    return client


@pytest.fixture
def wled_class(wled_client: AsyncMock) -> Generator[MagicMock]:
    """The client library; tells which host is asked for."""
    with patch(
        "custom_components.wled_more_info.device.WLED", return_value=wled_client
    ) as wled_class:
        yield wled_class


@pytest.fixture
def update_entity(hass: HomeAssistant) -> list[ServiceCall]:
    """Calls of the `homeassistant.update_entity` action."""
    return async_mock_service(hass, "homeassistant", "update_entity")


@pytest.fixture
def wled_entry(hass: HomeAssistant, wled_class: MagicMock) -> MockConfigEntry:
    """A loaded WLED device with a main light and two segment lights.

    It has no `runtime_data`: that belongs to the WLED integration.
    """
    entry = MockConfigEntry(
        domain="wled",
        unique_id=MAC,
        data={"host": HOST},
        state=ConfigEntryState.LOADED,
    )
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("wled", MAC)},
        configuration_url=f"http://{HOST}",
        sw_version="14.7.3",
    )
    registry = er.async_get(hass)
    for unique_id, object_id in (
        (MAC, "wled_main"),
        (f"{MAC}_0", "wled"),
        (f"{MAC}_1", "wled_segment_1"),
    ):
        registry.async_get_or_create(
            "light",
            "wled",
            unique_id,
            suggested_object_id=object_id,
            config_entry=entry,
            device_id=device.id,
        )
    return entry


@pytest.fixture
async def extra_js(hass: HomeAssistant) -> AsyncGenerator[set[str]]:
    """URLs added to every page (stands in for the frontend until unloaded)."""
    urls: set[str] = set()
    with (
        patch(
            "custom_components.wled_more_info.add_extra_js_url",
            side_effect=lambda hass, url: urls.add(url),
        ),
        patch(
            "custom_components.wled_more_info.remove_extra_js_url",
            side_effect=lambda hass, url: urls.discard(url),
        ),
    ):
        yield urls
        for entry in hass.config_entries.async_entries(DOMAIN):
            await hass.config_entries.async_unload(entry.entry_id)


@pytest.fixture
async def integration(hass: HomeAssistant, extra_js: set[str]) -> MockConfigEntry:
    """WLED More-Info set up; frontend and WLED are stood in for."""
    hass.config.components.update({"frontend", "wled"})
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain=DOMAIN, title="WLED More-Info")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry

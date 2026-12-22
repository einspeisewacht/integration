"""Suggested sources for the setup form, besides those from Tarifwacht.

Nothing new to fill in: the feed-in meter comes from the grid export of the
energy dashboard, the rate from the fixed compensation set there for this
meter, the price sensor from EPEX Spot's market price (never its total price:
§ 51 EEG looks at the exchange price alone). A suggestion is only a preset:
the fields still take any value, and the usual checks run when the form is
sent.

Derived from tarifwacht/custom_components/tarifwacht/suggest.py (as of
b9c5a35), adapted: grid export (`stat_energy_to`) and its compensation instead
of the import and its price, only EPEX Spot's market price, no price sensor
from the energy dashboard, of another tariff or of the Einspeisewacht.
A bug there may be here too; tools/check_shared.py in the parent folder
reports changes to the original.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Iterable, Mapping
from typing import Any

from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .meter import UNIT_FACTORS

_LOGGER = logging.getLogger(__name__)

EPEX_SPOT = "epex_spot"
# EPEX Spot's unique ids are f"{source} {key}" (mampfes/ha_epex_spot 4.1.0,
# commit 2aad1eb: __init__.py L275; key in sensor.py L54).
EPEX_MARKET_KEY = "MarketPrice"
# Helpers that hold a rate set by hand; a sensor may change any time (direct
# marketing) and is no fixed rate.
RATE_HELPERS = ("input_number", "number")
# Highest rate the form takes (ct/kWh). Above it the dashboard's price was
# probably entered in cents.
MAX_RATE_CT = 100


def _grid_exports(prefs: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    """The grid exports in the energy dashboard's preferences, all in the
    older format's names.

    One grid source per connection with `stat_energy_to`, its price fields
    ending in `_export`; the older format with a `flow_to` list is migrated by
    Home Assistant when it loads the preferences (2026.3 and later) and only
    read to be safe.
    """
    found: list[Mapping[str, Any]] = []
    for source in (prefs or {}).get("energy_sources") or []:
        if source.get("type") != "grid":
            continue
        if "flow_to" in source:
            found.extend(source["flow_to"] or [])
        else:
            found.append(
                {
                    "stat_energy_to": source.get("stat_energy_to"),
                    "stat_compensation": source.get("stat_compensation"),
                    "entity_energy_price": source.get("entity_energy_price_export"),
                    "number_energy_price": source.get("number_energy_price_export"),
                }
            )
    return found


def grid_export_stats(prefs: Mapping[str, Any] | None) -> list[str]:
    """Statistic ids of the grid export in the energy dashboard's preferences."""
    stats = (export.get("stat_energy_to") for export in _grid_exports(prefs))
    return list(dict.fromkeys(stat for stat in stats if stat))


def grid_export_price(
    prefs: Mapping[str, Any] | None, meter: str
) -> tuple[float | None, str | None]:
    """The compensation the energy dashboard uses for this meter: (number,
    entity), at most one of them set.

    Only for the very meter: another one may be a second plant with its own
    rate. With a compensation statistic of its own the dashboard ignores the
    price fields (energy/sensor.py), so they may be outdated.
    """
    for export in _grid_exports(prefs):
        if export.get("stat_energy_to") != meter:
            continue
        if export.get("stat_compensation") is not None:
            return None, None
        if entity := export.get("entity_energy_price"):
            return None, entity
        return export.get("number_energy_price"), None
    return None, None


def rate_ct(value: Any, unit: str | None = None) -> float | None:
    """A price of the energy dashboard in ct/kWh, None if it cannot be a rate.

    Read as the dashboard does (energy/sensor.py): in the currency of Home
    Assistant (the caller checks that it is the euro), per the energy unit
    after the slash, per kWh without one.
    """
    try:
        price = float(value)
    except TypeError, ValueError:
        return None
    per = (unit or "").partition("/")[2]
    rate = round(price / UNIT_FACTORS.get(per, 1.0) * 100, 3)
    return rate if math.isfinite(rate) and 0 < rate <= MAX_RATE_CT else None


def epex_market_sensor(entries: Iterable[er.RegistryEntry]) -> str | None:
    """EPEX Spot's market price sensor; with several EPEX Spot entries the
    first by entity id."""
    matches = sorted(
        entry.entity_id
        for entry in entries
        if entry.platform == EPEX_SPOT
        and entry.domain == "sensor"
        and entry.disabled_by is None
        and entry.unique_id.endswith(f" {EPEX_MARKET_KEY}")
    )
    return matches[0] if matches else None


def suggested_price(hass: HomeAssistant) -> str | None:
    """EPEX Spot's market price sensor, if it is set up."""
    return epex_market_sensor(er.async_get(hass).entities.values())


async def _async_dashboard_prefs(hass: HomeAssistant) -> Mapping[str, Any] | None:
    """The preferences of the energy dashboard, None without one."""
    if "energy" not in hass.config.components:
        return None
    try:
        # Imported here: without the energy dashboard nothing is suggested,
        # and a change to its internals only loses the suggestion.
        from homeassistant.components.energy.data import async_get_manager

        return (await async_get_manager(hass)).data
    except Exception as err:  # a suggestion must never block the setup
        _LOGGER.debug("No suggestion from the energy dashboard: %s", err)
        return None


async def async_suggested_rate(hass: HomeAssistant, meter: str) -> float | None:
    """The fixed compensation (ct/kWh) set in the energy dashboard for this
    meter: a number, or a helper holding one, taken over once with its current
    value."""
    if hass.config.currency != "EUR":
        return None
    number, entity = grid_export_price(await _async_dashboard_prefs(hass), meter)
    if entity is None:
        return rate_ct(number)
    state = hass.states.get(entity)
    if state is None or state.domain not in RATE_HELPERS:
        return None
    return rate_ct(state.state, state.attributes.get(ATTR_UNIT_OF_MEASUREMENT))


async def async_suggested_meter(hass: HomeAssistant, in_use: set[str]) -> str | None:
    """The grid export meter of the energy dashboard, if it is a sensor that
    no Einspeisewacht entry reads yet."""
    for stat in grid_export_stats(await _async_dashboard_prefs(hass)):
        if (
            stat.startswith("sensor.")
            and stat not in in_use
            and hass.states.get(stat) is not None
        ):
            return stat
    return None

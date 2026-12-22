"""Suggestions for the setup steps besides Tarifwacht (no Home Assistant)."""

from __future__ import annotations

from types import SimpleNamespace

from custom_components.einspeisewacht.suggest import (
    epex_market_sensor,
    grid_export_price,
    grid_export_stats,
    rate_ct,
)


def entity(entity_id: str, unique_id: str, platform: str = "epex_spot", **extra):
    return SimpleNamespace(
        entity_id=entity_id,
        unique_id=unique_id,
        platform=platform,
        domain=entity_id.split(".")[0],
        disabled_by=extra.get("disabled_by"),
    )


def test_epex_market_price_only() -> None:
    entries = [
        entity(
            "sensor.epex_spot_data_total_price", "epex_spot SMARD.de DE-LU Total Price"
        ),
        entity(
            "sensor.epex_spot_data_average_price",
            "epex_spot SMARD.de DE-LU Average Price",
        ),
        entity(
            "sensor.epex_spot_data_market_price", "epex_spot SMARD.de DE-LU MarketPrice"
        ),
    ]
    assert epex_market_sensor(entries) == "sensor.epex_spot_data_market_price"
    assert epex_market_sensor(entries[:2]) is None


def test_epex_only_its_own_enabled_sensors() -> None:
    entries = [
        entity("sensor.other", "x MarketPrice", platform="other"),
        entity("sensor.epex_off", "epex_spot A MarketPrice", disabled_by="user"),
    ]
    assert epex_market_sensor(entries) is None
    two = [
        entity("sensor.epex_b", "epex_spot B MarketPrice"),
        entity("sensor.epex_a", "epex_spot A MarketPrice"),
    ]
    assert epex_market_sensor(two) == "sensor.epex_a"


def test_grid_export_unified_format() -> None:
    prefs = {
        "energy_sources": [
            {"type": "solar", "stat_energy_from": "sensor.pv"},
            {
                "type": "grid",
                "stat_energy_from": "sensor.import",
                "stat_energy_to": "sensor.export_a",
            },
            {
                "type": "grid",
                "stat_energy_from": "sensor.import_b",
                "stat_energy_to": None,
            },
            {"type": "grid", "stat_energy_to": "sensor.export_b"},
        ]
    }
    assert grid_export_stats(prefs) == ["sensor.export_a", "sensor.export_b"]


def test_grid_export_legacy_format() -> None:
    prefs = {
        "energy_sources": [
            {
                "type": "grid",
                "flow_from": [{"stat_energy_from": "sensor.import"}],
                "flow_to": [
                    {"stat_energy_to": "sensor.export"},
                    {"stat_energy_to": "sensor.export"},
                ],
            }
        ]
    }
    assert grid_export_stats(prefs) == ["sensor.export"]


def test_grid_export_without_preferences() -> None:
    assert grid_export_stats(None) == []
    assert (
        grid_export_stats({"energy_sources": [{"type": "grid", "flow_to": None}]}) == []
    )


def test_grid_export_price_of_the_very_meter() -> None:
    prefs = {
        "energy_sources": [
            {
                "type": "grid",
                "stat_energy_from": "sensor.import",
                "stat_energy_to": "sensor.a",
                "stat_cost": "sensor.cost",
                "stat_compensation": None,
                "number_energy_price": 0.31,
                "entity_energy_price_export": None,
                "number_energy_price_export": 0.0794,
            },
            {
                "type": "grid",
                "stat_energy_to": "sensor.b",
                "entity_energy_price_export": "input_number.rate",
            },
            # Only the import has a price.
            {
                "type": "grid",
                "stat_energy_to": "sensor.c",
                "number_energy_price": 0.31,
            },
            {
                "type": "grid",
                "stat_energy_to": "sensor.d",
                "stat_compensation": "sensor.compensation",
                "number_energy_price_export": 0.08,
            },
        ]
    }
    assert grid_export_price(prefs, "sensor.a") == (0.0794, None)
    assert grid_export_price(prefs, "sensor.b") == (None, "input_number.rate")
    assert grid_export_price(prefs, "sensor.c") == (None, None)
    # A compensation statistic of its own: the dashboard ignores the price.
    assert grid_export_price(prefs, "sensor.d") == (None, None)
    assert grid_export_price(prefs, "sensor.other") == (None, None)
    assert grid_export_price(None, "sensor.a") == (None, None)


def test_grid_export_price_legacy_format() -> None:
    source = {
        "type": "grid",
        "flow_from": [{"stat_energy_from": "sensor.in", "number_energy_price": 0.3}],
        "flow_to": [{"stat_energy_to": "sensor.out", "number_energy_price": 0.0794}],
    }
    prefs = {"energy_sources": [source]}
    assert grid_export_price(prefs, "sensor.out") == (0.0794, None)


def test_rate_in_cents() -> None:
    assert rate_ct(0.0794) == 7.94
    assert rate_ct("0.0794", "EUR/kWh") == 7.94
    # As in the energy dashboard: without a slash per kWh.
    assert rate_ct("0.0794", "€") == 7.94
    assert rate_ct("79.4", "EUR/MWh") == 7.94


def test_no_rate_from_an_implausible_value() -> None:
    # 7.94 was meant in cents: 794 ct/kWh is no rate to suggest.
    for value in (None, "unavailable", "unknown", "nan", "inf", 0, -0.1, 7.94):
        assert rate_ct(value) is None

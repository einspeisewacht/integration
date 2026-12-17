"""Would the switch to the quarter-hour rule (§ 102 EEG 2027) have paid off?"""

from __future__ import annotations

from datetime import date

import pytest

from custom_components.einspeisewacht.const import BERLIN
from custom_components.einspeisewacht.regime import Regime
from custom_components.einspeisewacht.report import build_report
from custom_components.einspeisewacht.rules import NegativeQuarterHour
from custom_components.einspeisewacht.switch_102 import (
    break_even_percent,
    earliest_effect,
    eligible,
    summary,
)
from tests.test_report import DAY_END, DAY_START, counter, hours

RATE_CT = 7.94


def hypothetical(kwh: float = 1.0) -> dict:
    """25.10.2026 (25 hours, 6 negative quarter hours) booked with § 51."""
    return build_report(
        hours(DAY_START, DAY_END, kwh),
        DAY_START,
        DAY_END,
        counter(),
        NegativeQuarterHour(),
        RATE_CT / 100,
        BERLIN,
    )


def test_only_plants_negative_prices_never_cut_are_eligible() -> None:
    assert eligible(Regime.NOT_AFFECTED, Regime.NOT_AFFECTED)
    # "Never" override on an old plant: still nothing cut, still eligible.
    assert eligible(Regime.NOT_AFFECTED, Regime.MANUAL_NEVER)
    # The grid operator already applies the quarter-hour rule.
    assert not eligible(Regime.NOT_AFFECTED, Regime.MANUAL_FROM_DATE)
    for regime in (
        Regime.QUARTER_HOUR,
        Regime.WAITING_SMART_METER,
        Regime.BELOW_2_KW,
        Regime.BLOCK_2023,
        Regime.BLOCK_2021,
        Regime.BLOCK_2016,
    ):
        assert not eligible(regime, regime)


def test_break_even_share_follows_the_rate() -> None:
    # bonus x (1 - s) = rate x s  ->  s = 0.6 / (rate + 0.6)
    assert break_even_percent(7.94) == pytest.approx(7.0)
    assert break_even_percent(12.0) == pytest.approx(4.8)
    assert break_even_percent(25.0) == pytest.approx(2.3)


def test_earliest_effect_is_the_year_after_the_smart_meter() -> None:
    assert earliest_effect(date(2026, 3, 10)) == date(2027, 1, 1)
    assert earliest_effect(date(2026, 12, 31)) == date(2027, 1, 1)
    assert earliest_effect(None) is None


def test_balance_of_a_day_with_negative_prices() -> None:
    result = summary(hypothetical(), RATE_CT, date(2025, 7, 31))
    # 6 negative quarter hours x 0.25 kWh lost, 23.5 kWh with the bonus.
    assert result["energy_in_negative_quarter_hours_kwh"] == pytest.approx(1.5)
    assert result["revenue_lost_eur"] == pytest.approx(round(1.5 * 0.0794, 2))
    assert result["bonus_eur"] == pytest.approx(round(23.5 * 0.006, 2))
    assert result["balance_eur"] == pytest.approx(round(23.5 * 0.006 - 1.5 * 0.0794, 2))
    assert result["share_in_negative_quarter_hours_percent"] == pytest.approx(6.0)
    assert result["break_even_share_percent"] == pytest.approx(7.0)
    # 6.0 % < 7.0 %: on this day the switch would just have paid off.
    assert result["pays_off"] is True
    assert result["negative_quarter_hours"] == 6
    assert result["extension_days"] == pytest.approx(0.1)  # 6 / 96
    assert result["earliest_effect"] == "2026-01-01"
    assert "needs_smart_meter" not in result["notes"]
    assert {"needs_state_aid_approval", "irrevocable", "extension_interpretation"} <= (
        set(result["notes"])
    )
    assert [m["month"] for m in result["months"]] == ["2026-10"]
    assert result["months"][0]["balance_eur"] == pytest.approx(result["balance_eur"])


def test_higher_rate_turns_the_same_day_into_a_loss() -> None:
    result = summary(hypothetical(), 25.0, None)
    assert result["balance_eur"] == pytest.approx(round(23.5 * 0.006 - 1.5 * 0.25, 2))
    assert result["pays_off"] is False
    assert result["earliest_effect"] is None
    assert "needs_smart_meter" in result["notes"]


def test_no_feed_in_gives_no_share() -> None:
    result = summary(hypothetical(0.0), RATE_CT, None)
    assert result["share_in_negative_quarter_hours_percent"] is None
    assert result["balance_eur"] == 0
    assert result["pays_off"] is False
    # Negative quarter hours count without feed-in too (§ 51a Abs. 1).
    assert result["negative_quarter_hours"] == 6

"""Would switching to the quarter-hour rule (§ 102 EEG 2027) have paid off?

§ 102 EEG 2027 (Gesetzesbeschluss, BR-Drs. 735/26, p. 61): for plants whose
value does not drop (or only after consecutive hours) while the spot price is
negative, §§ 51 and 51a apply once the operator declares so in text form to
the grid operator. Effective at the earliest at the end of the calendar year
in which the plant gets a smart metering system; afterwards the value rises
by 0.6 ct/kWh; the declaration cannot be revoked. § 104 Abs. 1: only after the
European Commission's state aid approval. Same rule as § 100 Abs. 47 EEG 2023,
which never became applicable (§ 101 Abs. 1).

The comparison uses the plant's own feed-in for a past period, booked once
with the quarter-hour rule (`report.build_report` with `NegativeQuarterHour`):

- lost: feed-in during negative quarter hours x rate (paid today, nothing after);
- bonus: the remaining feed-in x 0.6 ct;
- the switch pays off when bonus > lost, i.e. when the share of feed-in in
  negative quarter hours stays below 0.6 / (rate + 0.6).

The extension of § 51a is not valued in euros: for solar plants commissioned
before 25 February 2025, § 100 Abs. 46 Satz 2 EEG 2023 (still applicable to
them, § 100 Abs. 1 EEG 2027) excludes § 51a Abs. 2, so the period would only
grow by the negative quarter hours as time, appended in January after the
regular end (docs/ENTWICKLUNG.md, "Wechsel nach § 102"). It is reported as
days, marked as an interpretation.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any

from .regime import Regime

BONUS_CT = 0.6  # § 102 Satz 3
QUARTER_HOURS_PER_DAY = 96


def eligible(automatic: Regime, booked: Regime) -> bool:
    """Whether § 102 applies: negative prices never cut the plant's value today.

    `automatic` is the regime derived from commissioning date and size,
    `booked` the one in use (a manual override if set). An override "from a
    date" means the grid operator already applies the quarter-hour rule, so
    there is nothing to switch to. The hour-block regimes would qualify too
    ("erst nach Ablauf aufeinanderfolgender Stunden"), but Einspeisewacht
    books neither them nor direct marketing (docs/ENTWICKLUNG.md), so they
    are left out.
    """
    return automatic is Regime.NOT_AFFECTED and booked is not Regime.MANUAL_FROM_DATE


def earliest_effect(smart_meter_installed: date | None) -> date | None:
    """First day the declaration can take effect (§ 102 Satz 2); None without
    a smart meter."""
    if smart_meter_installed is None:
        return None
    return date(smart_meter_installed.year + 1, 1, 1)


def _balance(paid_kwh: float, unpaid_kwh: float, rate_ct: float) -> dict[str, Any]:
    lost = unpaid_kwh * rate_ct / 100
    bonus = paid_kwh * BONUS_CT / 100
    total = paid_kwh + unpaid_kwh
    return {
        "energy_in_negative_quarter_hours_kwh": round(unpaid_kwh, 3),
        "share_in_negative_quarter_hours_percent": (
            round(100 * unpaid_kwh / total, 1) if total > 0 else None
        ),
        "revenue_lost_eur": round(lost, 2),
        "bonus_eur": round(bonus, 2),
        "balance_eur": round(bonus - lost, 2),
    }


def break_even_percent(rate_ct: float) -> float:
    """Largest share of feed-in in negative quarter hours at which the switch
    still pays off: bonus x (1 - s) = rate x s."""
    return round(100 * BONUS_CT / (rate_ct + BONUS_CT), 1)


def summary(
    hypothetical: Mapping[str, Any],
    rate_ct: float,
    smart_meter_installed: date | None,
) -> dict[str, Any]:
    """The `switch_102` block of a report.

    `hypothetical` is `build_report` for the same period, booked with the
    quarter-hour rule; `rate_ct` the plant's rate in ct/kWh.
    """
    total = _balance(
        hypothetical["energy_paid_kwh"], hypothetical["energy_unpaid_kwh"], rate_ct
    )
    negative = int(hypothetical["negative_quarter_hours"])
    effect = earliest_effect(smart_meter_installed)
    return {
        "pays_off": total["balance_eur"] > 0,
        "break_even_share_percent": break_even_percent(rate_ct),
        **total,
        "negative_quarter_hours": negative,
        # § 51a Abs. 1 only (interpretation, see module docstring).
        "extension_days": round(negative / QUARTER_HOURS_PER_DAY, 1),
        "earliest_effect": effect.isoformat() if effect else None,
        "months": [
            {
                "month": month["month"],
                **_balance(
                    month["energy_paid_kwh"], month["energy_unpaid_kwh"], rate_ct
                ),
            }
            for month in hypothetical["months"]
        ],
        "notes": [
            "needs_state_aid_approval",
            "irrevocable",
            "extension_interpretation",
            *(() if effect else ("needs_smart_meter",)),
        ],
    }

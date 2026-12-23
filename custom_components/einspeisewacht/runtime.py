"""Home Assistant side of one plant: listens to meter and price, stores state."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine, Mapping
from datetime import date, datetime, timedelta
from typing import Any

import aiohttp
from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfEnergy,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
    async_track_utc_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import switch_102
from .const import (
    BERLIN,
    CONF_BACKFILL,
    CONF_COMMISSIONED,
    CONF_FEED_IN_TYPE,
    CONF_METER,
    CONF_METER_PREVIOUS,
    CONF_NAME,
    CONF_OVERRIDE,
    CONF_OVERRIDE_DATE,
    CONF_POWER,
    CONF_PRICE,
    CONF_RATE_MODE,
    CONF_RATES,
    CONF_SMART_METER,
    CONF_SMART_METER_DATE,
    DOMAIN,
    FEED_IN_FULL,
    OVERRIDE_FROM_DATE,
    OVERRIDE_NEVER,
    RATE_TIERED,
    USER_AGENT,
)
from .engine import Engine
from .entity import own_entities
from .ledger import FeedInValuation
from .meter import MeterTracker, to_kwh
from .prices import ParsedPrices, is_price_forecast, parse_interval_prices
from .regime import Derived, Plant, derive, local_midnight, manual, rule_for
from .report import build_report, implausible_summary, plausible_hours
from .rules import NegativeQuarterHour
from .smard import INDEX_URL, parse_index, parse_week, week_url, weeks_covering
from .solar import daylight_weight
from .tariff import blended_rate
from .timeslots import slot_start

_LOGGER = logging.getLogger(__name__)

STORAGE_VERSION = 1
# The live state (meter, bookings) is small and written at most this often, and
# on unload. After a crash the next meter reading books what is missing.
LIVE_SAVE_INTERVAL = timedelta(minutes=10)
# Entities (and so the recorder) follow meter readings at most this often;
# quarter-hour ticks, prices and actions update them at once. Home Assistant
# writes a recorder row for every changed state: a meter read every few
# seconds while feeding in gave a row per reading and sensor.
NOTIFY_INTERVAL = timedelta(minutes=5)
# Newly recorded negative quarter hours are written soon (they are rare).
NEGATIVES_SAVE_DELAY = 10
# A failed SMARD.de download is tried again this often (and at every start).
SMARD_RETRY_INTERVAL = timedelta(hours=24)
# Raise a repair issue once the running quarter hour has had no price this long.
PRICE_MISSING_ISSUE_AFTER = timedelta(hours=1)
# Raise a repair issue once the meter entity has been gone this long (removed,
# or renamed while the entry was not loaded). The grace covers a start of Home
# Assistant, when the meter's integration may set up after this one.
METER_MISSING_ISSUE_AFTER = timedelta(minutes=10)
# With the SMARD option: fetch prices the sensor left open once a quarter hour
# has waited this long, at most once per interval (index + one or two weeks).
SMARD_FILL_AFTER = timedelta(hours=1)
SMARD_FILL_INTERVAL = timedelta(hours=1)

# Price sensors without a forecast attribute: the state is the current price.
# Only its sign matters for the rule, so the unit is not converted.
FORECAST_ATTRIBUTE = "data"

# The meter's hourly statistics are read from this long before a period, so
# the plausibility check knows the row before its first hour.
METER_CONTEXT = timedelta(days=1)
# Rates differing by less than this are the same (float noise, ct/kWh).
RATE_EPSILON = 1e-9

# SMARD.de: one request per week of history; be gentle with the website.
SMARD_PAUSE = 0.5
SMARD_TIMEOUT = aiohttp.ClientTimeout(total=30)
# Repair issues of an entry (translation keys; the card names them).
ISSUES = (
    "smard_failed",
    "price_missing",
    "meter_unit",
    "meter_missing",
    "rule_changed",
    "own_entity",
    "statistics_outdated",
)


def plant_from_config(config: Mapping[str, Any]) -> Plant:
    smart_meter = config.get(CONF_SMART_METER) and config.get(CONF_SMART_METER_DATE)
    return Plant(
        commissioned=date.fromisoformat(config[CONF_COMMISSIONED]),
        power_kw=float(config[CONF_POWER]),
        smart_meter_installed=date.fromisoformat(smart_meter) if smart_meter else None,
    )


def derived_from_config(config: Mapping[str, Any]) -> Derived:
    """The derived regime, or the manual override."""
    override = config.get(CONF_OVERRIDE)
    if override == OVERRIDE_NEVER:
        return manual(None)
    if override == OVERRIDE_FROM_DATE and config.get(CONF_OVERRIDE_DATE):
        return manual(date.fromisoformat(config[CONF_OVERRIDE_DATE]))
    return derive(plant_from_config(config))


def rate_from_config(config: Mapping[str, Any]) -> float:
    """Remuneration in ct/kWh: the single rate, or blended over capacity bands."""
    rates = [float(r) for r in config[CONF_RATES]]
    if config.get(CONF_RATE_MODE) != RATE_TIERED:
        return rates[0]
    return blended_rate(
        float(config[CONF_POWER]),
        rates,
        config.get(CONF_FEED_IN_TYPE) == FEED_IN_FULL,
    )


def parse_price_state(state: State, now: datetime | None = None) -> ParsedPrices | None:
    """Prices from a price sensor: forecast attribute, else the current state.

    Without a forecast the state is the price of the running quarter hour
    (`now`, else the moment it last changed). It is read again at every
    quarter hour, so a value held for an hour covers all four of them.
    The same goes for a forecast in the known format that yields no price at
    all (e.g. times nobody can read). A list in another format stays without
    prices: what the state of such a sensor means is unknown.
    """
    forecast = state.attributes.get(FORECAST_ATTRIBUTE)
    if isinstance(forecast, list) and forecast:
        parsed = parse_interval_prices(forecast)
        if parsed.prices or not is_price_forecast(forecast):
            return parsed
    try:
        price = float(state.state)
    except ValueError:
        return None
    return ParsedPrices(prices={slot_start(now or state.last_updated): price})


class PlantRuntime:
    """Feeds the engine and notifies entities."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, config: Mapping[str, Any]
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self.name: str = config[CONF_NAME]
        self.meter_entity: str = config[CONF_METER]
        self.price_entity: str = config[CONF_PRICE]
        # Sensors of Einspeisewacht itself (an entry from before the form
        # refused them) are not read: a repair issue until reconfigured.
        self.own_entities = own_entities(hass, (self.meter_entity, self.price_entity))
        self.commissioned = date.fromisoformat(config[CONF_COMMISSIONED])
        self.backfill_enabled = bool(config.get(CONF_BACKFILL))
        self.derived = derived_from_config(config)
        self.plant = plant_from_config(config)
        self.rate_ct = rate_from_config(config)
        self.engine = Engine(
            meter=MeterTracker(
                max_power_kw=float(config[CONF_POWER]),
                source=self.meter_entity,
                aliases=tuple(config.get(CONF_METER_PREVIOUS) or ()),
            ),
            valuation=FeedInValuation(
                rate=self.rate_ct / 100,
                rule=rule_for(self.derived),
                shadow_rule=NegativeQuarterHour(),
            ),
            since=local_midnight(self.commissioned),
            weight=daylight_weight(hass.config.latitude, hass.config.longitude),
        )
        # The rate (ct/kWh) the money sensors' long-term statistics were
        # recorded with; a corrected rate leaves them behind until they are
        # recalculated (repair issue "statistics_outdated").
        self.statistics_rate = self.rate_ct
        self.unknown_unit: str | None = None
        self.backfill_error: str | None = None
        self.backfill_missing: int | None = None
        self.smard_filled = 0
        self.smard_fill_error: str | None = None
        self._last_fill_attempt: datetime | None = None
        self._fill_task: asyncio.Task[None] | None = None
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}"
        )
        self._history: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}.history"
        )
        self._live_dirty = False
        self._saved_history = 0
        self._saved_negatives = 0
        self._price_missing_since: datetime | None = None
        self._meter_missing_since: datetime | None = None
        self._backfill_running = False
        # Background work (SMARD.de backfill and price fill); cancelled on stop,
        # so it never writes after the next runtime has taken over the files.
        self._tasks: set[asyncio.Task[None]] = set()
        self._stopped = False
        self._listeners: list[Callable[[], None]] = []
        self._last_notify: datetime | None = None
        self._notify_later: CALLBACK_TYPE | None = None
        self._unsubscribe: list[CALLBACK_TYPE] = []

    async def async_start(self) -> None:
        """Restore the stored state, read current values, start listening."""
        if live := await self._store.async_load():
            self.engine.restore(live, await self._history.async_load())
            # Missing in stores before 0.1.9: taken as the current rate.
            self.statistics_rate = live.get("statistics_rate", self.rate_ct)
            change = self.engine.rule_change
            if change is not None and change != live.get("rule_change"):
                _LOGGER.warning(
                    "%s: the changed rule judges %s negative quarter hours since setup "
                    "differently; the energy totals keep the previous rule for them "
                    "(the report action recalculates any period)",
                    self.name,
                    change["quarter_hours"],
                )
                # A new change shows again even if an earlier one was ignored.
                ir.async_delete_issue(self.hass, DOMAIN, self._issue("rule_changed"))
        self._update_rule_issue()
        self._update_own_issue()
        self._update_statistics_issue()
        now = dt_util.utcnow()
        if not self.price_own and (state := self.hass.states.get(self.price_entity)):
            self._handle_price(state, now)
        if not self.meter_own and (state := self.hass.states.get(self.meter_entity)):
            self._handle_meter(state, now)
        self.engine.tick(now)
        sources = [
            e
            for e in (self.meter_entity, self.price_entity)
            if e not in self.own_entities
        ]
        self._unsubscribe = [
            async_track_state_change_event(self.hass, sources, self._on_state_change),
            async_track_utc_time_change(
                self.hass, self._on_tick, minute=[0, 15, 30, 45], second=1
            ),
            async_track_time_interval(self.hass, self._async_save, LIVE_SAVE_INTERVAL),
            async_track_time_interval(
                self.hass, self._retry_backfill, SMARD_RETRY_INTERVAL
            ),
        ]

    @callback
    def start_backfill(self) -> None:
        """Opt-in history from SMARD.de in the background; never delays setup."""
        self._background(self.async_backfill(), "backfill")

    def _background(
        self, work: Coroutine[Any, Any, None], name: str
    ) -> asyncio.Task[None] | None:
        """Run `work` in the background until it is done or the runtime stops;
        nothing once stopped (a setup still running when Home Assistant stops)."""
        if self._stopped:
            work.close()
            return None
        task = self.hass.async_create_background_task(
            work, f"{DOMAIN} {name} {self.entry_id}"
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def async_stop(self) -> None:
        """Stop listening and background work, then write the state."""
        self._stopped = True
        for unsubscribe in self._unsubscribe:
            unsubscribe()
        self._unsubscribe = []
        if self._notify_later is not None:
            self._notify_later()
            self._notify_later = None
        if tasks := [task for task in self._tasks if not task.done()]:
            for task in tasks:
                task.cancel()
            await asyncio.wait(tasks)
        self._fill_task = None
        await self._store.async_save(self._live_dict())
        await self._history.async_save(self.engine.as_history_dict())

    async def async_remove(self) -> None:
        await self._store.async_remove()
        await self._history.async_remove()
        for key in ISSUES:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue(key))

    def _issue(self, key: str) -> str:
        return f"{key}_{self.entry_id}"

    def active_issues(self) -> list[str]:
        """Keys of the open repair issues of this entry (not ignored)."""
        registry = ir.async_get(self.hass)
        active = []
        for key in ISSUES:
            issue = registry.async_get_issue(DOMAIN, self._issue(key))
            if issue is not None and issue.active and issue.dismissed_version is None:
                active.append(key)
        return active

    @property
    def meter_own(self) -> bool:
        return self.meter_entity in self.own_entities

    @property
    def price_own(self) -> bool:
        return self.price_entity in self.own_entities

    def _update_own_issue(self) -> None:
        """Say while a source is a sensor of Einspeisewacht itself (not read)."""
        issue_id = self._issue("own_entity")
        if not self.own_entities:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        _LOGGER.warning(
            "%s: %s belong to Einspeisewacht itself and are not read; "
            "please reconfigure",
            self.name,
            ", ".join(self.own_entities),
        )
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="own_entity",
            translation_placeholders={
                "name": self.name,
                "entities": ", ".join(self.own_entities),
            },
        )

    def _update_rule_issue(self) -> None:
        """Say while the totals hold quarter hours booked under an earlier rule.

        Created at every start while it applies (an ignored issue stays
        ignored), deleted once nothing booked differs (e.g. changed back).
        """
        issue_id = self._issue("rule_changed")
        change = self.engine.rule_change
        if change is None:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        until = change.get("until")
        day = datetime.fromisoformat(until).astimezone(BERLIN).date() if until else None
        if day is None:
            date_text = "–"
        elif self.hass.config.language.startswith("de"):
            date_text = day.strftime("%d.%m.%Y")
        else:
            date_text = day.isoformat()
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="rule_changed",
            translation_placeholders={
                "name": self.name,
                "date": date_text,
                "count": str(change["quarter_hours"]),
            },
        )

    def _live_dict(self) -> dict[str, Any]:
        return {**self.engine.as_live_dict(), "statistics_rate": self.statistics_rate}

    @property
    def statistics_outdated(self) -> bool:
        """Whether the money statistics were recorded with another rate."""
        return abs(self.statistics_rate - self.rate_ct) > RATE_EPSILON

    def _update_statistics_issue(self) -> None:
        """Say while the money statistics of past hours keep an earlier rate.

        Revenue and lost revenue are energy times the current rate: a
        corrected rate gives the sensors new totals at once, but the
        long-term statistics only see the change in the hour of the
        correction. Gone after "Recalculate statistics" or when the rate is
        changed back.
        """
        issue_id = self._issue("statistics_outdated")
        if not self.statistics_outdated:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            return
        german = self.hass.config.language.startswith("de")

        def rate(value: float) -> str:
            text = f"{value:.4g}"
            return text.replace(".", ",") if german else text

        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="statistics_outdated",
            translation_placeholders={
                "name": self.name,
                "old": rate(self.statistics_rate),
                "new": rate(self.rate_ct),
            },
        )

    @callback
    def statistics_recalculated(self) -> None:
        """The money statistics follow the current rate again."""
        self.statistics_rate = self.rate_ct
        self._update_statistics_issue()
        self._changed()

    async def _async_save(self, now: datetime | None = None) -> None:
        """Write what changed: the live state, and the history if it changed."""
        if self._live_dirty:
            self._live_dirty = False
            await self._store.async_save(self._live_dict())
        if self.engine.history_version != self._saved_history:
            self._saved_history = self.engine.history_version
            await self._history.async_save(self.engine.as_history_dict())

    @callback
    def _retry_backfill(self, now: datetime | None = None) -> None:
        self.start_backfill()

    @property
    def issue_id(self) -> str:
        return self._issue("smard_failed")

    async def async_backfill(self) -> None:
        """Count quarter hours from commissioning until live counting began.

        Opt-in, once per commissioning date. Failures are reported as a repair issue and
        retried on the next start; they never affect live booking.
        """
        quarters = self.engine.quarters
        start = local_midnight(self.commissioned)
        if (
            not self.backfill_enabled
            or quarters.started is None
            or self._backfill_running
        ):
            return
        if quarters.backfilled and quarters.backfill_from == start:
            return  # done, for this commissioning date
        end = quarters.started
        self._backfill_running = True
        try:
            prices = await self._async_fetch_smard(start, end) if start < end else {}
            if self._stopped:
                return
        except (
            aiohttp.ClientError,
            TimeoutError,
            KeyError,
            TypeError,
            ValueError,
        ) as err:
            self._backfill_running = False
            self.backfill_error = f"{type(err).__name__}: {err}"
            _LOGGER.warning(
                "%s: SMARD.de backfill failed: %s", self.name, self.backfill_error
            )
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self.issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="smard_failed",
                translation_placeholders={
                    "name": self.name,
                    "error": self.backfill_error,
                },
            )
            return
        self._backfill_running = False
        self.backfill_error = None
        self.backfill_missing = self.engine.add_backfill(prices, start, end)
        ir.async_delete_issue(self.hass, DOMAIN, self.issue_id)
        self._changed()

    @callback
    def _maybe_fill_prices(self, now: datetime) -> None:
        """With the SMARD option, fetch prices the price sensor left open."""
        if not self.backfill_enabled or (
            self._fill_task is not None and not self._fill_task.done()
        ):
            return
        if (
            self._last_fill_attempt is not None
            and now - self._last_fill_attempt < SMARD_FILL_INTERVAL
        ):
            return
        gap = self.engine.price_gap(now)
        if gap is None or now - gap < SMARD_FILL_AFTER:
            return
        self._last_fill_attempt = now
        self._fill_task = self._background(self._async_fill_prices(gap), "prices")

    async def _async_fill_prices(self, start: datetime) -> None:
        """Day-ahead prices from SMARD.de from `start` until tomorrow; never blocks booking."""
        end = slot_start(dt_util.utcnow()) + timedelta(days=1)
        try:
            prices = await self._async_fetch_smard(start, end)
        except (
            aiohttp.ClientError,
            TimeoutError,
            KeyError,
            TypeError,
            ValueError,
        ) as err:
            self.smard_fill_error = f"{type(err).__name__}: {err}"
            _LOGGER.warning(
                "%s: prices from SMARD.de failed: %s", self.name, self.smard_fill_error
            )
            return
        finally:
            self._fill_task = None
        if self._stopped:
            return
        self.smard_fill_error = None
        if filled := self.engine.fill_prices(prices, dt_util.utcnow()):
            self.smard_filled += filled
            _LOGGER.info(
                "%s: %s quarter-hour prices from SMARD.de (price sensor %s left them open)",
                self.name,
                filled,
                self.price_entity,
            )
            self._changed()

    async def async_report(self, first_day: date, last_day: date) -> dict[str, Any]:
        """Sums for the local days `first_day` to `last_day` (inclusive).

        Raises ValueError if the period holds no complete hour since commissioning.
        """
        now = dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
        start = max(local_midnight(first_day), self.engine.since)
        end = min(local_midnight(last_day + timedelta(days=1)), now)
        if end <= start:
            raise ValueError("empty period")
        hourly, implausible = await self.async_hourly_energy(start, end)
        result = build_report(
            hourly,
            start,
            end,
            self.engine.quarters,
            self.engine.rule,
            self.rate_ct / 100,
            BERLIN,
        )
        if summary := implausible_summary(implausible, BERLIN):
            result["gaps"]["hours_implausible"] = summary
        if switch_102.eligible(derive(self.plant).regime, self.derived.regime):
            # The same hours booked as if the plant had switched (§ 102 EEG 2027).
            hypothetical = build_report(
                hourly,
                start,
                end,
                self.engine.quarters,
                NegativeQuarterHour(),
                self.rate_ct / 100,
                BERLIN,
            )
            result["switch_102"] = switch_102.summary(
                hypothetical, self.rate_ct, self.plant.smart_meter_installed
            )
        return {
            "plant": self.name,
            "start": start.astimezone(BERLIN).isoformat(),
            "end": end.astimezone(BERLIN).isoformat(),
            "rule": self.derived.regime.value,
            "rate_ct_per_kwh": round(self.rate_ct, 4),
            **result,
        }

    async def async_hourly_energy(
        self, start: datetime, end: datetime
    ) -> tuple[list[tuple[datetime, float]], list[datetime]]:
        """Energy per hour (kWh) of the meter in [start, end) from Home
        Assistant's long-term statistics, and the hours left out as
        implausible (report.plausible_hours)."""
        rows = await self.async_meter_rows(start - METER_CONTEXT, end)
        kept, left_out = plausible_hours(rows, self.engine.meter.max_power_kw)
        return (
            [(hour, kwh) for hour, kwh in kept if start <= hour < end],
            [hour for hour in left_out if start <= hour < end],
        )

    async def async_meter_rows(
        self, start: datetime, end: datetime
    ) -> list[tuple[datetime, float, float | None]]:
        """The meter's hourly statistics: (start, change, state), in kWh."""
        rows = await get_instance(self.hass).async_add_executor_job(
            statistics_during_period,
            self.hass,
            start,
            end,
            {self.meter_entity},
            "hour",
            {"energy": UnitOfEnergy.KILO_WATT_HOUR},
            {"change", "state"},
        )
        return [
            (dt_util.utc_from_timestamp(row["start"]), row["change"], row.get("state"))
            for row in rows.get(self.meter_entity, [])
            if row.get("change") is not None
        ]

    async def _async_fetch_smard(
        self, start: datetime, end: datetime
    ) -> dict[datetime, float]:
        session = async_get_clientsession(self.hass)
        index = parse_index(await self._async_get_json(session, INDEX_URL))
        prices: dict[datetime, float] = {}
        for week in weeks_covering(index, start, end):
            prices.update(
                parse_week(await self._async_get_json(session, week_url(week)))
            )
            await asyncio.sleep(SMARD_PAUSE)
        return prices

    @staticmethod
    async def _async_get_json(session: aiohttp.ClientSession, url: str) -> Any:
        async with session.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=SMARD_TIMEOUT
        ) as response:
            response.raise_for_status()
            return await response.json(content_type=None)

    @callback
    def add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _on_state_change(self, event: Event[EventStateChangedData]) -> None:
        state = event.data["new_state"]
        if state is None:
            return
        now = dt_util.utcnow()
        if state.entity_id == self.meter_entity:
            self._handle_meter(state, now)
            self._changed(reading=True)
        else:
            self._handle_price(state, now)
            self._changed()

    @callback
    def _on_tick(self, now: datetime) -> None:
        # A price sensor without forecast keeps its value into the new quarter hour.
        if not self.price_own and (state := self.hass.states.get(self.price_entity)):
            self._handle_price(state, now)
        self.engine.tick(now)
        self._maybe_fill_prices(now)
        self._changed()

    def _handle_meter(self, state: State, now: datetime) -> None:
        if state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
        try:
            value = to_kwh(float(state.state), unit)
        except KeyError:
            if self.unknown_unit != unit:
                _LOGGER.warning("%s: unsupported unit %s", self.meter_entity, unit)
            self.unknown_unit = unit
            return
        except ValueError:
            return
        self.unknown_unit = None
        update = self.engine.on_meter(value, state.last_updated, now)
        if update.event is not None:
            _LOGGER.debug(
                "%s: %s (delta %s kWh)", self.meter_entity, update.event, update.delta
            )

    def _handle_price(self, state: State, now: datetime) -> None:
        if state.state in (STATE_UNKNOWN, STATE_UNAVAILABLE):
            return
        if (parsed := parse_price_state(state, now)) is not None:
            self.engine.on_prices(parsed, now)

    def _changed(self, *, reading: bool = False) -> None:
        """Note the change; update the entities at once, or after a meter
        reading once NOTIFY_INTERVAL since their last update is over."""
        if self._stopped:
            return  # the next runtime owns the files
        self._live_dirty = True
        if self.engine.negatives_version != self._saved_negatives:
            self._saved_negatives = self.engine.negatives_version
            self._saved_history = self.engine.history_version
            self._history.async_delay_save(
                self.engine.as_history_dict, NEGATIVES_SAVE_DELAY
            )
        now = dt_util.utcnow()
        self._update_issues(now)
        if not reading or self._last_notify is None:
            self._notify(now)
        elif self._notify_later is None:
            if now - self._last_notify >= NOTIFY_INTERVAL:
                self._notify(now)
            else:
                self._notify_later = async_call_later(
                    self.hass,
                    self._last_notify + NOTIFY_INTERVAL - now,
                    self._on_notify_later,
                )

    @callback
    def _on_notify_later(self, _now: datetime) -> None:
        self._notify_later = None
        if not self._stopped:
            self._notify(dt_util.utcnow())

    def _notify(self, now: datetime) -> None:
        if self._notify_later is not None:
            self._notify_later()
            self._notify_later = None
        self._last_notify = now
        for listener in list(self._listeners):
            listener()

    def _update_issues(self, now: datetime) -> None:
        """Never book wrongly in silence: say when prices or the meter unit are missing.

        The price check asks the sensor itself, not the price table: prices
        from SMARD.de keep the booking right, but the sensor is still broken.
        """
        parsed = self.engine.last_parse
        if self.price_own:
            # Not read at all: the issue "own_entity" says so.
            self._price_missing_since = None
            ir.async_delete_issue(self.hass, DOMAIN, self._issue("price_missing"))
        elif parsed is None or parsed.prices.get(slot_start(now)) is None:
            self._price_missing_since = self._price_missing_since or now
            if now - self._price_missing_since >= PRICE_MISSING_ISSUE_AFTER:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self._issue("price_missing"),
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="price_missing",
                    translation_placeholders={
                        "name": self.name,
                        "entity": self.price_entity,
                    },
                )
        else:
            self._price_missing_since = None
            ir.async_delete_issue(self.hass, DOMAIN, self._issue("price_missing"))
        if self.unknown_unit is not None:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self._issue("meter_unit"),
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="meter_unit",
                translation_placeholders={
                    "name": self.name,
                    "entity": self.meter_entity,
                    "unit": str(self.unknown_unit),
                },
            )
        else:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue("meter_unit"))
        self._update_meter_missing(now)

    def _update_meter_missing(self, now: datetime) -> None:
        """Say when the meter entity is gone: nothing is booked until it is back.

        Unavailable is not missing: the next reading books the gap.
        """
        if self.hass.states.get(self.meter_entity) is not None:
            self._meter_missing_since = None
            ir.async_delete_issue(self.hass, DOMAIN, self._issue("meter_missing"))
            return
        self._meter_missing_since = self._meter_missing_since or now
        if now - self._meter_missing_since >= METER_MISSING_ISSUE_AFTER:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                self._issue("meter_missing"),
                is_fixable=False,
                severity=ir.IssueSeverity.ERROR,
                translation_key="meter_missing",
                translation_placeholders={
                    "name": self.name,
                    "entity": self.meter_entity,
                },
            )

"""Turns the schedule part of ``alarm-clock add`` into a Schedule object."""

import re
from collections.abc import Callable, Sequence
from datetime import datetime, time

from alarm_clock.constants import DATETIME_DISPLAY_FORMAT, WEEKDAY_NAMES
from alarm_clock.domain.alarm_error import AlarmError
from alarm_clock.domain.daily_schedule import DailySchedule
from alarm_clock.domain.fixed_schedule import FixedSchedule
from alarm_clock.domain.schedule import Schedule
from alarm_clock.domain.weekly_schedule import WeeklySchedule

TIME_PATTERN = re.compile(r"(\d{1,2}):(\d{2})")
# Optional decorations users may type: time[07:00], datetime[...], [Mon, Tue]
DECORATION_PATTERN = re.compile(r"(?:date)?time\[|[\[\]]", re.IGNORECASE)
DAILY_KEYWORD = "daily"

TokenParser = Callable[[list[str], datetime], Schedule]


class ScheduleParser:
    """Parses (alarm_type, schedule_tokens) into a Schedule.

    Supported forms:
      fixed      2026-Dec-25 09:30
      recurring  daily 07:00
      custom     Mon,Tue,Wed 18:00
    """

    def __init__(self) -> None:
        self._parsers_by_type: dict[str, TokenParser] = {
            FixedSchedule.type_name: self._parse_fixed,
            DailySchedule.type_name: self._parse_recurring,
            WeeklySchedule.type_name: self._parse_custom,
        }

    @property
    def supported_types(self) -> list[str]:
        return list(self._parsers_by_type)

    def parse(self, alarm_type: str, schedule_tokens: Sequence[str], now: datetime) -> Schedule:
        parser = self._parsers_by_type.get(alarm_type.lower())
        if parser is None:
            supported = ", ".join(self.supported_types)
            raise AlarmError(f"Unknown alarm type '{alarm_type}'. Use one of: {supported}")
        tokens = self._normalise_tokens(schedule_tokens)
        if not tokens:
            raise AlarmError(f"Missing schedule for a '{alarm_type}' alarm")
        return parser(tokens, now)

    @staticmethod
    def _normalise_tokens(schedule_tokens: Sequence[str]) -> list[str]:
        joined_text = " ".join(schedule_tokens)
        without_decorations = DECORATION_PATTERN.sub(" ", joined_text)
        return without_decorations.replace(",", " ").split()

    def _parse_fixed(self, tokens: list[str], now: datetime) -> Schedule:
        datetime_text = " ".join(tokens)
        try:
            ring_at = datetime.strptime(datetime_text, DATETIME_DISPLAY_FORMAT)
        except ValueError:
            raise AlarmError(
                f"Invalid datetime '{datetime_text}'. Expected YYYY-MMM-DD HH:MM, "
                "e.g. 2026-Dec-25 09:30"
            ) from None
        if ring_at <= now:
            raise AlarmError(f"Datetime '{datetime_text}' is in the past")
        return FixedSchedule(ring_at)

    def _parse_recurring(self, tokens: list[str], now: datetime) -> Schedule:
        if tokens[0].lower() == DAILY_KEYWORD:
            tokens = tokens[1:]
        if len(tokens) != 1:
            raise AlarmError("Recurring alarms expect: daily HH:MM, e.g. daily 07:00")
        return DailySchedule(self._parse_time(tokens[0]))

    def _parse_custom(self, tokens: list[str], now: datetime) -> Schedule:
        if len(tokens) < 2:
            raise AlarmError("Custom alarms expect: DAYS HH:MM, e.g. Mon,Tue,Wed 18:00")
        weekdays = [self._parse_weekday(day_text) for day_text in tokens[:-1]]
        return WeeklySchedule(weekdays, self._parse_time(tokens[-1]))

    @staticmethod
    def _parse_time(time_text: str) -> time:
        match = TIME_PATTERN.fullmatch(time_text)
        hour, minute = (int(part) for part in match.groups()) if match else (-1, -1)
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise AlarmError(f"Invalid time '{time_text}'. Expected HH:MM (00:00-23:59)")
        return time(hour, minute)

    @staticmethod
    def _parse_weekday(day_text: str) -> int:
        short_name = day_text[:3].capitalize()
        if len(day_text) < 3 or short_name not in WEEKDAY_NAMES:
            valid_names = ", ".join(WEEKDAY_NAMES)
            raise AlarmError(f"Unknown weekday '{day_text}'. Use: {valid_names}")
        return WEEKDAY_NAMES.index(short_name)

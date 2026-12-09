"""One-off alarm at a fixed date and time."""

from datetime import datetime

from alarm_clock.constants import DATETIME_DISPLAY_FORMAT
from alarm_clock.domain.schedule import Schedule


class FixedSchedule(Schedule):
    type_name = "fixed"

    def __init__(self, ring_at: datetime) -> None:
        self.ring_at = ring_at.replace(second=0, microsecond=0)

    def next_occurrence(self, after: datetime) -> datetime | None:
        return self.ring_at if self.ring_at > after else None

    def describe(self) -> str:
        return f"once on {self.ring_at.strftime(DATETIME_DISPLAY_FORMAT)}"

    def to_dict(self) -> dict:
        return {"type": self.type_name, "ring_at": self.ring_at.isoformat()}

    @classmethod
    def from_dict(cls, data: dict) -> "FixedSchedule":
        return cls(datetime.fromisoformat(data["ring_at"]))

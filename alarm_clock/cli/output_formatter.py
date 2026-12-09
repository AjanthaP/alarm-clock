"""Renders daemon data as console text."""

from datetime import datetime

from alarm_clock.constants import DATETIME_DISPLAY_FORMAT

TERMINAL_BELL = "\a"
TABLE_COLUMNS = (
    ("ID", "alarm_id"),
    ("MESSAGE", "message"),
    ("TYPE", "alarm_type"),
    ("SCHEDULE", "schedule_text"),
    ("NEXT RING", "next_ring_text"),
    ("STATUS", "status"),
)


class OutputFormatter:
    def alarm_table(self, alarm_summaries: list[dict]) -> str:
        if not alarm_summaries:
            return "No alarms. Add one with: alarm-clock add MESSAGE TYPE SCHEDULE"
        rows = [self._table_row(summary) for summary in alarm_summaries]
        headers = [header for header, _ in TABLE_COLUMNS]
        column_widths = [
            max(len(header), *(len(row[index]) for row in rows))
            for index, header in enumerate(headers)
        ]
        lines = [self._join_cells(headers, column_widths)]
        lines.append(self._join_cells(["-" * width for width in column_widths], column_widths))
        lines.extend(self._join_cells(row, column_widths) for row in rows)
        return "\n".join(lines)

    def ring_line(self, ring_event: dict, with_bell: bool = True) -> str:
        alarm_id = ring_event.get("alarm_id")
        bell = TERMINAL_BELL if with_bell else ""
        return (
            f"{bell}*** ALARM *** [{alarm_id}] {ring_event.get('ring_time', '')}  "
            f"{ring_event.get('message', '')}   (dismiss {alarm_id} | snooze {alarm_id})"
        )

    def alarm_ids(self, alarm_summaries: list[dict]) -> str:
        return ", ".join(str(summary["alarm_id"]) for summary in alarm_summaries)

    def next_ring_text(self, alarm_summary: dict) -> str:
        next_ring_at = alarm_summary.get("next_ring_at")
        if not next_ring_at:
            return "-"
        return datetime.fromisoformat(next_ring_at).strftime(DATETIME_DISPLAY_FORMAT)

    def _table_row(self, alarm_summary: dict) -> list[str]:
        values = dict(alarm_summary, next_ring_text=self.next_ring_text(alarm_summary))
        return [str(values.get(key, "")) for _, key in TABLE_COLUMNS]

    @staticmethod
    def _join_cells(cells: list[str], column_widths: list[int]) -> str:
        return "  ".join(cell.ljust(width) for cell, width in zip(cells, column_widths)).rstrip()

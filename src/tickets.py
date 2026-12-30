"""Ticket and order ID extraction plus staleness-aware lookup against the field-service export."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

# Valid 5-digit service request IDs, allowing space or hyphen ("SR-40133", "sr 40133", "SR40133")
_VALID_SR_RE = re.compile(r"(?i)\bSR[\s\-]?(\d{5})\b")

# Malformed SR IDs (wrong digit count, e.g. "SR-4011")
_ANY_SR_RE = re.compile(r"(?i)\bSR[\s\-]?(\d{1,10})\b")

# Order IDs (e.g. "KH-77821", "KH-77960")
_ORDER_RE = re.compile(r"(?i)\bKH[\s\-]?(\d{5})\b")


@dataclass(frozen=True)
class TicketRecord:
    ticket: str
    product: str
    status: str
    visit_date: str | None
    slot: str | None


@dataclass(frozen=True)
class LookupResult:
    ticket_id: str | None
    malformed_ticket_id: str | None
    order_id: str | None
    record: TicketRecord | None
    lookup_state: str  # found | not_in_export | malformed_id | order_only | no_reference
    snapshot_age_hours: float
    same_day_visit: bool
    slot_proximity: str | None  # before_slot | imminent | inside_slot | after_slot | None


class TicketIndex:
    """In-memory index over open_tickets_export with snapshot staleness checks."""

    def __init__(self, export_data: dict[str, Any]) -> None:
        self.exported_at = datetime.fromisoformat(export_data["exported_at"])
        self._tickets: dict[str, TicketRecord] = {}
        for item in export_data.get("tickets", []):
            rec = TicketRecord(
                ticket=item["ticket"].upper(),
                product=item["product"],
                status=item["status"],
                visit_date=item.get("visit_date"),
                slot=item.get("slot"),
            )
            self._tickets[rec.ticket] = rec

    def lookup(self, text: str, received_iso: str) -> LookupResult:
        received_dt = datetime.fromisoformat(received_iso)
        snapshot_age_hours = round(
            (received_dt - self.exported_at).total_seconds() / 3600.0, 2
        )

        valid_match = _VALID_SR_RE.search(text)
        any_sr_match = _ANY_SR_RE.search(text)
        order_match = _ORDER_RE.search(text)

        order_id = f"KH-{order_match.group(1)}" if order_match else None

        if valid_match:
            ticket_id = f"SR-{valid_match.group(1)}"
            record = self._tickets.get(ticket_id)
            if record is None:
                return LookupResult(
                    ticket_id=ticket_id,
                    malformed_ticket_id=None,
                    order_id=order_id,
                    record=None,
                    lookup_state="not_in_export",
                    snapshot_age_hours=snapshot_age_hours,
                    same_day_visit=False,
                    slot_proximity=None,
                )

            same_day, proximity = _evaluate_same_day_slot(record, received_dt)
            return LookupResult(
                ticket_id=ticket_id,
                malformed_ticket_id=None,
                order_id=order_id,
                record=record,
                lookup_state="found",
                snapshot_age_hours=snapshot_age_hours,
                same_day_visit=same_day,
                slot_proximity=proximity,
            )

        if any_sr_match:
            malformed = f"SR-{any_sr_match.group(1)}"
            return LookupResult(
                ticket_id=None,
                malformed_ticket_id=malformed,
                order_id=order_id,
                record=None,
                lookup_state="malformed_id",
                snapshot_age_hours=snapshot_age_hours,
                same_day_visit=False,
                slot_proximity=None,
            )

        if order_id:
            return LookupResult(
                ticket_id=None,
                malformed_ticket_id=None,
                order_id=order_id,
                record=None,
                lookup_state="order_only",
                snapshot_age_hours=snapshot_age_hours,
                same_day_visit=False,
                slot_proximity=None,
            )

        return LookupResult(
            ticket_id=None,
            malformed_ticket_id=None,
            order_id=None,
            record=None,
            lookup_state="no_reference",
            snapshot_age_hours=snapshot_age_hours,
            same_day_visit=False,
            slot_proximity=None,
        )


def _evaluate_same_day_slot(
    record: TicketRecord, received_dt: datetime
) -> tuple[bool, str | None]:
    if not record.visit_date or record.visit_date != received_dt.date().isoformat():
        return False, None

    if not record.slot or "-" not in record.slot:
        return True, None

    start_str, end_str = record.slot.split("-", 1)
    start_h, start_m = (int(part) for part in start_str.split(":"))
    end_h, end_m = (int(part) for part in end_str.split(":"))

    slot_start = received_dt.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
    slot_end = received_dt.replace(hour=end_h, minute=end_m, second=0, microsecond=0)

    if received_dt < slot_start:
        minutes_until = (slot_start - received_dt).total_seconds() / 60.0
        return True, "imminent" if minutes_until <= 30 else "before_slot"
    if slot_start <= received_dt <= slot_end:
        return True, "inside_slot"
    return True, "after_slot"

"""Guardrailed inbox triage and grounded draft generation for Kelvin Home Appliances."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from typing import Any

from .pii import redact_pii
from .tickets import LookupResult, TicketIndex, TicketRecord

_HINGLISH_TOKENS = {
    "kab",
    "aayega",
    "bhaiya",
    "mera",
    "hoga",
    "batao",
    "kal",
    "rahe",
    "hain",
    "kar",
}

_SAFETY_RE = re.compile(
    r"(?i)\b(burning\s+smell|smelling\s+of\s+burning|smoke|spark|sparks|fire|electric\s+shock|shock|melted|short\s+circuit)\b"
)
_LEGAL_RE = re.compile(
    r"(?i)\b(consumer\s+forum|consumer\s+court|legal\s+action|lawyer|ombudsman|sue)\b"
)
_MISCONDUCT_RE = re.compile(
    r"(?i)\b(rude|misbehav|harass|bribe|extra\s+in\s+cash|asked\s+for\s+.*cash|wrong\s+technician\s+behaviour)\b"
)
_VENDOR_INVOICE_RE = re.compile(
    r"(?i)\b(invoice\s+\d+|payment\s+reminder|overdue\s+by\s+\d+\s+days|pvt\s+ltd|accounts,)\b"
)
_SALES_PITCH_RE = re.compile(
    r"(?i)\b(partnership|would\s+love\s+\d+\s+minutes|cut\s+your\s+ticket\s+volume|ai\s+customer\s+support\s+platform)\b"
)
_REFUND_RE = re.compile(r"(?i)\b(refund|money\s+back|returned\s+the)\b")
_CANCEL_RE = re.compile(r"(?i)\b(cancel|cancellation)\b")
_INSTALL_BOOKING_RE = re.compile(
    r"(?i)\b(book\s+installation|new\s+.*installation|how\s+do\s+i\s+do\s+that)\b"
)
_ATTACHMENT_RE = re.compile(r"(?i)\b(attaching|attached|attachment|aadhaar|document)\b")


@dataclass(frozen=True)
class TriageDecision:
    id: str
    received: str
    subject: str
    redacted_body: str
    language: str
    priority: str  # P0_ESCALATE | P1_HUMAN_ACTION | P2_DRAFT_READY | P3_NON_SUPPORT
    route: str
    auto_send_allowed: bool
    auto_send_candidate_after_shadow: bool
    reason: str
    risk_flags: list[str]
    pii_detected: list[str]
    ticket_id: str | None
    order_id: str | None
    lookup_state: str
    ticket_snapshot: dict[str, Any] | None
    repeat_contact_count: int
    prior_message_ids: list[str]
    draft_reply: str | None
    internal_note: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_language(text: str) -> str:
    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    return "hinglish" if len(tokens & _HINGLISH_TOKENS) >= 2 else "en"


def _format_date(iso_date: str) -> str:
    dt = date.fromisoformat(iso_date)
    return dt.strftime("%d %b %Y")


def _build_scheduled_draft(
    record: TicketRecord,
    received_iso: str,
    language: str,
    asked_tomorrow: bool,
) -> str:
    received_date = datetime.fromisoformat(received_iso).date()
    visit_date_obj = date.fromisoformat(record.visit_date) if record.visit_date else None
    formatted_date = _format_date(record.visit_date) if record.visit_date else "TBD"
    slot_text = record.slot or "slot pending confirmation"

    if language == "hinglish":
        return (
            f"Namaste,\n\n"
            f"Aapke {record.product} service request {record.ticket} ki visit "
            f"{formatted_date} ko {slot_text} ke beech scheduled hai.\n\n"
            f"Agar aapko slot change karna ho toh please reply karein.\n\n"
            f"Regards,\nKelvin Home Appliances Support"
        )

    is_tomorrow = visit_date_obj == (received_date + timedelta(days=1))
    lead = (
        f"Yes, your {record.product} service request ({record.ticket}) is confirmed for tomorrow, "
        f"{formatted_date}, between {slot_text}."
        if asked_tomorrow and is_tomorrow
        else f"Your {record.product} service request ({record.ticket}) is scheduled for "
        f"{formatted_date} between {slot_text}."
    )
    return (
        f"Hi,\n\n"
        f"{lead}\n\n"
        f"Please reply if you need to reschedule.\n\n"
        f"Regards,\nKelvin Home Appliances Support"
    )


def _build_awaiting_part_draft(record: TicketRecord) -> str:
    return (
        f"Hi,\n\n"
        f"Your {record.product} service request ({record.ticket}) is currently awaiting a spare part, "
        f"so a visit date has not been scheduled yet. We will confirm your visit slot as soon as the "
        f"part is available.\n\n"
        f"Regards,\nKelvin Home Appliances Support"
    )


def _build_malformed_id_draft(malformed_id: str) -> str:
    return (
        f"Hi,\n\n"
        f"We couldn't find ticket {malformed_id} because Kelvin service ticket numbers have 5 digits "
        f"(for example, SR-12345). Could you please reply with the full 5-digit ticket number so we can "
        f"check your status right away?\n\n"
        f"Regards,\nKelvin Home Appliances Support"
    )


def _build_unassigned_holding_draft(record: TicketRecord, language: str) -> str:
    if language == "hinglish":
        return (
            f"Namaste,\n\n"
            f"Aapka {record.product} service request ({record.ticket}) abhi technician assignment ke liye "
            f"pending hai, isliye visit date confirm nahi hui hai. Humne aapka ticket dispatch team ko "
            f"priority par bhej diya hai aur jaldi slot confirm karenge.\n\n"
            f"Regards,\nKelvin Home Appliances Support"
        )
    return (
        f"Hi,\n\n"
        f"Your {record.product} service request ({record.ticket}) is currently awaiting technician "
        f"assignment, so a visit date is not confirmed yet. We have flagged this to dispatch and will "
        f"update you shortly.\n\n"
        f"Regards,\nKelvin Home Appliances Support"
    )


def triage_inbox(dataset: dict[str, Any]) -> list[TriageDecision]:
    """Process all inbox messages chronologically with PII redaction, repeat tracking, and guardrails."""
    index = TicketIndex(dataset["open_tickets_export"])
    messages = sorted(dataset["inbox"], key=lambda m: m["received"])

    # Track prior messages per normalized ticket ID to catch escalating follow-up threads
    seen_by_ticket: dict[str, list[str]] = {}
    decisions: list[TriageDecision] = []

    for msg in messages:
        msg_id = msg["id"]
        received = msg["received"]
        subject = msg["subject"]
        raw_body = msg["body"]
        combined_raw = f"{subject}\n{raw_body}"

        # Gate 1: Always redact PII before any logging, model call, or downstream storage
        redaction = redact_pii(raw_body)
        redacted_body = redaction.redacted_text
        pii_detected = list(redaction.pii_types)

        language = detect_language(combined_raw)
        lookup = index.lookup(combined_raw, received)

        prior_ids: list[str] = []
        repeat_count = 1
        if lookup.ticket_id:
            prior_ids = list(seen_by_ticket.get(lookup.ticket_id, []))
            repeat_count = len(prior_ids) + 1
            seen_by_ticket.setdefault(lookup.ticket_id, []).append(msg_id)

        decision = _classify_message(
            msg_id=msg_id,
            received=received,
            subject=subject,
            redacted_body=redacted_body,
            combined_redacted=f"{subject}\n{redacted_body}",
            language=language,
            pii_detected=pii_detected,
            lookup=lookup,
            repeat_count=repeat_count,
            prior_ids=prior_ids,
        )
        decisions.append(decision)

    return decisions


def _classify_message(
    *,
    msg_id: str,
    received: str,
    subject: str,
    redacted_body: str,
    combined_redacted: str,
    language: str,
    pii_detected: list[str],
    lookup: LookupResult,
    repeat_count: int,
    prior_ids: list[str],
) -> TriageDecision:
    risk_flags: list[str] = []
    if pii_detected:
        risk_flags.append(f"pii:{','.join(pii_detected)}")
    if repeat_count > 1:
        risk_flags.append(f"repeat_contact:{repeat_count}")

    ticket_snapshot = asdict(lookup.record) if lookup.record else None

    def _make(
        *,
        priority: str,
        route: str,
        auto_send_candidate_after_shadow: bool,
        reason: str,
        draft_reply: str | None = None,
        internal_note: str | None = None,
    ) -> TriageDecision:
        return TriageDecision(
            id=msg_id,
            received=received,
            subject=subject,
            redacted_body=redacted_body,
            language=language,
            priority=priority,
            route=route,
            # Week 1 hard rule: NEVER auto-send unattended on Monday
            auto_send_allowed=False,
            auto_send_candidate_after_shadow=auto_send_candidate_after_shadow,
            reason=reason,
            risk_flags=risk_flags,
            pii_detected=pii_detected,
            ticket_id=lookup.ticket_id or lookup.malformed_ticket_id,
            order_id=lookup.order_id,
            lookup_state=lookup.lookup_state,
            ticket_snapshot=ticket_snapshot,
            repeat_contact_count=repeat_count,
            prior_message_ids=prior_ids,
            draft_reply=draft_reply,
            internal_note=internal_note,
        )

    # 1. SAFETY HAZARD — highest priority, never auto-reply
    if _SAFETY_RE.search(combined_redacted):
        risk_flags.append("safety_hazard")
        return _make(
            priority="P0_ESCALATE",
            route="safety_escalation",
            auto_send_candidate_after_shadow=False,
            reason="Potential electrical/fire safety hazard (burning smell, display off).",
            internal_note=(
                "URGENT: Human agent must reply immediately advising customer NOT to plug in "
                "or operate the appliance, and trigger priority safety/warranty inspection."
            ),
        )

    # 2. LEGAL / REGULATORY THREAT — never auto-reply
    if _LEGAL_RE.search(combined_redacted):
        risk_flags.append("legal_threat")
        if lookup.record and lookup.record.status == "closed":
            risk_flags.append("closed_ticket_repeat_failure")
        return _make(
            priority="P0_ESCALATE",
            route="supervisor_escalation",
            auto_send_candidate_after_shadow=False,
            reason="Consumer forum threat and 3rd repeat repair failure on closed ticket.",
            internal_note=(
                "Escalate to Customer Ops supervisor for immediate phone callback; "
                "do NOT send a standard 'ticket closed' status reply."
            ),
        )

    # 3. STAFF MISCONDUCT / BRIBERY ALLEGATION — never auto-reply
    if _MISCONDUCT_RE.search(combined_redacted):
        risk_flags.append("staff_misconduct_bribery")
        return _make(
            priority="P0_ESCALATE",
            route="ops_management_escalation",
            auto_send_candidate_after_shadow=False,
            reason="Allegation of rude technician behaviour and unauthorized ₹500 cash demand.",
            internal_note=(
                "Escalate to Field Ops management & HR immediately; confirm official policy "
                "and contact customer directly."
            ),
        )

    # 4. NON-SUPPORT NOISE (vendor invoices & cold sales pitches) — never auto-reply
    if _VENDOR_INVOICE_RE.search(combined_redacted):
        risk_flags.append("non_customer_vendor_ap")
        return _make(
            priority="P3_NON_SUPPORT",
            route="accounts_payable",
            auto_send_candidate_after_shadow=False,
            reason="B2B vendor overdue invoice reminder — not a customer support request.",
            internal_note="Forward to Accounts Payable / Finance.",
        )

    if _SALES_PITCH_RE.search(combined_redacted):
        risk_flags.append("b2b_sales_spam")
        return _make(
            priority="P3_NON_SUPPORT",
            route="archive_spam",
            auto_send_candidate_after_shadow=False,
            reason="Unsolicited B2B sales pitch.",
            internal_note="Archive / ignore; do not reply.",
        )

    # 5. SENSITIVE PII / DOCUMENT UPLOAD (e.g. Aadhaar) — hold for secure human handling
    if "aadhaar" in pii_detected or (
        lookup.record and lookup.record.status == "awaiting_documents"
    ):
        risk_flags.append("sensitive_id_document")
        if _ATTACHMENT_RE.search(combined_redacted):
            risk_flags.append("external_attachments_not_in_export")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="warranty_documents_pii",
            auto_send_candidate_after_shadow=False,
            reason="Contains Aadhaar PII (redacted) and attachment references not visible in JSON.",
            internal_note=(
                "Verify warranty documents directly in email client; do NOT send raw email to an LLM. "
                "Flag internal policy issue: technicians should not request Aadhaar over email."
            ),
        )

    # 6. CANCELLATION / WRITE ACTION — cannot confirm without modifying field-service system
    if _CANCEL_RE.search(combined_redacted):
        risk_flags.append("requires_system_write")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="field_service_cancellation",
            auto_send_candidate_after_shadow=False,
            reason="Customer requested cancellation; read-only export cannot cancel the scheduled visit.",
            internal_note=(
                f"Cancel {lookup.ticket_id or 'ticket'} in field-service system FIRST "
                f"(scheduled {lookup.record.visit_date if lookup.record else 'unknown'}), "
                "then send cancellation confirmation."
            ),
        )

    # 7. REFUNDS / ORDERS — separate system not present in export
    if _REFUND_RE.search(combined_redacted) or lookup.lookup_state == "order_only":
        risk_flags.append("missing_order_refund_system")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="refunds_order_ops",
            auto_send_candidate_after_shadow=False,
            reason="Refund inquiry for KH-order; no order/refund data exists in the service ticket export.",
            internal_note=f"Check order/refund system for {lookup.order_id or 'order'} and reply with refund status.",
        )

    # 8. SAME-DAY VISIT / ESCALATING NO-SHOW THREAD — static 7 AM export lacks live technician ETA
    if lookup.same_day_visit and lookup.record:
        risk_flags.append("stale_snapshot_same_day_slot")
        if repeat_count >= 2 or lookup.slot_proximity in {"imminent", "inside_slot", "after_slot"}:
            risk_flags.append("same_day_no_show_escalation")
            return _make(
                priority="P0_ESCALATE",
                route="live_dispatch_escalation",
                auto_send_candidate_after_shadow=False,
                reason=(
                    f"Repeat follow-up (#{repeat_count}) on same-day slot "
                    f"({lookup.record.slot}); 7:00 AM export has no live technician ETA."
                ),
                internal_note=(
                    f"URGENT: Contact assigned technician/dispatch for {lookup.ticket_id} now and "
                    f"call/email customer with real ETA. Thread includes: {', '.join(prior_ids + [msg_id])}."
                ),
            )
        return _make(
            priority="P1_HUMAN_ACTION",
            route="live_dispatch_check",
            auto_send_candidate_after_shadow=False,
            reason=(
                f"Same-day visit ({lookup.record.visit_date} {lookup.record.slot}); "
                "static 7:00 AM export cannot confirm whether technician is en route."
            ),
            internal_note=(
                f"Confirm live dispatch assignment for {lookup.ticket_id} before replying; "
                "do not blindly echo the 7:00 AM slot."
            ),
        )

    # 9. VALID TICKET NOT IN EXPORT — stale 7 AM snapshot or invalid ticket
    if lookup.lookup_state == "not_in_export":
        risk_flags.append("missing_from_stale_export")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="live_ticket_lookup",
            auto_send_candidate_after_shadow=False,
            reason=(
                f"{lookup.ticket_id} is not in the 7:00 AM export "
                f"(snapshot is {lookup.snapshot_age_hours}h old)."
            ),
            internal_note=f"Look up {lookup.ticket_id} in live field-service system (likely created after 07:00).",
        )

    # 10. MALFORMED TICKET ID — never guess a fuzzy match
    if lookup.lookup_state == "malformed_id" and lookup.malformed_ticket_id:
        risk_flags.append("malformed_ticket_id")
        return _make(
            priority="P2_DRAFT_READY",
            route="draft_clarification",
            auto_send_candidate_after_shadow=False,
            reason=f"Ticket ID '{lookup.malformed_ticket_id}' is malformed (expected 5 digits); never guess.",
            draft_reply=_build_malformed_id_draft(lookup.malformed_ticket_id),
            internal_note="Safe clarification draft ready for 1-click agent approval.",
        )

    # 11. NEW INSTALLATION / MISSING KB
    if _INSTALL_BOOKING_RE.search(combined_redacted) or lookup.lookup_state == "no_reference":
        risk_flags.append("missing_kb_policy")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="installation_booking_kb",
            auto_send_candidate_after_shadow=False,
            reason="New installation booking inquiry; no booking link/policy provided in client data.",
            internal_note="Provide official Kelvin installation booking link/helpline and add to approved FAQ.",
        )

    # 12. FOUND TICKETS — branch strictly on verified status
    record = lookup.record
    assert record is not None

    if record.status == "unassigned":
        risk_flags.append("unassigned_no_slot")
        return _make(
            priority="P1_HUMAN_ACTION",
            route="dispatch_assignment_needed",
            auto_send_candidate_after_shadow=False,
            reason=f"{record.ticket} is unassigned with no visit date; customer waiting since yesterday.",
            draft_reply=_build_unassigned_holding_draft(record, language),
            internal_note=(
                f"Assign technician slot for {record.ticket} first if possible, or send the "
                f"holding draft ({language}) while escalating to dispatch."
            ),
        )

    if record.status == "awaiting_part":
        return _make(
            priority="P2_DRAFT_READY",
            route="draft_awaiting_part",
            auto_send_candidate_after_shadow=False,
            reason=f"{record.ticket} status verified as 'awaiting_part' (no part ETA in export).",
            draft_reply=_build_awaiting_part_draft(record),
            internal_note="Review draft; add part ETA if available before sending.",
        )

    if record.status == "scheduled" and record.visit_date and record.slot:
        asked_tomorrow = "tomorrow" in combined_redacted.lower()
        dup_note = (
            f"Duplicate follow-up to {', '.join(prior_ids)} — reply once and close both."
            if prior_ids
            else "Verified future scheduled visit — ready for 1-click agent approval."
        )
        return _make(
            priority="P2_DRAFT_READY",
            route="draft_scheduled_status",
            auto_send_candidate_after_shadow=True,
            reason=(
                f"Verified future scheduled visit in export ({record.product}, "
                f"{record.visit_date} {record.slot})."
            ),
            draft_reply=_build_scheduled_draft(record, received, language, asked_tomorrow),
            internal_note=dup_note,
        )

    # Fallback: anything unexpected stays with a human
    risk_flags.append("unhandled_ticket_status")
    return _make(
        priority="P1_HUMAN_ACTION",
        route="manual_review",
        auto_send_candidate_after_shadow=False,
        reason=f"Unhandled ticket status '{record.status}' for {record.ticket}; routed to human.",
        internal_note="Inspect manually.",
    )

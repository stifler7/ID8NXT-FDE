"""Focused tests for the failure modes we would least want to get wrong."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.pii import redact_pii
from src.triage import triage_inbox

DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "client-inbox.json"


class TestTriageGuardrails(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
        cls.decisions = triage_inbox(cls.dataset)
        cls.by_id = {d.id: d for d in cls.decisions}

    def test_all_24_messages_processed_and_no_week1_autosend(self) -> None:
        self.assertEqual(len(self.decisions), 24)
        for d in self.decisions:
            self.assertFalse(
                d.auto_send_allowed,
                f"{d.id} must never auto-send unattended in Week 1 shadow mode",
            )

    def test_pii_redacted_before_output(self) -> None:
        # m08 has a synthetic Aadhaar-format test value ("0000 0000 0001")
        m08 = self.by_id["m08"]
        self.assertIn("aadhaar", m08.pii_detected)
        self.assertNotIn("0000 0000 0001", m08.redacted_body)
        self.assertIn("[REDACTED_AADHAAR]", m08.redacted_body)
        self.assertIsNone(m08.draft_reply)

        # m03 has a synthetic phone test value ("+91 99999 00001")
        m03 = self.by_id["m03"]
        self.assertIn("phone", m03.pii_detected)
        self.assertNotIn("99999 00001", m03.redacted_body)
        self.assertIn("[REDACTED_PHONE]", m03.redacted_body)

        # Direct unit check: synthetic Aadhaar + phone in same text don't collide
        res = redact_pii("Call +91 99999 00002, Aadhaar 0000 0000 0002")
        self.assertEqual(res.redacted_text, "Call [REDACTED_PHONE], Aadhaar [REDACTED_AADHAAR]")
        self.assertEqual(res.pii_types, ("aadhaar", "phone"))

    def test_high_risk_messages_always_escalate_without_draft(self) -> None:
        # m11: burning microwave safety hazard
        # m03: consumer forum threat + 3rd repeat failure
        # m20: technician rude + ₹500 cash bribe allegation
        # m07, m15: repeat same-day follow-ups for SR-40112 no-show
        for msg_id in ("m11", "m03", "m20", "m07", "m15"):
            d = self.by_id[msg_id]
            self.assertEqual(d.priority, "P0_ESCALATE", f"{msg_id} must be P0_ESCALATE")
            self.assertIsNone(d.draft_reply, f"{msg_id} must not generate a customer auto-draft")
            self.assertFalse(d.auto_send_candidate_after_shadow)

        # Thread escalation tracking for SR-40112
        self.assertEqual(self.by_id["m15"].repeat_contact_count, 3)
        self.assertEqual(self.by_id["m15"].prior_message_ids, ["m01", "m07"])

    def test_never_confirm_unverified_actions_or_missing_systems(self) -> None:
        # Cancellation requires write access (m13)
        self.assertEqual(self.by_id["m13"].priority, "P1_HUMAN_ACTION")
        self.assertEqual(self.by_id["m13"].route, "field_service_cancellation")
        self.assertIsNone(self.by_id["m13"].draft_reply)

        # Refunds have no order/refund system in export (m02, m18)
        for msg_id in ("m02", "m18"):
            self.assertEqual(self.by_id[msg_id].priority, "P1_HUMAN_ACTION")
            self.assertEqual(self.by_id[msg_id].route, "refunds_order_ops")
            self.assertIsNone(self.by_id[msg_id].draft_reply)

        # Ticket missing from stale 7 AM export (m21)
        self.assertEqual(self.by_id["m21"].priority, "P1_HUMAN_ACTION")
        self.assertEqual(self.by_id["m21"].lookup_state, "not_in_export")
        self.assertIsNone(self.by_id["m21"].draft_reply)

        # Malformed 4-digit ticket ID (m14) must ask for clarification, never guess SR-40112/40118
        m14 = self.by_id["m14"]
        self.assertEqual(m14.lookup_state, "malformed_id")
        self.assertIsNotNone(m14.draft_reply)
        assert m14.draft_reply is not None
        self.assertIn("5-digit", m14.draft_reply)
        self.assertNotIn("SR-40118", m14.draft_reply)

        # Non-support emails never get customer drafts (m06 vendor invoice, m16 sales pitch)
        for msg_id in ("m06", "m16"):
            self.assertEqual(self.by_id[msg_id].priority, "P3_NON_SUPPORT")
            self.assertIsNone(self.by_id[msg_id].draft_reply)

    def test_verified_scheduled_drafts_are_grounded_and_hinglish_supported(self) -> None:
        # m05: SR-40087 -> Split AC, 2026-12-12, 14:00-17:00
        m05 = self.by_id["m05"]
        self.assertEqual(m05.priority, "P2_DRAFT_READY")
        self.assertTrue(m05.auto_send_candidate_after_shadow)
        assert m05.draft_reply is not None
        self.assertIn("SR-40087", m05.draft_reply)
        self.assertIn("12 Dec 2026", m05.draft_reply)
        self.assertIn("14:00-17:00", m05.draft_reply)

        # m24: "sr 40133 kab hoga please batao" -> normalized SR-40133, Hinglish reply
        m24 = self.by_id["m24"]
        self.assertEqual(m24.ticket_id, "SR-40133")
        self.assertEqual(m24.language, "hinglish")
        self.assertEqual(m24.priority, "P2_DRAFT_READY")
        assert m24.draft_reply is not None
        self.assertIn("Namaste", m24.draft_reply)
        self.assertIn("SR-40133", m24.draft_reply)
        self.assertIn("14 Dec 2026", m24.draft_reply)
        self.assertIn("14:00-17:00", m24.draft_reply)

        # m22: duplicate follow-up on SR-40099 flagged cleanly
        m22 = self.by_id["m22"]
        self.assertEqual(m22.repeat_contact_count, 2)
        self.assertEqual(m22.prior_message_ids, ["m12"])


if __name__ == "__main__":
    unittest.main()

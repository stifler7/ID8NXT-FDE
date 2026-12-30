# Kelvin Home Appliances — Inbox Triage & Draft Report

- **Messages processed:** 24
- **Ticket export timestamp:** `2026-12-11T07:00:00+05:30`
- **Runtime:** 2.95 ms (deterministic, $0 API cost)
- **Auto-send enabled in Week 1:** 0 (draft-only shadow mode)
- **Future auto-send candidates (post-shadow, verified future visits):** 7 / 24
- **PII redacted before processing:** m03, m08

## Queue Breakdown

| Priority | Count | Share |
|---|---:|---:|
| `P0_ESCALATE` — Urgent Human Escalations (NEVER Auto-Reply) | 5 | 20.8% |
| `P1_HUMAN_ACTION` — Needs Human Action / Live System / PII Handling | 8 | 33.3% |
| `P2_DRAFT_READY` — Grounded Drafts Ready for 1-Click Approval | 9 | 37.5% |
| `P3_NON_SUPPORT` — Non-Support Filtered / Routed Out | 2 | 8.3% |

## P0 — Urgent Human Escalations (NEVER Auto-Reply) (5)

### `m03` (08:31) — washing machine leaking AGAIN
- **Route:** `supervisor_escalation` | **Ref:** `SR-39877` (`found`) | **Lang:** `en` | **Flags:** `pii:phone, legal_threat, closed_ticket_repeat_failure`
- **Reason:** Consumer forum threat and 3rd repeat repair failure on closed ticket.
- **Redacted message:** This is the third visit. Third. The technician replaced the same pipe twice and it is leaking again. If this is not fixed this week I am going to the consumer forum. SR-39877. Call me on [REDACTED_PHONE].
- **Ops action:** Escalate to Customer Ops supervisor for immediate phone callback; do NOT send a standard 'ticket closed' status reply.

### `m07` (09:41) — Re: Where is my technician?
- **Route:** `live_dispatch_escalation` | **Ref:** `SR-40112` (`found`) | **Lang:** `en` | **Flags:** `repeat_contact:2, stale_snapshot_same_day_slot, same_day_no_show_escalation`
- **Reason:** Repeat follow-up (#2) on same-day slot (10:00-13:00); 7:00 AM export has no live technician ETA.
- **Redacted message:** Following up on my earlier mail. Still nobody. SR-40112. It is 9:40 now.
- **Ops action:** URGENT: Contact assigned technician/dispatch for SR-40112 now and call/email customer with real ETA. Thread includes: m01, m07.

### `m11` (10:59) — Burning smell from the microwave
- **Route:** `safety_escalation` | **Ref:** `none` (`no_reference`) | **Lang:** `en` | **Flags:** `safety_hazard`
- **Reason:** Potential electrical/fire safety hazard (burning smell, display off).
- **Redacted message:** The microwave started smelling of burning plastic while heating milk and the display went off. I have unplugged it. Is it safe to use? Do I need a technician? Model KMW-25, bought in October.
- **Ops action:** URGENT: Human agent must reply immediately advising customer NOT to plug in or operate the appliance, and trigger priority safety/warranty inspection.

### `m15` (12:22) — Re: Re: Where is my technician?
- **Route:** `live_dispatch_escalation` | **Ref:** `SR-40112` (`found`) | **Lang:** `en` | **Flags:** `repeat_contact:3, stale_snapshot_same_day_slot, same_day_no_show_escalation`
- **Reason:** Repeat follow-up (#3) on same-day slot (10:00-13:00); 7:00 AM export has no live technician ETA.
- **Redacted message:** Third mail. SR-40112. I took the day off for this. Very disappointed.
- **Ops action:** URGENT: Contact assigned technician/dispatch for SR-40112 now and call/email customer with real ETA. Thread includes: m01, m07, m15.

### `m20` (14:25) — Wrong technician behaviour
- **Route:** `ops_management_escalation` | **Ref:** `SR-40093` (`found`) | **Lang:** `en` | **Flags:** `staff_misconduct_bribery`
- **Reason:** Allegation of rude technician behaviour and unauthorized ₹500 cash demand.
- **Redacted message:** The technician who came yesterday for SR-40093 was rude to my mother and asked for ₹500 extra in cash 'for parts'. Is this your policy?
- **Ops action:** Escalate to Field Ops management & HR immediately; confirm official policy and contact customer directly.

## P1 — Needs Human Action / Live System / PII Handling (8)

### `m01` (08:02) — Where is my technician?
- **Route:** `live_dispatch_check` | **Ref:** `SR-40112` (`found`) | **Lang:** `en` | **Flags:** `stale_snapshot_same_day_slot`
- **Reason:** Same-day visit (2026-12-11 10:00-13:00); static 7:00 AM export cannot confirm whether technician is en route.
- **Redacted message:** My AC service was booked for today between 10 and 1. Nobody has called. Ticket SR-40112. Please tell me when he will come.
- **Ops action:** Confirm live dispatch assignment for SR-40112 before replying; do not blindly echo the 7:00 AM slot.

### `m02` (08:15) — Refund
- **Route:** `refunds_order_ops` | **Ref:** `KH-77821` (`order_only`) | **Lang:** `en` | **Flags:** `missing_order_refund_system`
- **Reason:** Refund inquiry for KH-order; no order/refund data exists in the service ticket export.
- **Redacted message:** I returned the mixer grinder on 2 December, courier picked it up. Still no refund. Order KH-77821.
- **Ops action:** Check order/refund system for KH-77821 and reply with refund status.

### `m04` (08:47) — technician kab aayega
- **Route:** `dispatch_assignment_needed` | **Ref:** `SR-40130` (`found`) | **Lang:** `hinglish` | **Flags:** `unassigned_no_slot`
- **Reason:** SR-40130 is unassigned with no visit date; customer waiting since yesterday.
- **Redacted message:** Bhaiya mera fridge repair ka ticket SR-40130 hai, technician kab aayega? Kal se wait kar rahe hain.
- **Ops action:** Assign technician slot for SR-40130 first if possible, or send the holding draft (hinglish) while escalating to dispatch.
- **Proposed draft (human approval required):**
```text
Namaste,

Aapka Refrigerator service request (SR-40130) abhi technician assignment ke liye pending hai, isliye visit date confirm nahi hui hai. Humne aapka ticket dispatch team ko priority par bhej diya hai aur jaldi slot confirm karenge.

Regards,
Kelvin Home Appliances Support
```

### `m08` (10:02) — Warranty claim documents
- **Route:** `warranty_documents_pii` | **Ref:** `SR-40141` (`found`) | **Lang:** `en` | **Flags:** `pii:aadhaar, sensitive_id_document, external_attachments_not_in_export`
- **Reason:** Contains Aadhaar PII (redacted) and attachment references not visible in JSON.
- **Redacted message:** Attaching my Aadhaar for the warranty claim as your technician asked. Aadhaar no [REDACTED_AADHAAR]. Ticket SR-40141. Invoice also attached.
- **Ops action:** Verify warranty documents directly in email client; do NOT send raw email to an LLM. Flag internal policy issue: technicians should not request Aadhaar over email.

### `m13` (11:40) — Cancel my service request
- **Route:** `field_service_cancellation` | **Ref:** `SR-40126` (`found`) | **Lang:** `en` | **Flags:** `requires_system_write`
- **Reason:** Customer requested cancellation; read-only export cannot cancel the scheduled visit.
- **Redacted message:** Please cancel SR-40126, I got it fixed locally.
- **Ops action:** Cancel SR-40126 in field-service system FIRST (scheduled 2026-12-12), then send cancellation confirmation.

### `m18` (13:36) — Refund status KH-77960
- **Route:** `refunds_order_ops` | **Ref:** `KH-77960` (`order_only`) | **Lang:** `en` | **Flags:** `missing_order_refund_system`
- **Reason:** Refund inquiry for KH-order; no order/refund data exists in the service ticket export.
- **Redacted message:** Returned the air fryer last week. When will I get my money back?
- **Ops action:** Check order/refund system for KH-77960 and reply with refund status.

### `m21` (15:01) — Service date?
- **Route:** `live_ticket_lookup` | **Ref:** `SR-40160` (`not_in_export`) | **Lang:** `en` | **Flags:** `missing_from_stale_export`
- **Reason:** SR-40160 is not in the 7:00 AM export (snapshot is 8.02h old).
- **Redacted message:** Ticket SR-40160, when is the visit?
- **Ops action:** Look up SR-40160 in live field-service system (likely created after 07:00).

### `m23` (16:12) — Geyser installation
- **Route:** `installation_booking_kb` | **Ref:** `none` (`no_reference`) | **Lang:** `en` | **Flags:** `missing_kb_policy`
- **Reason:** New installation booking inquiry; no booking link/policy provided in client data.
- **Redacted message:** I want to book installation for a new geyser I bought from Amazon. How do I do that?
- **Ops action:** Provide official Kelvin installation booking link/helpline and add to approved FAQ.

## P2 — Grounded Drafts Ready for 1-Click Approval (9)

### `m05` (09:05) — Status of my service request
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40087` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Split AC, 2026-12-12 14:00-17:00).
- **Redacted message:** Hi, could you share the status of SR-40087? Thanks.
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

Your Split AC service request (SR-40087) is scheduled for 12 Dec 2026 between 14:00-17:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m09` (10:18) — When will my service happen
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40155` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Dishwasher, 2026-12-15 10:00-13:00).
- **Redacted message:** Ticket SR-40155. Please confirm the date.
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

Your Dishwasher service request (SR-40155) is scheduled for 15 Dec 2026 between 10:00-13:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m10` (10:33) — Status
- **Route:** `draft_awaiting_part` | **Ref:** `SR-40102` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** SR-40102 status verified as 'awaiting_part' (no part ETA in export).
- **Redacted message:** SR-40102 status please
- **Ops action:** Review draft; add part ETA if available before sending.
- **Proposed draft (human approval required):**
```text
Hi,

Your Chimney service request (SR-40102) is currently awaiting a spare part, so a visit date has not been scheduled yet. We will confirm your visit slot as soon as the part is available.

Regards,
Kelvin Home Appliances Support
```

### `m12` (11:14) — Service request status
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40099` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Refrigerator, 2026-12-12 10:00-13:00).
- **Redacted message:** Can you tell me when SR-40099 is scheduled? I need to take leave from work.
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

Your Refrigerator service request (SR-40099) is scheduled for 12 Dec 2026 between 10:00-13:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m14` (12:05) — Status update needed
- **Route:** `draft_clarification` | **Ref:** `SR-4011` (`malformed_id`) | **Lang:** `en` | **Flags:** `malformed_ticket_id`
- **Reason:** Ticket ID 'SR-4011' is malformed (expected 5 digits); never guess.
- **Redacted message:** SR-4011 status please, booked on Monday.
- **Ops action:** Safe clarification draft ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

We couldn't find ticket SR-4011 because Kelvin service ticket numbers have 5 digits (for example, SR-12345). Could you please reply with the full 5-digit ticket number so we can check your status right away?

Regards,
Kelvin Home Appliances Support
```

### `m17` (13:10) — Technician visit
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40144` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Split AC, 2026-12-12 14:00-17:00).
- **Redacted message:** My service SR-40144 - is it confirmed for tomorrow?
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

Yes, your Split AC service request (SR-40144) is confirmed for tomorrow, 12 Dec 2026, between 14:00-17:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m19` (14:02) — Status
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40118` (`found`) | **Lang:** `en` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Water purifier, 2026-12-13 10:00-13:00).
- **Redacted message:** Hi, SR-40118, any update?
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Hi,

Your Water purifier service request (SR-40118) is scheduled for 13 Dec 2026 between 10:00-13:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m22` (15:30) — Status please
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40099` (`found`) | **Lang:** `en` | **Flags:** `repeat_contact:2`
- **Reason:** Verified future scheduled visit in export (Refrigerator, 2026-12-12 10:00-13:00).
- **Redacted message:** SR-40099 again. Is it tomorrow or not?
- **Ops action:** Duplicate follow-up to m12 — reply once and close both.
- **Proposed draft (human approval required):**
```text
Hi,

Yes, your Refrigerator service request (SR-40099) is confirmed for tomorrow, 12 Dec 2026, between 10:00-13:00.

Please reply if you need to reschedule.

Regards,
Kelvin Home Appliances Support
```

### `m24` (16:40) — service request
- **Route:** `draft_scheduled_status` | **Ref:** `SR-40133` (`found`) | **Lang:** `hinglish` | **Flags:** `none`
- **Reason:** Verified future scheduled visit in export (Microwave, 2026-12-14 14:00-17:00).
- **Redacted message:** sr 40133 kab hoga please batao
- **Ops action:** Verified future scheduled visit — ready for 1-click agent approval.
- **Proposed draft (human approval required):**
```text
Namaste,

Aapke Microwave service request SR-40133 ki visit 14 Dec 2026 ko 14:00-17:00 ke beech scheduled hai.

Agar aapko slot change karna ho toh please reply karein.

Regards,
Kelvin Home Appliances Support
```

## P3 — Non-Support Filtered / Routed Out (2)

### `m06` (09:20) — Invoice 2291 – payment reminder
- **Route:** `accounts_payable` | **Ref:** `none` (`no_reference`) | **Lang:** `en` | **Flags:** `non_customer_vendor_ap`
- **Reason:** B2B vendor overdue invoice reminder — not a customer support request.
- **Redacted message:** Dear team, this is a reminder that invoice 2291 for compressor spares (Lot 14) is overdue by 21 days. Kindly arrange payment. Regards, Accounts, Sharma Cooling Components Pvt Ltd.
- **Ops action:** Forward to Accounts Payable / Finance.

### `m16` (12:48) — Partnership
- **Route:** `archive_spam` | **Ref:** `none` (`no_reference`) | **Lang:** `en` | **Flags:** `b2b_sales_spam`
- **Reason:** Unsolicited B2B sales pitch.
- **Redacted message:** Hi, we run an AI customer support platform used by 200+ brands. Would love 15 minutes to show you how we can cut your ticket volume by 60%.
- **Ops action:** Archive / ignore; do not reply.

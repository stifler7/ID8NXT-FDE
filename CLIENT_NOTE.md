# Note to Kelvin Home Appliances — Inbox Triage & Assisted Replies

**To:** Head of Customer Operations, Kelvin Home Appliances  
**Subject:** What we can ship Monday (and where we should hold back)

You asked for AI to auto-reply to ~1,800 weekly support emails by Monday using Thursday's inbox and the 7:00 AM ticket export. After running all 24 emails against that export, **I built a draft-only triage and reply assistant your 3 agents can use Monday—with auto-send OFF for Week 1.**

### Where I'm pushing back
1. **Blind auto-replies on Monday will harm customers.** Five of 24 emails (20.8%) were urgent escalations where auto-replies would backfire: a burning-plastic microwave smell (`m11`), a consumer-forum threat after a third failed leak repair on a closed ticket (`m03`), a technician accused of rudeness and demanding ₹500 cash (`m20`), and repeated same-day follow-ups on a missing technician (`m07`, `m15`).
2. **Do not send the raw inbox to an LLM.** Email `m08` contains a customer's 12-digit Aadhaar number in plain text, and `m03` contains a phone number. PII must be redacted *before* any model call—and we should verify whether technicians should ask for Aadhaar over email.
3. **The 7:00 AM export cannot answer every email.** Refunds (`KH-77821`, `KH-77960`) live in a separate order system; cancellations (`m13`) need a live write before confirming; `SR-40160` (`m21`) is missing from the 7:00 AM snapshot; same-day visits (`SR-40112`) lack live technician ETA; and new installation bookings (`m23`) need an approved link.

### What I built and Thursday's 24-message results
`python run.py` redacts PII first, tracks repeat follow-ups, pins urgent cases to the top, filters noise, and drafts grounded English/Hinglish replies strictly from verified ticket fields (**0 auto-sent in Week 1**):

- **5 `P0_ESCALATE` (20.8%):** Safety hazard, legal threat, misconduct/bribery, and repeat same-day no-shows. Escalated immediately; no draft generated.
- **8 `P1_HUMAN_ACTION` (33.3%):** Refunds, cancellation write, Aadhaar/document review, unassigned ticket (`m04`, Hinglish holding draft), same-day dispatch check, missing stale-export ticket, and installation booking.
- **9 `P2_DRAFT_READY` (37.5%):** 9 grounded drafts for 1-click approval—7 verified future scheduled visits (including Hinglish `m24` and duplicate `m22`), 1 `awaiting_part` update (`m10`), and 1 clarification for a 4-digit ticket typo (`m14`).
- **2 `P3_NON_SUPPORT` (8.3%):** Overdue vendor invoice routed to Accounts (`m06`) and cold sales pitch archived (`m16`).

This pre-drafts or filters **11 of 24 emails (45.8%)** on day one while keeping all 5 urgent cases at the top.

### Next steps & 3 questions before Monday
- **Week 1:** Draft-only shadow mode; agents approve, edit, or reject in one click to measure edit rates and build trust.
- **Week 2–3:** Connect a live read-only field-service API (fixing the 7:00 AM gap), then enable auto-send *only* for verified future scheduled-visit lookups once edit rates stay below 5%.

**Three questions before Monday:**
1. Which helpdesk and field-service tools do you use, and can we get read-only ticket API access plus draft creation?
2. Can you share your official installation booking link and confirm policy on technicians requesting Aadhaar or cash?
3. During Week 1, can one agent spend 10 minutes daily tagging bad drafts so we tune before enabling auto-send?

# KI-Büroassistent Demo (Projekt 3035858) — Spec

## Goal
Build a working demo of the phone/voice AI intake assistant described in the Angebot (Projekt-ID 3035858, Immobilienmakler/Hausverwaltungen) to show Frank Janetschek a live prototype: someone calls a real phone number or opens a web link, describes their grievance by voice, the AI asks a few clarifying questions, extracts structured notes, and logs a record into a live CRM. It runs on the proposal's own tech stack for pitch credibility, kept cheap to run, and hardened against bot abuse since it's reachable outside your own network for the pitch.

## In scope
- Real inbound phone number (via a SIP trunk provider, e.g. Telnyx or sipgate) wired into self-hosted LiveKit
- Web-based click-to-talk link (browser mic) as a second entry point, gated by CAPTCHA on an unlisted URL
- Bilingual voice conversation (German and English) — STT and TTS via Deepgram, LLM via Azure OpenAI (GPT-4o / GPT-4o-mini)
- One conversational flow: grievance intake → up to ~3 AI-driven clarifying questions for whatever's missing → structured extraction (caller name, phone, property/unit [fictional demo data], issue description, urgency)
- Photo capture of the issue: AI asks the caller/visitor for a photo; web visitors can attach one anytime during the session via an always-visible upload control, phone callers get an SMS with a short-lived, single-use upload link near the end of the call
- Vision commentary on submitted photos via GPT-4o vision (already in the stack): the AI describes what it sees, spoken back on the call when the photo arrives in time, and always written into the CRM note
- Urgency-triggered human-in-the-loop stub: calls assessed "urgent" send an email notification to a configured "on-call" address and are flagged as escalated
- Live CRM logging: each call creates/updates a HubSpot (free tier) contact plus a note/ticket with the structured fields, transcript summary, and any submitted photos
- Caller-ID allowlist on the phone number — only pre-registered numbers (yours, Frank's, test phones) reach the AI; everyone else gets a polite reject
- Per-call duration cap and basic rate limiting on both channels, as a cost backstop even for allowlisted/legitimate callers
- Self-hosted on a single lightweight VPS via Docker Compose (not AWS)
- Setup guidance for every required third-party account/service, since none currently exist

## Out of scope
- The proposal's full 5-use-case / 4-emergency-scenario taxonomy — this demo is one flow
- Real CRM/ERP integration beyond HubSpot; no PostgreSQL system-of-record beyond operational logging
- Multi-tenancy or user/auth management beyond the web link's CAPTCHA gate
- Calendar integration, WhatsApp notifications, billing/usage metering (same exclusions as the proposal's Phase 1)
- Call audio recording/storage (transcript text + extracted fields only)
- Production-grade reliability, monitoring, or SLAs — this is a pitch demo, not the priced Phase 1 deliverable

## Context
- Mirrors the stack from Angebot Projekt 3035858: LiveKit (self-hosted, Agents+SIP) for telephony, Deepgram for STT/TTS, Azure OpenAI GPT-4o/mini for orchestration, Docker containers — but on one VPS instead of AWS ECS Fargate, since this is a demo, not the priced Phase 1 scope.
- Target domain: Immobilienmakler/Hausverwaltung grievance intake (e.g., "Heizung defekt in Einheit 4B"), using fictional demo property/tenant data — never real client data.
- No accounts exist yet for any required service; setup is part of the work.

## Interface / contract
**Phone channel:** caller dials the demo number → LiveKit SIP session → caller ID checked against the allowlist → if allowed, AI opens the conversation in the caller's spoken language.

**Web channel:** visitor opens the unlisted demo link → completes CAPTCHA → browser mic connects to LiveKit → same conversation flow.

**Conversation flow:** AI greets → caller explains the grievance → AI asks up to ~3 follow-up questions to fill in missing fields (property/unit, urgency, callback contact) → AI confirms what it captured → call ends.

**Output record (per call), pushed to HubSpot:**
- Contact: caller name, phone number (if available)
- Note/ticket: property/unit, issue description, urgency (low/medium/urgent), transcript summary, timestamp, escalated flag, attached photo(s) with the AI's written description of each

**Escalation stub:** urgency = urgent → email sent to a configured address with the call summary.

**Photo capture:**
- *Web:* an upload/camera control is visible for the whole session; when a photo lands, the AI analyzes it with GPT-4o vision and, if the call is still active, speaks a short description back before continuing; the description and image are attached to the ticket regardless.
- *Phone:* near the end of the call the AI verbally asks for a photo and confirms an SMS is being sent; the SMS contains a single-use, short-lived link to a plain upload page tied to that specific call. Since the call is typically over by the time the photo arrives, the AI's commentary is written into the ticket only (no way to speak it back on a closed call).

## Behavior & edge cases
- Unregistered caller ID on the phone line → polite rejection message; call never reaches the LLM, so no STT/LLM cost is incurred
- Web visitor fails the CAPTCHA → mic never connects
- Call/session exceeds the duration cap → AI wraps up and ends the call gracefully rather than being cut off mid-sentence
- Caller doesn't provide enough info after the follow-ups → note is logged with whatever was captured, marked "incomplete," rather than looping indefinitely
- HubSpot API failure → the call still completes for the caller; the failure is logged locally so nothing silently disappears
- Speech outside German/English → best-effort in whichever of the two the AI detects; no support for other languages
- Caller doesn't send a photo (phone) or never uses the upload control (web) → note is logged without a photo, not blocked on it
- Photo count/size exceeds the cap → additional/oversized uploads are rejected with a clear message rather than silently dropped or processed anyway
- Non-image file uploaded → rejected with a clear message, not passed to the vision model
- SMS upload link used after expiry or a second time → rejected; the caller would need a fresh link (not offered automatically, to avoid an easy re-use/abuse path)
- Photo arrives after a phone call has already ended → still processed and attached to the existing ticket asynchronously, just without spoken commentary

## Non-functional requirements
- Target running cost: roughly €50–100/month at demo-scale usage (a handful of pitch/test calls — nowhere near the proposal's 500 calls/month assumption), driven mainly by the VPS, SIP number/minutes, per-minute STT/TTS/LLM costs, and now vision-model calls and outbound SMS for the phone photo flow
- Hosting: single VPS (e.g. Hetzner/DigitalOcean), Docker Compose — no Kubernetes, no managed AWS services
- Abuse/cost protection: caller-ID allowlist (phone), CAPTCHA + unlisted URL (web), per-call duration cap, basic rate limiting, plus a per-call photo cap (count and file size) and single-use/short-lived SMS upload links. No hard auto-kill-switch (budget answer was "some room"), but a spend alert is worth wiring up
- Bilingual: German and English, detected/selected per call
- Outbound SMS capability needed (either the SIP trunk provider or a separate provider like Twilio) — an additional account/cost line beyond what was scoped before this change

## Acceptance criteria
- Calling the demo number from an allowlisted phone connects to the AI, which converses in German or English
- Calling from a non-allowlisted number is rejected without reaching the AI
- Opening the web link, passing the CAPTCHA, and speaking to the AI produces the same conversation experience
- After a completed call, a corresponding contact + note appears in HubSpot with the structured fields and a transcript summary
- Marking a call "urgent" during the flow triggers the escalation email
- A call left running past the duration cap is ended by the system rather than continuing indefinitely
- On the web channel, uploading a photo during the call produces a spoken AI comment on it plus a written description on the ticket
- On the phone channel, requesting a photo results in an SMS with a working upload link; a photo submitted through it is analyzed and attached to the right ticket with a written description
- An expired or reused SMS upload link is rejected
- Uploading more photos than the cap, or an oversized/non-image file, is rejected with a clear message
- Estimated monthly cost at demo-scale usage is reviewed and falls within the ~€50–100/month target

## Open assumptions
- TTS provider: Deepgram Aura chosen for both languages (rather than Azure TTS) to minimize the number of vendor accounts — the proposal allows either; flag if Azure TTS is preferred instead. **Update from M1 implementation:** this turned out not to be possible — Deepgram Aura has no German voices at all, so German calls use Azure OpenAI TTS instead (see agent/providers.py). English calls still use Deepgram Aura.
- No dedicated PostgreSQL system-of-record is built; HubSpot is the primary store for demo purposes, with local logging only for operational failures. (The real proposal's architecture uses Postgres as the canonical store — this is a deliberate simplification for demo scope.)
- Fictional/demo property and tenant data only; no real client data is used or requested.
- Data retention: demo transcripts are not intentionally retained beyond what HubSpot stores; no formal GDPR review is in scope (pre-contract demo, not the Phase 1 deliverable) — but real personal data from real callers should still be avoided.
- Azure OpenAI access may require an application/approval step depending on current Microsoft policy — flagged as a setup risk to confirm once account setup begins.
- Because no accounts exist yet for the VPS, SIP trunk provider, Deepgram, Azure OpenAI, HubSpot, or a CAPTCHA provider (e.g. Cloudflare Turnstile, free), initial signup/provisioning work is a prerequisite before the system can go live end-to-end — even though there's no fixed deadline.
- "A few clarifying questions" is implemented as up to ~3 AI-driven follow-ups, only for fields the caller didn't already volunteer.
- Photo cap defaults to 3 photos per call, a few MB each (exact numbers tunable) — flag if different limits are wanted.
- SMS upload link defaults to a short expiry (e.g. 30–60 minutes) and single use, tied to that specific call's ticket — flag if a different window is wanted.
- Photos are stored as HubSpot ticket/note attachments rather than a separate storage bucket, keeping everything in one place for the demo; revisit if photo volume or size makes that impractical.
- SMS sending will use whichever of the SIP trunk provider or a dedicated provider (e.g. Twilio) turns out simplest during setup — an extra account/cost line not in the original spec.

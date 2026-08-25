# Voice AI intake demo — Projekt 3035858

A working demo of the phone/voice AI office assistant proposed for
Projekt-ID 3035858 (KI-basierter Büroassistent für Immobilienmakler und
Hausverwaltungen): someone calls a phone number or opens a web link,
describes a grievance out loud, the AI asks a few clarifying questions,
extracts structured notes, and logs a record into a CRM.

It deliberately runs on a stripped-down version of the real proposal's stack
— self-hosted LiveKit for telephony, Deepgram for speech-to-text, Azure
OpenAI for the LLM — on a single VPS instead of AWS ECS/Fargate, since this
is a pitch demo, not the priced Phase 1 deliverable. See [spec.md](spec.md)
for the reasoning behind every scope decision (channels, CRM choice, abuse
protection, photo handling, etc.) — it was worked out with Claude via the
`/grill-me` skill before any code was written.

## Architecture

```
   caller (phone)                 visitor (browser)
        |                                |
        v                                v
  LiveKit SIP  ------------------>  livekit-client
        \                              /
         \                            /
          v                          v
              LiveKit server (self-hosted)
                        |
                        v
              agent/ (Python worker)
        Deepgram STT -> Azure OpenAI LLM -> TTS
       (Deepgram Aura EN / Azure OpenAI TTS DE)
                        |
                        v
              backend/ (FastAPI control plane)
          token issuance, call store, (soon: HubSpot,
             escalation email, photo uploads)
                        |
                        v
              frontend/ (React) — "recent calls" view,
              temporary stand-in for the real CRM
```

`shared/` holds the code both `agent` and `backend` need — the `CallRecord`
data model and `Settings` — kept dependency-light so it's easy to unit test
and easy to vendor into either service's Docker image.

## Milestone status

This is being built incrementally; each milestone is a separate patch/PR.
"Wired in" means real code exists and is tested (where testable without a
live phone call); "not yet" means `shared/config.py` already has the
settings for it, but nothing uses them yet.

| # | Milestone | Status |
|---|---|---|
| M0 | Repo scaffolding | ✅ this patch |
| M1 | Voice vertical slice (web channel) | ✅ this patch — conversation logic + LiveKit wiring done; needs real Deepgram/Azure OpenAI credentials to actually run a call |
| M2 | Structured extraction + HubSpot CRM logging | ⏳ not yet — the backend has a temporary in-memory "recent calls" list standing in for it |
| M3 | Caller-ID allowlist, web CAPTCHA gate, duration cap, rate limiting | ⏳ not yet — the "Start Demo Call" button and phone line are currently open to anyone |
| M4 | Photo capture (web upload + SMS link) + GPT-4o vision commentary | ⏳ not yet |
| M5 | Emergency escalation email stub + real SIP trunk wiring | ⏳ not yet — `agent/main.py` detects a SIP participant but no SIP trunk is provisioned |

**Until M3 lands, do not point a real phone number or a public URL at this
stack** — there's no bot/abuse protection yet.

## Implementation notes worth knowing

- **Deepgram Aura has no German voices.** Checked against the live model
  list while building this (every `aura*` model name ends in `-en`). English
  calls use Deepgram Aura; German calls use Azure OpenAI TTS instead. See
  `agent/providers.py`.
- **No fake STT/TTS/LLM plugins.** LiveKit's plugin base classes are
  streaming interfaces with a real internal contract; half-faking them would
  look like it works and then fail in confusing ways mid-call. A real voice
  session always needs real Deepgram + Azure OpenAI credentials. For
  developing/testing the conversation design without them, use
  `agent/text_harness.py` (needs only an Azure OpenAI key — no LiveKit, no
  Deepgram, no phone number).
- **HubSpot association type IDs** (in the M2 patch, not yet in this one)
  will need double-checking against HubSpot's current Associations API docs
  before relying on them — those numeric IDs aren't the kind of thing to
  guess with confidence.

## Setup

```sh
./setup.sh          # installs backend/agent/frontend deps, creates .env
```

Then edit `.env` with at least `DEEPGRAM_API_KEY` and the `AZURE_OPENAI_*`
values (see `.env.example` for where to get each one and what's optional at
this milestone).

### Run everything with Docker Compose

```sh
docker compose up --build
```

This starts a self-hosted LiveKit server, the backend, the agent worker, and
the frontend (http://localhost:3000). The LiveKit dev credentials in
`infrastructure/livekit.yaml` and `.env.example` already match each other —
only change them before deploying somewhere reachable from the internet.

### Run services individually (no Docker)

```sh
# terminal 1: LiveKit server
docker run --rm -p 7880:7880 -p 7881:7881 -p 50000-50100:50000-50100/udp \
  -v $(pwd)/infrastructure/livekit.yaml:/etc/livekit.yaml \
  livekit/livekit-server --config /etc/livekit.yaml

# terminal 2: backend
cd backend && poetry run uvicorn backend.main:app --reload --port 8001

# terminal 3: agent worker
cd agent && poetry run python -m agent.main dev

# terminal 4: frontend
cd frontend && npm start
```

### Try the conversation without any voice/telephony setup

```sh
cd agent && poetry run python -m agent.text_harness
```

Needs only `AZURE_OPENAI_ENDPOINT` / `AZURE_OPENAI_API_KEY` /
`AZURE_OPENAI_DEPLOYMENT`. Type as the caller; the real model runs the real
conversation design (including the `record_field`/`mark_urgent` tools) over
plain text, and prints the CRM-note summary when you end the call.

## Testing

```sh
# from the repo root, with either the agent or backend poetry venv active
# (both installed pytest as a dev dependency)
PYTHONPATH=. pytest shared/tests agent/tests backend/tests
```

All of `shared/` and the pure conversation/extraction logic in `agent/` and
`backend/` is unit tested with no network calls and no LiveKit room needed.
What isn't (and can't easily be, outside a real call): the actual audio
pipeline, real Deepgram/Azure OpenAI responses, and SIP telephony — those
need a live smoke test against real credentials once M3's abuse protections
are in place.

## Cost & abuse protection (target, once M3/M4 land)

- Phone: caller-ID allowlist — only pre-registered numbers reach the AI
- Web: CAPTCHA + an unlisted URL before the mic connects
- Both: a per-call duration cap and basic per-caller rate limiting
- Photos: capped count/size per call, single-use short-lived SMS upload links
- Target running cost: roughly €50–100/month at demo-scale usage

None of this is implemented yet in this patch (M0/M1) — see the milestone
table above.

## Repo layout

```
shared/     data model (CallRecord) + config, used by agent and backend
agent/      LiveKit voice worker: conversation design, provider wiring
backend/    FastAPI control plane: token issuance, call store, (soon) CRM/email/SMS/photos
frontend/   React app: "Start Demo Call" button + temporary calls view
infrastructure/livekit.yaml   self-hosted LiveKit server config
docker-compose.yml            the whole stack for local dev / the demo VPS
```

## License

MIT — see [LICENSE](LICENSE).

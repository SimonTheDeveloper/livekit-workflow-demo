"""Shared code used by both the `agent` (LiveKit voice worker) and `backend`
(FastAPI control plane) services.

Kept dependency-light and framework-agnostic on purpose: nothing in here should
import `livekit.agents` or `fastapi`, so it stays easy to unit test in isolation
and easy to vendor into either service's Docker image.
"""

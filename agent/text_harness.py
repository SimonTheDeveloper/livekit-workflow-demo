"""Exercise the real grievance-intake conversation design over plain text,
using the real Azure OpenAI model — no LiveKit room, no audio, no phone
number, no Deepgram key needed.

This is deliberately the cheapest way to iterate on / demo the conversation
itself: it needs only AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and
AZURE_OPENAI_DEPLOYMENT. Run it with:

    python -m agent.text_harness

Type as the caller; Ctrl-D (or "quit") ends the call and prints the CRM
summary that would have been sent. This intentionally reimplements a small,
plain chat-completions tool-calling loop rather than going through
`livekit.agents.AgentSession` — AgentSession is built around a live room and
audio tracks, which a text harness doesn't have.
"""
from __future__ import annotations

import json
import sys

from openai import AzureOpenAI

from agent.conversation import INSTRUCTIONS, mark_urgent_on, record_field_on, summarize_for_crm
from shared.config import get_settings
from shared.models import CallRecord, Channel

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "record_field",
            "description": "Record one piece of structured information learned from the caller.",
            "parameters": {
                "type": "object",
                "properties": {
                    "field": {
                        "type": "string",
                        "enum": ["caller_name", "property_unit", "issue_description", "urgency"],
                    },
                    "value": {"type": "string"},
                },
                "required": ["field", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mark_urgent",
            "description": "Flag this call as urgent, triggering a human-in-the-loop escalation.",
            "parameters": {
                "type": "object",
                "properties": {"reason": {"type": "string"}},
                "required": ["reason"],
            },
        },
    },
]


def _dispatch_tool_call(record: CallRecord, name: str, arguments: dict) -> str:
    if name == "record_field":
        return record_field_on(record, arguments["field"], arguments["value"])
    if name == "mark_urgent":
        return mark_urgent_on(record, arguments["reason"])
    return f"Unknown tool '{name}'."


def main() -> None:
    settings = get_settings()
    if not (settings.azure_openai_endpoint and settings.azure_openai_api_key):
        print(
            "AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY must be set to run the "
            "text harness (see .env.example). This is the one credential you need "
            "to try the conversation design without a phone/LiveKit/Deepgram setup.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    client = AzureOpenAI(
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_api_version,
    )

    record = CallRecord(call_id="text-harness", channel=Channel.WEB)
    messages = [{"role": "system", "content": INSTRUCTIONS}]

    print("Grievance intake text harness. Type as the caller; 'quit' or Ctrl-D to end the call.\n")
    while True:
        try:
            caller_line = input("caller> ").strip()
        except EOFError:
            break
        if caller_line.lower() in {"quit", "exit"}:
            break
        if not caller_line:
            continue

        messages.append({"role": "user", "content": caller_line})

        while True:
            response = client.chat.completions.create(
                model=settings.azure_openai_deployment,
                messages=messages,
                tools=TOOL_SCHEMAS,
            )
            choice = response.choices[0]
            messages.append(choice.message.model_dump(exclude_none=True))

            if not choice.message.tool_calls:
                print(f"agent> {choice.message.content}\n")
                break

            for call in choice.message.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                result = _dispatch_tool_call(record, call.function.name, args)
                messages.append(
                    {"role": "tool", "tool_call_id": call.id, "content": result}
                )
            # Loop again so the model can respond after seeing tool results.

    print("--- call ended ---")
    print(summarize_for_crm(record))


if __name__ == "__main__":
    main()

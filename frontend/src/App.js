import React, { useCallback, useEffect, useState } from "react";
import { Room, RoomEvent } from "livekit-client";
import "./App.css";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "http://localhost:8001";

/**
 * NOTE on scope (see README.md's milestone table):
 *  - No CAPTCHA gate yet in front of the "Start Demo Call" button — that's
 *    M3. Anyone with this page can start a call right now, which is fine for
 *    local dev but not for anything put on the open internet.
 *  - No photo upload control yet — that's M4.
 *  - The "Recent calls" list below is a temporary stand-in for the real
 *    HubSpot CRM view; it reads the backend's in-memory call store, not
 *    HubSpot (that wiring lands in M2).
 */
function App() {
  const [connectionState, setConnectionState] = useState("idle"); // idle | connecting | connected | error
  const [errorMessage, setErrorMessage] = useState("");
  const [calls, setCalls] = useState([]);

  const refreshCalls = useCallback(() => {
    fetch(`${BACKEND_URL}/api/calls`)
      .then((res) => res.json())
      .then(setCalls)
      .catch(() => {
        /* backend not reachable yet; the next poll will retry */
      });
  }, []);

  useEffect(() => {
    refreshCalls();
    const interval = setInterval(refreshCalls, 4000);
    return () => clearInterval(interval);
  }, [refreshCalls]);

  const startCall = async () => {
    setConnectionState("connecting");
    setErrorMessage("");
    try {
      const tokenResp = await fetch(`${BACKEND_URL}/api/token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ display_name: "Web caller" }),
      });
      if (!tokenResp.ok) {
        throw new Error(`token request failed: ${tokenResp.status}`);
      }
      const { token, livekit_url: livekitUrl } = await tokenResp.json();

      const room = new Room();
      room.on(RoomEvent.Disconnected, () => setConnectionState("idle"));

      await room.connect(livekitUrl, token);
      await room.localParticipant.setMicrophoneEnabled(true);

      setConnectionState("connected");
    } catch (err) {
      console.error(err);
      setErrorMessage(err.message || String(err));
      setConnectionState("error");
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Report an issue</h1>
        <p>
          Describe your grievance out loud and the assistant will ask a few
          follow-up questions.
        </p>

        <button onClick={startCall} disabled={connectionState === "connecting" || connectionState === "connected"}>
          {connectionState === "connected" ? "Call connected" : "Start demo call"}
        </button>

        {connectionState === "error" && <p className="App-error">{errorMessage}</p>}

        <section className="App-calls">
          <h2>Recent calls (temporary local view — HubSpot lands in M2)</h2>
          {calls.length === 0 && <p>No calls yet.</p>}
          <ul>
            {calls.map((call) => (
              <li key={call.call_id} className="App-call-row">
                <strong>{call.caller_name || "Unknown caller"}</strong>
                {" — "}
                {call.property_unit || "no property recorded"}
                {" — "}
                <span className={`urgency urgency-${call.urgency || "unknown"}`}>
                  {call.urgency || "unknown urgency"}
                </span>
                {call.incomplete && <span className="App-incomplete-badge">incomplete</span>}
                <div className="App-call-issue">{call.issue_description}</div>
              </li>
            ))}
          </ul>
        </section>
      </header>
    </div>
  );
}

export default App;

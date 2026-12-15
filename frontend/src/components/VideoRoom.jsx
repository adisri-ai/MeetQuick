import { useState, useCallback } from "react";
import {
  LiveKitRoom,
  VideoConference,
  useDataChannel,
} from "@livekit/components-react";
import "@livekit/components-styles";
import { apiClient } from "../services/apiClient";

function SessionWorkspace({ session, stage, setStage, brief, setBrief }) {
  const [notes, setNotes] = useState("");
  const [escalating, setEscalating] = useState(false);

  const onDataReceived = useCallback(
    (msg) => {
      try {
        const decoded = JSON.parse(new TextDecoder().decode(msg.payload));
        if (decoded.type === "ESCALATED") {
          setStage("ESCALATED");
          setBrief(decoded.brief || "");
        } else if (decoded.type === "NOTES_SYNC") {
          setNotes(decoded.text);
        }
      } catch {
        // Ignore non-JSON packets
      }
    },
    [setStage, setBrief]
  );

  const { send } = useDataChannel(onDataReceived);

  const handleNotesChange = (e) => {
    const updated = e.target.value;
    setNotes(updated);
    const payload = new TextEncoder().encode(
      JSON.stringify({ type: "NOTES_SYNC", text: updated })
    );
    send(payload, { reliable: true });
  };

  const handleManualEscalate = async () => {
    if (!session.ticketId) return;
    setEscalating(true);
    try {
      const summary =
        session.problemDescription ||
        "Client requested direct human consultant handoff.";
      await apiClient.escalateTicket(session.ticketId, summary);
      setStage("ESCALATED");
      setBrief(summary);
    } catch (err) {
      alert(err.message);
    } finally {
      setEscalating(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginBottom: "10px" }}>
      <div
        style={{
          padding: "12px 16px",
          borderRadius: "8px",
          background: stage === "AI_TRIAGE" ? "#eef6ff" : "#ecfdf5",
          border: "1px solid #cbd5e1",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "10px",
        }}
      >
        <div>
          <strong>
            {stage === "AI_TRIAGE"
              ? "Stage 1: AI Voice Triage Active"
              : "Stage 2: Escalated — Human Consultant Live / Joining"}
          </strong>
          {brief && (
            <p style={{ margin: "6px 0 0", fontSize: "0.9rem", color: "#334155" }}>
              <strong>Handoff Brief:</strong> {brief}
            </p>
          )}
        </div>

        {session.role === "client" && stage === "AI_TRIAGE" && (
          <button
            onClick={handleManualEscalate}
            disabled={escalating}
            style={{
              padding: "8px 14px",
              borderRadius: "6px",
              border: "none",
              background: "#0f172a",
              color: "#fff",
              cursor: "pointer",
              fontWeight: 600,
            }}
          >
            {escalating ? "Requesting Expert..." : "Request Human Consultant Now"}
          </button>
        )}
      </div>

      {/* Real-Time Collaborative Notes over WebRTC RTCDataChannel */}
      <div
        style={{
          padding: "10px 14px",
          borderRadius: "8px",
          background: "#f8fafc",
          border: "1px solid #e2e8f0",
        }}
      >
        <label
          style={{
            display: "block",
            fontSize: "0.85rem",
            fontWeight: 600,
            marginBottom: "6px",
            color: "#334155",
          }}
        >
          Live Shared Session Notes & Action Items (Synced via WebRTC DataChannel)
        </label>
        <textarea
          rows={3}
          value={notes}
          onChange={handleNotesChange}
          placeholder="Type action items, links, or key takeaways here — syncs live with the other participant..."
          style={{
            width: "100%",
            padding: "8px",
            borderRadius: "6px",
            border: "1px solid #cbd5e1",
            fontFamily: "inherit",
            boxSizing: "border-box",
          }}
        />
      </div>
    </div>
  );
}

export function VideoRoom({ session, onLeave }) {
  const [stage, setStage] = useState(
    session.role === "consultant" ? "ESCALATED" : "AI_TRIAGE"
  );
  const [brief, setBrief] = useState(session.aiBrief || "");

  const handleDisconnect = async () => {
    if (session.ticketId) {
      try {
        await apiClient.resolveTicket(session.ticketId);
      } catch {
        // Ignore if already resolved by the other participant
      }
    }
    onLeave();
  };

  return (
    <div style={{ height: "88vh", display: "flex", flexDirection: "column" }}>
      <LiveKitRoom
        serverUrl={session.livekit_url}
        token={session.token}
        connect={true}
        audio={true}
        video={session.role === "consultant"}
        onDisconnected={handleDisconnect}
        data-lk-theme="default"
        style={{ flex: 1, display: "flex", flexDirection: "column" }}
      >
        <SessionWorkspace
          session={session}
          stage={stage}
          setStage={setStage}
          brief={brief}
          setBrief={setBrief}
        />
        <div style={{ flex: 1, minHeight: 0 }}>
          <VideoConference />
        </div>
      </LiveKitRoom>
    </div>
  );
}
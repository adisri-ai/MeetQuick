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

  const isTriage = stage === "AI_TRIAGE";

  return (
    <>
      <div className={`stage-banner ${isTriage ? "ai" : "escalated"}`}>
        <div>
          <span className={`badge ${isTriage ? "badge-ai" : "badge-live"}`}>
            <span className="pulse-dot" />
            {isTriage
              ? "Stage 1 • AI Voice Intake"
              : "Stage 2 • Human Consultant Handoff"}
          </span>
          {brief && (
            <p style={{ margin: "8px 0 0", fontSize: "0.9rem", color: "var(--text-primary)" }}>
              <strong>Handoff Brief:</strong> {brief}
            </p>
          )}
        </div>

        {session.role === "client" && isTriage && (
          <button
            className="btn btn-dark"
            onClick={handleManualEscalate}
            disabled={escalating}
          >
            {escalating ? "Requesting Expert..." : "Request Human Consultant Now"}
          </button>
        )}
      </div>

      <div className="room-grid">
        <div className="video-stage">
          <VideoConference />
        </div>

        <aside className="notes-panel">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <strong style={{ fontSize: "0.95rem" }}>Shared Session Notes</strong>
            <span className="badge badge-domain">Live P2P Sync</span>
          </div>
          <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: "4px 0 0" }}>
            Synced instantaneously over WebRTC DataChannel.
          </p>
          <textarea
            className="textarea-field"
            value={notes}
            onChange={handleNotesChange}
            placeholder="Capture action items, links, and next steps together..."
          />
        </aside>
      </div>
    </>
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
    <LiveKitRoom
      serverUrl={session.livekit_url}
      token={session.token}
      connect={true}
      audio={true}
      video={session.role === "consultant"}
      onDisconnected={handleDisconnect}
      data-lk-theme="default"
      className="room-shell"
    >
      <SessionWorkspace
        session={session}
        stage={stage}
        setStage={setStage}
        brief={brief}
        setBrief={setBrief}
      />
    </LiveKitRoom>
  );
}
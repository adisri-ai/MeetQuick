import { useEffect, useState } from "react";
import {
  LiveKitRoom,
  VideoConference,
  useDataChannel,
} from "@livekit/components-react";
import "@livekit/components-styles";

function SessionStageBanner({ role, initialBrief }) {
  const [stage, setStage] = useState(role === "consultant" ? "IN_CALL" : "AI_TRIAGE");
  const [brief, setBrief] = useState(initialBrief || "");

  useDataChannel((msg) => {
    try {
      const payload = JSON.parse(new TextDecoder().decode(msg.payload));
      if (payload.type === "ESCALATED") {
        setStage("ESCALATED");
        setBrief(payload.brief);
      }
    } catch {
      // Ignore non-JSON data messages
    }
  });

  return (
    <div style={{ padding: "12px", background: "#1e293b", color: "#f8fafc", borderRadius: "8px", marginBottom: "12px" }}>
      <strong>
        {stage === "AI_TRIAGE" && "Stage 1: Live Voice AI Intake (Speak with our AI specialist)"}
        {stage === "ESCALATED" && "Escalated: Connecting you to a live human consultant (Stay on the line)"}
        {stage === "IN_CALL" && "Stage 2: Live Human Consultation"}
      </strong>
      {brief && (
        <p style={{ marginTop: "8px", fontSize: "0.9rem", color: "#cbd5e1" }}>
          <strong>AI Consultant Brief:</strong> {brief}
        </p>
      )}
    </div>
  );
}

export function VideoRoom({ serverUrl, token, role, aiBrief, onDisconnected }) {
  return (
    <div style={{ height: "80vh", width: "100%" }}>
      <LiveKitRoom
        video={role === "consultant"}
        audio={true}
        token={token}
        serverUrl={serverUrl}
        data-lk-theme="default"
        onDisconnected={onDisconnected}
      >
        <SessionStageBanner role={role} initialBrief={aiBrief} />
        <VideoConference />
      </LiveKitRoom>
    </div>
  );
}
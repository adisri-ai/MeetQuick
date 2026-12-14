import { useState } from "react";
import { TicketIntakeForm } from "./components/TicketIntakeForm";
import { ConsultantQueue } from "./components/ConsultantQueue";
import { VideoRoom } from "./components/VideoRoom";

export default function App() {
  const [view, setView] = useState("client");
  const [activeSession, setActiveSession] = useState(null);

  if (activeSession) {
    return (
      <div style={{ padding: "20px" }}>
        <VideoRoom
          serverUrl={activeSession.livekit_url}
          token={activeSession.token}
          role={activeSession.role}
          aiBrief={activeSession.aiBrief}
          onDisconnected={() => setActiveSession(null)}
        />
      </div>
    );
  }

  return (
    <div style={{ padding: "24px", fontFamily: "system-ui, sans-serif" }}>
      <div style={{ display: "flex", gap: "12px", marginBottom: "24px" }}>
        <button onClick={() => setView("client")}>Client Portal</button>
        <button onClick={() => setView("consultant")}>Consultant Portal</button>
      </div>

      {view === "client" ? (
        <TicketIntakeForm onJoinSession={setActiveSession} />
      ) : (
        <ConsultantQueue onJoinSession={setActiveSession} />
      )}
    </div>
  );
}
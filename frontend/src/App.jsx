import { useState } from "react";
import { TicketIntakeForm } from "./components/TicketIntakeForm";
import { ConsultantQueue } from "./components/ConsultantQueue";
import { VideoRoom } from "./components/VideoRoom";

export default function App() {
  const [view, setView] = useState("client");
  const [activeSession, setActiveSession] = useState(null);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-logo">MQ</div>
          <div>
            <span className="brand-title">MeetQuick</span>
            <span className="brand-subtitle">AI-to-Human Live Advisory</span>
          </div>
        </div>

        {!activeSession ? (
          <nav className="role-tabs" aria-label="Portal Mode">
            <button
              className={`role-tab ${view === "client" ? "active" : ""}`}
              onClick={() => setView("client")}
            >
              Client Portal
            </button>
            <button
              className={`role-tab ${view === "consultant" ? "active" : ""}`}
              onClick={() => setView("consultant")}
            >
              Consultant Desk
            </button>
          </nav>
        ) : (
          <span className="badge badge-live">
            <span className="pulse-dot" />
            Live Session Active
          </span>
        )}
      </header>

      {activeSession ? (
        <VideoRoom
          session={activeSession}
          onLeave={() => setActiveSession(null)}
        />
      ) : (
        <main className="main-container">
          {view === "client" ? (
            <TicketIntakeForm onJoinSession={setActiveSession} />
          ) : (
            <ConsultantQueue onJoinSession={setActiveSession} />
          )}
        </main>
      )}
    </div>
  );
}
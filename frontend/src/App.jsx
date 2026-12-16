import { useState, useEffect } from "react";
import { apiClient } from "./services/apiClient";
import { AuthHome } from "./components/AuthHome";
import { TicketIntakeForm } from "./components/TicketIntakeForm";
import { ConsultantQueue } from "./components/ConsultantQueue";
import { VideoRoom } from "./components/VideoRoom";

export default function App() {
  const [user, setUser] = useState(null);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [activeSession, setActiveSession] = useState(null);

  // Restore session from JWT on refresh
  useEffect(() => {
    const token = apiClient.getToken();
    if (!token) {
      setBootstrapping(false);
      return;
    }
    apiClient
      .getMe()
      .then((me) => setUser(me))
      .catch(() => apiClient.setToken(null))
      .finally(() => setBootstrapping(false));
  }, []);

  const handleLogout = () => {
    apiClient.setToken(null);
    setActiveSession(null);
    setUser(null);
  };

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

        {user && (
          <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
            {activeSession && (
              <span className="badge badge-live">
                <span className="pulse-dot" />
                Live Session
              </span>
            )}
            <span className="badge badge-domain">
              @{user.username} • {user.role}
            </span>
            {!activeSession && (
              <button className="btn btn-secondary" onClick={handleLogout}>
                Sign Out
              </button>
            )}
          </div>
        )}
      </header>

      {bootstrapping ? null : !user ? (
        <AuthHome onAuthenticated={setUser} />
      ) : activeSession ? (
        <VideoRoom
          session={activeSession}
          onLeave={() => setActiveSession(null)}
        />
      ) : (
        <main className="main-container">
          {user.role === "USER" ? (
            <TicketIntakeForm user={user} onJoinSession={setActiveSession} />
          ) : (
            <ConsultantQueue user={user} onJoinSession={setActiveSession} />
          )}
        </main>
      )}
    </div>
  );
}
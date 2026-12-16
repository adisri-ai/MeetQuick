// frontend/src/components/ConsultantQueue.jsx
import { useEffect, useState } from "react";
import { apiClient } from "../services/apiClient";

export function ConsultantQueue({ user, onJoinSession, onViewProfile }) {
  const [tickets, setTickets] = useState([]);
  const [joiningId, setJoiningId] = useState(null);
  const [error, setError] = useState("");

  const qualifiedDomains = user?.qualified_domains || [];

  const refreshQueue = async () => {
    try {
      const data = await apiClient.getEscalatedTickets();
      setTickets(data);
    } catch (err) {
      setError(err.message || "Unable to refresh queue.");
    }
  };

  useEffect(() => {
    refreshQueue();
    const timer = setInterval(refreshQueue, 4000);
    return () => clearInterval(timer);
  }, []);

  const handleAccept = async (ticket) => {
    setError("");
    setJoiningId(ticket.id);
    try {
      await apiClient.acceptTicket(ticket.id);
      const joinInfo = await apiClient.getJoinToken(ticket.id);
      onJoinSession({
        ...joinInfo,
        ticketId: ticket.id,
        role: "consultant",
        aiBrief: ticket.ai_summary,
      });
    } catch (err) {
      setError(err.message || "Failed to accept ticket.");
    } finally {
      setJoiningId(null);
    }
  };

  return (
    <div className="card">
      <div
        className="card-header"
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "12px",
        }}
      >
        <div>
          <h2>Escalated Client Queue</h2>
          <p>
            Signed in as <strong>@{user?.username}</strong> • Qualified in{" "}
            <strong>
              {qualifiedDomains.length > 0 ? qualifiedDomains.join(", ") : "None"}
            </strong>
          </p>
        </div>
        <button className="btn btn-secondary" onClick={refreshQueue}>
          ↻ Refresh Queue
        </button>
      </div>

      {error && <div className="error-banner">{error}</div>}

      {tickets.length === 0 ? (
        <div className="empty-state">
          <p style={{ fontWeight: 600, color: "var(--text-primary)", marginBottom: "4px" }}>
            No clients waiting in queue
          </p>
          <p style={{ fontSize: "0.88rem", margin: 0 }}>
            Live polling every 4 seconds for escalated sessions matching your qualified domains...
          </p>
        </div>
      ) : (
        tickets.map((t) => (
          <div key={t.id} className="ticket-item">
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: "10px",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <span className="badge badge-domain">{t.category}</span>
                <span style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                  Client:{" "}
                  {onViewProfile ? (
                    <button
                      type="button"
                      onClick={() => onViewProfile(t.client_id)}
                      style={{
                        background: "none",
                        border: "none",
                        padding: 0,
                        color: "var(--brand-primary)",
                        fontWeight: 700,
                        cursor: "pointer",
                        textDecoration: "underline",
                      }}
                    >
                      @{t.client_id}
                    </button>
                  ) : (
                    <strong>@{t.client_id}</strong>
                  )}
                </span>
              </div>
              <span className="badge badge-live">
                <span className="pulse-dot" />
                Ready for Handoff
              </span>
            </div>

            <p style={{ margin: "0 0 8px", fontSize: "0.95rem" }}>
              <strong>Client Request:</strong> {t.description}
            </p>

            <div className="brief-box">
              <strong style={{ color: "var(--text-primary)", display: "block", marginBottom: "4px" }}>
                AI Triage Summary Brief
              </strong>
              {t.ai_summary || "Client requested immediate consultation."}
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                className="btn btn-primary"
                onClick={() => handleAccept(t)}
                disabled={joiningId === t.id}
              >
                {joiningId === t.id
                  ? "Connecting to Room..."
                  : "Accept & Hot-Swap Into Call →"}
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
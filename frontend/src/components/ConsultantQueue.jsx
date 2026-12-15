import { useEffect, useState } from "react";
import { apiClient } from "../services/apiClient";

export function ConsultantQueue({ onJoinSession }) {
  const [tickets, setTickets] = useState([]);
  const [consultantId] = useState("expert-01");
  const [domains] = useState(["CAREER", "FINANCE", "PERSONAL"]);
  const [joiningId, setJoiningId] = useState(null);

  const refreshQueue = async () => {
    const data = await apiClient.getEscalatedTickets();
    setTickets(data);
  };

  useEffect(() => {
    refreshQueue();
    const timer = setInterval(refreshQueue, 4000);
    return () => clearInterval(timer);
  }, []);

  const handleAccept = async (ticket) => {
    setJoiningId(ticket.id);
    try {
      await apiClient.acceptTicket(ticket.id, consultantId, domains);
      const joinInfo = await apiClient.getJoinToken(
        ticket.id,
        consultantId,
        "Consultant",
        "consultant"
      );
      onJoinSession({
        ...joinInfo,
        ticketId: ticket.id,
        role: "consultant",
        aiBrief: ticket.ai_summary,
      });
    } finally {
      setJoiningId(null);
    }
  };

  return (
    <div className="card">
      <div
        className="card-header"
        style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "12px" }}
      >
        <div>
          <h2>Escalated Client Queue</h2>
          <p>
            Signed in as <strong>{consultantId}</strong> • Qualified in{" "}
            {domains.join(", ")}
          </p>
        </div>
        <button className="btn btn-secondary" onClick={refreshQueue}>
          ↻ Refresh Queue
        </button>
      </div>

      {tickets.length === 0 ? (
        <div className="empty-state">
          <p style={{ fontWeight: 600, color: "var(--text-primary)", marginBottom: "4px" }}>
            No clients waiting in queue
          </p>
          <p style={{ fontSize: "0.88rem", margin: 0 }}>
            Live polling every 4 seconds for escalated AI intake sessions...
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
                  Client: <strong>{t.client_id}</strong>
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
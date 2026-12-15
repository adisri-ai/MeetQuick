// frontend/src/components/ConsultantQueue.jsx
import { useEffect, useState } from "react";
import { apiClient } from "../services/apiClient";

export function ConsultantQueue({ onJoinSession }) {
  const [tickets, setTickets] = useState([]);
  const [consultantId] = useState("expert-01");
  const [domains] = useState(["CAREER", "FINANCE", "PERSONAL"]);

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
    await apiClient.acceptTicket(ticket.id, consultantId, domains);
    const joinInfo = await apiClient.getJoinToken(ticket.id, consultantId, "Consultant", "consultant");
    onJoinSession({
      ...joinInfo,
      ticketId: ticket.id,
      role: "consultant",
      aiBrief: ticket.ai_summary,
    });
  };

  return (
    <div style={{ maxWidth: "600px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Escalated Ticket Queue</h2>
        <button onClick={refreshQueue}>Refresh</button>
      </div>
      {tickets.length === 0 ? (
        <p>No escalated tickets waiting right now.</p>
      ) : (
        tickets.map((t) => (
          <div key={t.id} style={{ border: "1px solid #cbd5e1", padding: "12px", borderRadius: "8px", marginBottom: "10px" }}>
            <div><strong>Category:</strong> {t.category} | <strong>Client:</strong> {t.client_id}</div>
            <p><strong>Initial Issue:</strong> {t.description}</p>
            <p style={{ background: "#f1f5f9", padding: "8px", borderRadius: "4px" }}>
              <strong>AI Triage Brief:</strong> {t.ai_summary}
            </p>
            <button onClick={() => handleAccept(t)}>Accept & Hot-Swap Into Call</button>
          </div>
        ))
      )}
    </div>
  );
}
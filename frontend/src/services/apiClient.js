const API_BASE = "http://localhost:8000/api/tickets";

export const apiClient = {
  async createTicket({ clientId, category, description }) {
    const res = await fetch(`${API_BASE}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ client_id: clientId, category, description }),
    });
    if (!res.ok) throw new Error("Failed to create ticket");
    return res.json();
  },

  async listEscalatedTickets() {
    const res = await fetch(`${API_BASE}/escalated`);
    if (!res.ok) throw new Error("Failed to load escalated tickets");
    return res.json();
  },
  async escalateTicket(ticketId, aiSummary) {
    const res = await fetch(`${API_BASE}/${ticketId}/escalate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ai_summary: aiSummary }),
    });
    if (!res.ok) throw new Error("Failed to escalate ticket");
    return res.json();
  },
  async acceptTicket(ticketId, consultantId, consultantDomains) {
    const res = await fetch(`${API_BASE}/${ticketId}/accept`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        consultant_id: consultantId,
        consultant_domains: consultantDomains,
      }),
    });
    if (!res.ok) throw new Error("Failed to accept ticket");
    return res.json();
  },

  async getJoinToken(ticketId, userId, displayName) {
    const params = new URLSearchParams({ user_id: userId, display_name: displayName });
    const res = await fetch(`${API_BASE}/${ticketId}/join?${params.toString()}`);
    if (!res.ok) throw new Error("Failed to get SFU join token");
    return res.json();
  },
};
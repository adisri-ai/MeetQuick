const API_BASE = "http://localhost:8000/api/tickets";

async function parseError(res, fallback) {
  try {
    const err = await res.json();
    if (typeof err.detail === "string") return err.detail;
    if (Array.isArray(err.detail)) {
      return err.detail.map((d) => `${d.loc.join(".")}: ${d.msg}`).join(", ");
    }
  } catch {
    // Ignore non-JSON bodies
  }
  return fallback;
}

export const apiClient = {
  async createTicket(clientId, category, description) {
    const res = await fetch(`${API_BASE}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        client_id: clientId,
        category,
        description,
      }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to create ticket"));
    return res.json();
  },

  async getEscalatedTickets() {
    const res = await fetch(`${API_BASE}/escalated`);
    if (!res.ok) throw new Error(await parseError(res, "Failed to fetch escalated tickets"));
    return res.json();
  },

  async escalateTicket(ticketId, aiSummary) {
    const res = await fetch(`${API_BASE}/${ticketId}/escalate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ai_summary: aiSummary }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to escalate ticket"));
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
    if (!res.ok) throw new Error(await parseError(res, "Failed to accept ticket"));
    return res.json();
  },

  async resolveTicket(ticketId) {
    const res = await fetch(`${API_BASE}/${ticketId}/resolve`, {
      method: "POST",
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to resolve ticket"));
    return res.json();
  },

  async getJoinToken(ticketId, userId, displayName, role = "client") {
    const params = new URLSearchParams({
      user_id: userId,
      display_name: displayName,
      role,
    });
    const res = await fetch(`${API_BASE}/${ticketId}/join?${params.toString()}`);
    if (!res.ok) throw new Error(await parseError(res, "Failed to get room join token"));
    return res.json();
  },
};
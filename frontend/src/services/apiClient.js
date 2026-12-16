const API_ROOT = "http://localhost:8000/api";
const TOKEN_KEY = "meetquick_token";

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

function authHeaders(extra = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  return {
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...extra,
  };
}

export const apiClient = {
  getToken() {
    return localStorage.getItem(TOKEN_KEY);
  },

  setToken(token) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  },

  // --- Auth & Profiles ---
  async checkUsername(username) {
    const params = new URLSearchParams({ username });
    const res = await fetch(`${API_ROOT}/auth/check-username?${params.toString()}`);
    if (!res.ok) return { available: false };
    return res.json();
  },

  async register({ username, email, fullName, password, role, qualifiedDomains }) {
    const res = await fetch(`${API_ROOT}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username,
        email,
        full_name: fullName,
        password,
        role,
        qualified_domains: role === "CONSULTANT" ? qualifiedDomains : null,
      }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Registration failed"));
    const data = await res.json();
    this.setToken(data.access_token);
    return data;
  },

  async login(identifier, password) {
    const res = await fetch(`${API_ROOT}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ identifier, password }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Invalid credentials"));
    const data = await res.json();
    this.setToken(data.access_token);
    return data;
  },

  async getMe() {
    const res = await fetch(`${API_ROOT}/users/me`, {
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error("Session expired");
    return res.json();
  },

  async updateSettings({ fullName, bio, qualifiedDomains }) {
    const res = await fetch(`${API_ROOT}/users/me/settings`, {
      method: "PATCH",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        full_name: fullName,
        bio,
        qualified_domains: qualifiedDomains,
      }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to update settings"));
    return res.json();
  },

  async getPublicProfile(username) {
    const res = await fetch(`${API_ROOT}/users/${encodeURIComponent(username)}`, {
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error(await parseError(res, "User not found"));
    return res.json();
  },

  // --- Tickets & LiveKit Room ---
  async createTicket(category, description) {
    const res = await fetch(`${API_ROOT}/tickets/`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ category, description }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to create ticket"));
    return res.json();
  },

  async getEscalatedTickets() {
    const res = await fetch(`${API_ROOT}/tickets/escalated`, {
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to fetch escalated tickets"));
    return res.json();
  },

  async escalateTicket(ticketId, aiSummary) {
    const res = await fetch(`${API_ROOT}/tickets/${ticketId}/escalate`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ ai_summary: aiSummary }),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to escalate ticket"));
    return res.json();
  },

  async acceptTicket(ticketId) {
    const res = await fetch(`${API_ROOT}/tickets/${ticketId}/accept`, {
      method: "POST",
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to accept ticket"));
    return res.json();
  },

  async resolveTicket(ticketId) {
    const res = await fetch(`${API_ROOT}/tickets/${ticketId}/resolve`, {
      method: "POST",
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to resolve ticket"));
    return res.json();
  },

  async getJoinToken(ticketId) {
    const res = await fetch(`${API_ROOT}/tickets/${ticketId}/join`, {
      headers: authHeaders(),
    });
    if (!res.ok) throw new Error(await parseError(res, "Failed to get room join token"));
    return res.json();
  },
};
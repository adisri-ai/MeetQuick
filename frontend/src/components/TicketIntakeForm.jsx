// frontend/src/components/TicketIntakeForm.jsx
import { useState } from "react";
import { apiClient } from "../services/apiClient";

export function TicketIntakeForm({ onJoinSession }) {
  const [clientId, setClientId] = useState("client-101");
  const [category, setCategory] = useState("CAREER");
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const ticket = await apiClient.createTicket(clientId, category, description);
      const joinInfo = await apiClient.getJoinToken(ticket.id, clientId, "Client", "client");
      onJoinSession({
        ...joinInfo,
        ticketId: ticket.id,
        problemDescription: description,
        role: "client",
        aiBrief: null,
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px", maxWidth: "480px" }}>
      <h2>Raise a Consulting Ticket</h2>
      <input
        value={clientId}
        onChange={(e) => setClientId(e.target.value)}
        placeholder="Your User ID"
        required
      />
      <select value={category} onChange={(e) => setCategory(e.target.value)}>
        <option value="CAREER">Career Guidance</option>
        <option value="FINANCE">Finance Advice</option>
        <option value="PERSONAL">Personal Life Advice</option>
      </select>
      <textarea
        rows={4}
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="Briefly describe what you need help with..."
        required
      />
      <button type="submit" disabled={loading}>
        {loading ? "Starting AI Intake Room..." : "Start Live Voice AI Intake"}
      </button>
    </form>
  );
}
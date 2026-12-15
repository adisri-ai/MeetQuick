// frontend/src/components/TicketIntakeForm.jsx
import { useState } from "react";
import { apiClient } from "../services/apiClient";

const CATEGORIES = [
  {
    id: "CAREER",
    title: "Career Guidance",
    desc: "Role transitions, interviews & salary strategy",
  },
  {
    id: "FINANCE",
    title: "Finance Advice",
    desc: "Tax planning, portfolio & cashflow clarity",
  },
  {
    id: "PERSONAL",
    title: "Personal Advisory",
    desc: "Decision frameworks, habits & life planning",
  },
];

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
    <div className="card" style={{ maxWidth: "640px", margin: "0 auto" }}>
      <div className="card-header">
        <h2>Start an Instant Consultation</h2>
        <p>
          Begin with our AI Voice Specialist to structure your problem, then seamlessly
          hot-swap to a verified human expert in the same live room.
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Select Advisory Domain</label>
          <div className="category-grid">
            {CATEGORIES.map((item) => (
              <button
                type="button"
                key={item.id}
                onClick={() => setCategory(item.id)}
                className={`category-card ${category === item.id ? "selected" : ""}`}
              >
                <span className="category-card-title">{item.title}</span>
                <span className="category-card-desc">{item.desc}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="client-id">
            Client Identifier
          </label>
          <input
            id="client-id"
            className="input-field"
            value={clientId}
            onChange={(e) => setClientId(e.target.value)}
            placeholder="e.g. client-101"
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="problem-desc">
            What would you like help solving today?
          </label>
          <textarea
            id="problem-desc"
            className="textarea-field"
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe your situation, goals, or key questions..."
            required
          />
        </div>

        <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
          {loading ? "Provisioning Live Room..." : "Enter Live Voice AI Intake →"}
        </button>
      </form>
    </div>
  );
}
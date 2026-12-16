import { useState, useEffect } from "react";
import { apiClient } from "../services/apiClient";

const ADVISORY_DOMAINS = [
  { id: "CAREER", label: "Career Guidance", desc: "Interviews, offers & role pivots" },
  { id: "FINANCE", label: "Finance Advice", desc: "Tax strategy, investing & budgeting" },
  { id: "PERSONAL", label: "Personal Advisory", desc: "Life planning, habits & decisions" },
];

export function AuthHome({ onAuthenticated }) {
  const [mode, setMode] = useState("login"); // "login" | "register"
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Login fields
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");

  // Registration fields
  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [usernameStatus, setUsernameStatus] = useState(null); // null | "checking" | "available" | "taken" | "invalid"
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("USER"); // "USER" | "CONSULTANT"
  const [qualifiedDomains, setQualifiedDomains] = useState(["CAREER"]);

  // Debounced live username availability check
  useEffect(() => {
    if (mode !== "register") return;
    const cleaned = username.trim().toLowerCase();
    if (!cleaned) {
      setUsernameStatus(null);
      return;
    }
    if (!/^[a-z0-9_]{3,24}$/.test(cleaned)) {
      setUsernameStatus("invalid");
      return;
    }

    setUsernameStatus("checking");
    const timer = setTimeout(async () => {
      const res = await apiClient.checkUsername(cleaned);
      setUsernameStatus(res.available ? "available" : "taken");
    }, 350);

    return () => clearTimeout(timer);
  }, [username, mode]);

  const toggleDomain = (domainId) => {
    setQualifiedDomains((prev) =>
      prev.includes(domainId)
        ? prev.filter((d) => d !== domainId)
        : [...prev, domainId]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (mode === "register") {
      if (usernameStatus === "taken" || usernameStatus === "invalid") {
        setError("Please choose a valid, available username (3–24 chars: letters, numbers, underscores).");
        return;
      }
      if (role === "CONSULTANT" && qualifiedDomains.length === 0) {
        setError("Consultants must select at least one advisory category.");
        return;
      }
    }

    setLoading(true);
    try {
      const data =
        mode === "login"
          ? await apiClient.login(identifier, password)
          : await apiClient.register({
              username: username.trim().toLowerCase(),
              email: email.trim().toLowerCase(),
              fullName,
              password,
              role,
              qualifiedDomains,
            });
      onAuthenticated(data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-layout">
      {/* Left Executive Value Proposition */}
      <section className="auth-hero">
        <span className="badge badge-domain" style={{ marginBottom: "16px" }}>
          Zero-Drop AI-to-Human Handoff
        </span>
        <h1 className="auth-hero-title">
          Instant expert guidance, structured by AI first.
        </h1>
        <p className="auth-hero-subtitle">
          Start with a live AI Voice Specialist to clarify your situation in seconds,
          then seamlessly hot-swap a verified human consultant into the exact same WebRTC room.
        </p>

        <div className="auth-feature-list">
          <div className="auth-feature-item">
            <span className="auth-feature-dot">1</span>
            <div>
              <strong>For Clients (Users)</strong>
              <p>Raise advisory tickets in Career, Finance, or Personal domains and collaborate on live P2P session notes.</p>
            </div>
          </div>
          <div className="auth-feature-item">
            <span className="auth-feature-dot">2</span>
            <div>
              <strong>For Verified Consultants</strong>
              <p>Receive structured AI triage briefs tailored to your configured domains and join calls with one click.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Right Login / Sign Up Card */}
      <section className="card auth-card">
        <div className="role-tabs" style={{ width: "100%", marginBottom: "22px" }}>
          <button
            type="button"
            style={{ flex: 1 }}
            className={`role-tab ${mode === "login" ? "active" : ""}`}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            style={{ flex: 1 }}
            className={`role-tab ${mode === "register" ? "active" : ""}`}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create Account
          </button>
        </div>

        <div className="card-header" style={{ marginBottom: "18px" }}>
          <h2>{mode === "login" ? "Welcome back" : "Create your MeetQuick ID"}</h2>
          <p>
            {mode === "login"
              ? "Sign in with your username or email address."
              : "Choose your role and claim your unique @username."}
          </p>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit}>
          {mode === "register" && (
            <>
              {/* Role Selection */}
              <div className="form-group">
                <label className="form-label">I am joining MeetQuick as a...</label>
                <div className="role-select-grid">
                  <button
                    type="button"
                    onClick={() => setRole("USER")}
                    className={`category-card ${role === "USER" ? "selected" : ""}`}
                  >
                    <span className="category-card-title">Client (User)</span>
                    <span className="category-card-desc">
                      Raise tickets & get live AI + human advice
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setRole("CONSULTANT")}
                    className={`category-card ${role === "CONSULTANT" ? "selected" : ""}`}
                  >
                    <span className="category-card-title">Human Consultant</span>
                    <span className="category-card-desc">
                      Accept escalated tickets in your domains
                    </span>
                  </button>
                </div>
              </div>

              {/* Consultant Domain Multi-Select */}
              {role === "CONSULTANT" && (
                <div className="form-group">
                  <label className="form-label">
                    Interested Advisory Categories (Select at least one)
                  </label>
                  <div className="category-grid">
                    {ADVISORY_DOMAINS.map((dom) => {
                      const active = qualifiedDomains.includes(dom.id);
                      return (
                        <button
                          type="button"
                          key={dom.id}
                          onClick={() => toggleDomain(dom.id)}
                          className={`category-card ${active ? "selected" : ""}`}
                        >
                          <span className="category-card-title">
                            {active ? "✓ " : ""}{dom.label}
                          </span>
                          <span className="category-card-desc">{dom.desc}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>
              )}

              <div className="form-group">
                <label className="form-label" htmlFor="reg-fullname">
                  Full Name
                </label>
                <input
                  id="reg-fullname"
                  className="input-field"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Aditya Sharma"
                  required
                />
              </div>

              <div className="form-group">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <label className="form-label" htmlFor="reg-username">
                    Unique Username
                  </label>
                  {usernameStatus === "checking" && (
                    <span className="status-hint">Checking...</span>
                  )}
                  {usernameStatus === "available" && (
                    <span className="status-hint success">✓ @{username.toLowerCase()} is available</span>
                  )}
                  {usernameStatus === "taken" && (
                    <span className="status-hint danger">✕ Username already taken</span>
                  )}
                  {usernameStatus === "invalid" && (
                    <span className="status-hint danger">3–24 chars (a-z, 0-9, _)</span>
                  )}
                </div>
                <input
                  id="reg-username"
                  className="input-field"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. aditya_dev"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="reg-email">
                  Email Address (Kept private on your account)
                </label>
                <input
                  id="reg-email"
                  type="email"
                  className="input-field"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  required
                />
              </div>
            </>
          )}

          {mode === "login" && (
            <div className="form-group">
              <label className="form-label" htmlFor="login-id">
                Username or Email
              </label>
              <input
                id="login-id"
                className="input-field"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="aditya_dev or you@example.com"
                required
              />
            </div>
          )}

          <div className="form-group">
            <label className="form-label" htmlFor="auth-pass">
              Password
            </label>
            <input
              id="auth-pass"
              type="password"
              className="input-field"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              minLength={6}
              required
            />
          </div>

          <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
            {loading
              ? mode === "login"
                ? "Signing In..."
                : "Creating Account..."
              : mode === "login"
              ? "Sign In to MeetQuick →"
              : `Create ${role === "CONSULTANT" ? "Consultant" : "Client"} Account →`}
          </button>
        </form>
      </section>
    </div>
  );
}
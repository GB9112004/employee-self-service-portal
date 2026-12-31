import { useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

export default function App() {
  const [employees, setEmployees] = useState([]);
  const [selectedCode, setSelectedCode] = useState("");
  const [question, setQuestion] = useState("How many WFH days are allowed?");
  const [policyResult, setPolicyResult] = useState(null);
  const [requestText, setRequestText] = useState("Need VPN access for client demo");
  const [issueType, setIssueType] = useState("Task");
  const [draftResult, setDraftResult] = useState(null);
  const [jiraTicket, setJiraTicket] = useState(null);
  const [error, setError] = useState("");
  const [jiraError, setJiraError] = useState("");
  const [loadingAsk, setLoadingAsk] = useState(false);
  const [loadingDraft, setLoadingDraft] = useState(false);
  const [loadingJira, setLoadingJira] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/employees`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load employees");
        return res.json();
      })
      .then((data) => {
        setEmployees(data);
        if (data.length > 0) setSelectedCode(data[0].employee_code);
      })
      .catch((err) => setError(err.message));
  }, []);

  async function handleAsk(e) {
    e.preventDefault();
    setError("");
    setLoadingAsk(true);
    try {
      const res = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      if (!res.ok) throw new Error("Failed to get policy answer");
      setPolicyResult(await res.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingAsk(false);
    }
  }

  async function handleDraft(e) {
    e.preventDefault();
    setError("");
    setJiraError("");
    setJiraTicket(null);
    setLoadingDraft(true);
    try {
      const res = await fetch(`${API_BASE}/tickets/draft`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          employee_code: selectedCode,
          request_text: requestText,
          issue_type: issueType,
        }),
      });
      if (!res.ok) throw new Error("Failed to draft ticket");
      setDraftResult(await res.json());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingDraft(false);
    }
  }

  async function handleCreateInJira() {
    if (!draftResult) return;
    setJiraError("");
    setJiraTicket(null);
    setLoadingJira(true);
    try {
      const res = await fetch(`${API_BASE}/tickets/create`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          summary: draftResult.summary,
          description: draftResult.description,
          issue_type: draftResult.issue_type || issueType,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to create Jira ticket");
      setJiraTicket(data);
    } catch (err) {
      setJiraError(err.message);
    } finally {
      setLoadingJira(false);
    }
  }

  return (
    <div className="portal-shell">
      <header className="portal-header">
        <div className="header-inner">
          <div className="brand">
            <h1>Employee Self-Service Portal</h1>
            <p>HR policy assistant &amp; Jira ticket desk</p>
          </div>

          <div className="employee-picker">
            <label htmlFor="emp">Active Employee</label>
            <select
              id="emp"
              className="select select-compact"
              value={selectedCode}
              onChange={(e) => setSelectedCode(e.target.value)}
            >
              {employees.map((emp) => (
                <option key={emp.employee_code} value={emp.employee_code}>
                  {emp.employee_code} — {emp.full_name} ({emp.department})
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      <main className="portal-main">
        {error && <div className="alert alert-error">{error}</div>}

        <section className="card">
          <div className="card-header">
            <h2>HR Policy Q&amp;A</h2>
            <p>Ask questions directly against the company HR handbook.</p>
          </div>

          <form onSubmit={handleAsk} className="ask-row">
            <input
              className="input"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g., How many WFH days are allowed?"
            />
            <button type="submit" className="btn btn-primary" disabled={loadingAsk}>
              {loadingAsk ? "Asking..." : "Ask"}
            </button>
          </form>

          {policyResult && (
            <div className="result-box">
              <p>
                <strong>Answer:</strong> {policyResult.answer}
              </p>
              <div className="meta-row">
                <span className="badge">Source: {policyResult.source}</span>
                {policyResult.citations?.length > 0 && (
                  <span className="badge">
                    Pages: {policyResult.citations.join(", ")}
                  </span>
                )}
              </div>
            </div>
          )}
        </section>

        <section className="card">
          <div className="card-header">
            <h2>Jira Ticket Draft</h2>
            <p>Generate a structured IT/HR ticket and push it straight to Jira.</p>
          </div>

          <form onSubmit={handleDraft} className="form-grid">
            <div className="field-row">
              <label htmlFor="issue-type" className="field-label">
                Issue Type
              </label>
              <select
                id="issue-type"
                className="select"
                value={issueType}
                onChange={(e) => setIssueType(e.target.value)}
              >
                <option value="Task">Task</option>
                <option value="Bug">Bug</option>
                <option value="Story">Story</option>
              </select>
            </div>

            <div className="field-row">
              <label htmlFor="request-text" className="field-label">
                Request Details
              </label>
              <textarea
                id="request-text"
                className="textarea"
                rows={3}
                value={requestText}
                onChange={(e) => setRequestText(e.target.value)}
                placeholder="Describe what you need..."
              />
            </div>

            <div>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={loadingDraft || !selectedCode}
              >
                {loadingDraft ? "Drafting..." : "Draft Ticket"}
              </button>
            </div>
          </form>

          {draftResult && (
            <div className="result-box">
              <p>
                <strong>Summary:</strong> {draftResult.summary}
              </p>
              <pre>{draftResult.description}</pre>

              <div className="draft-actions">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleCreateInJira}
                  disabled={loadingJira}
                >
                  {loadingJira ? "Creating in Jira..." : "Create in Jira"}
                </button>
              </div>

              {jiraError && (
                <div className="alert alert-error" style={{ marginTop: "0.85rem" }}>
                  {jiraError}
                </div>
              )}

              {jiraTicket && (
                <div className="alert alert-success">
                  Ticket created in Jira:{" "}
                  <a href={jiraTicket.url} target="_blank" rel="noreferrer">
                    {jiraTicket.key}
                  </a>
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}







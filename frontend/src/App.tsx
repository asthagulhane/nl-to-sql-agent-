import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  Activity, ArrowUpRight, BrainCircuit,
  ChevronDown, CircleHelp, Command, Database, Download, Gauge, GitBranch,
  LockKeyhole, Menu, Network, Play, Radio, RefreshCw, ShieldCheck, Sparkles,
  X, Zap
} from "lucide-react";

type DatasetOption = { id: string; name: string; domain: string; description: string; tables?: string[] };
type QueryPayload = {
  dataset?: { id?: string; name?: string; domain?: string };
  decision_brief?: {
    status?: string; title?: string; summary?: string;
    observations?: string[]; follow_up_questions?: string[]; limitations?: string[];
  };
  ml_insights?: {
    status?: string; method?: string; columns_analyzed?: string[]; flagged_count?: number;
    anomalies?: Array<{ column: string; row_number: number; value: number; anomaly_score: number }>;
    caveat?: string;
  };
  final_sql?: string | null;
  confidence?: number;
  reasoning?: string;
  results?: Record<string, unknown>[] | null;
  row_count?: number;
  truncated?: boolean;
  error?: string;
  error_type?: string;
  attempts?: Array<Record<string, unknown>>;
};
type Health = { status?: string; service?: string; version?: string };
type Readiness = {
  status?: "ready" | "not_ready";
  checks?: { authentication?: boolean; database?: boolean; frontend?: boolean };
};
type Access = {
  authenticated?: boolean; current_role?: string; role?: string;
  database_access?: string; query_only?: boolean; maximum_rows?: number;
  rate_limit_per_minute?: number; permissions?: string[];
};
type EventResponse = { events?: Array<Record<string, unknown>>; count?: number };
type EvaluationResult = {
  id?: string; dataset_id?: string; description?: string; question?: string; role?: string;
  passed?: boolean; reason?: string; latency_seconds?: number; confidence?: number;
  error_type?: string;
};
type EvaluationReport = {
  available: boolean;
  generated_at?: string | null;
  summary?: { total?: number; passed?: number; failed?: number; pass_rate?: number } | null;
  by_dataset?: Record<string, { total: number; passed: number; failed: number; pass_rate: number }>;
  results: EvaluationResult[];
};

const nav = [
  { label: "WORKSPACE", items: [
    { id: "overview", label: "Overview", icon: Gauge },
    { id: "studio", label: "Ask your data", icon: BrainCircuit },
    { id: "datasets", label: "Data sources", icon: Database }
  ]},
  { label: "TRUST & QUALITY", items: [
    { id: "security", label: "Security", icon: ShieldCheck },
    { id: "evaluation", label: "AI evaluation", icon: GitBranch },
    { id: "observability", label: "Activity", icon: Radio }
  ]}
];

const pageMeta: Record<string, { eyebrow: string; title: string; subtitle: string }> = {
  overview: { eyebrow: "CONTROL PLANE / 01", title: "Intelligence, orchestrated.", subtitle: "A governed workspace for asking questions, exploring data and making decisions with confidence." },
  studio: { eyebrow: "QUERY ENGINE / 02", title: "Intelligence studio", subtitle: "Translate business questions into governed SQL, then inspect the reasoning and returned data." },
  datasets: { eyebrow: "DATA SOURCES / 03", title: "Explore your data", subtitle: "Choose a business domain and see which synthetic demo datasets are ready to query." },
  agents: { eyebrow: "ORCHESTRATION / 03", title: "Agent workspace", subtitle: "A clear view of the orchestration capabilities planned around the existing QueryMind query pipeline." },
  knowledge: { eyebrow: "RETRIEVAL / 04", title: "Knowledge universe", subtitle: "Ground analytics in your database schema and semantic context." },
  predictive: { eyebrow: "DECISION SCIENCE / 05", title: "Predictive intelligence", subtitle: "A dedicated home for validated forecasting and machine-learning capabilities as they are integrated." },
  workflows: { eyebrow: "AUTOMATION / 06", title: "Workflow automation", subtitle: "Design repeatable, governed analytics workflows without bypassing server-side controls." },
  industries: { eyebrow: "DOMAIN LAYER / 07", title: "Industry packs", subtitle: "Organize semantic models and governed question patterns by business domain." },
  security: { eyebrow: "TRUST PLANE / 08", title: "Security center", subtitle: "Inspect the authenticated role and server-enforced data access controls." },
  evaluation: { eyebrow: "QUALITY ENGINEERING / 09", title: "Evaluation lab", subtitle: "A workspace for regression cases, query quality and repeatable evaluation." },
  observability: { eyebrow: "OPERATIONS / 10", title: "Observability", subtitle: "Inspect service health, query outcomes and the operational signals exposed by the backend." }
};

const examplesByDataset: Record<string, string[]> = {
  hr: [
    "Show employee count by department",
    "Compare attendance status across departments",
    "Show the latest performance review summary"
  ],
  retail: [
    "Show net revenue by product category",
    "Find customers with the most completed orders",
    "Compare monthly orders by sales channel"
  ],
  finance: [
    "Show approved transaction spend by department",
    "Compare monthly actual spend with budgets",
    "Find the highest operating expense categories"
  ],
  customer_ops: [
    "Count open support tickets by priority",
    "Compare average resolution time by category",
    "Show customer satisfaction by region"
  ]
};

function MetricCard({ label, value, detail, icon: Icon, tone }: {
  label: string; value: string; detail: string; icon: typeof Activity; tone: string;
}) {
  return <article className="metric-card">
    <div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon size={17}/></span></div>
    <div className="metric-value">{value}</div>
    <div className="metric-detail">{detail}</div>
  </article>;
}

function StatusDot({ state }: { state: "online" | "offline" | "checking" }) {
  return <span className={`status-dot ${state}`} />;
}

function MiniBarChart({ title, data }: { title: string; data: Array<{ label: string; value: number }> }) {
  const maximum = Math.max(...data.map(item => Math.abs(item.value)), 1);
  return <section className="result-chart">
    <div className="result-chart-heading"><span className="section-kicker">QUICK VISUAL</span><strong>{title}</strong></div>
    <div className="result-chart-bars">
      {data.map(item => <div className="result-chart-row" key={item.label}>
        <span title={item.label}>{item.label}</span>
        <div className="result-chart-track"><div className="result-chart-fill" style={{ width: `${Math.max(3, Math.abs(item.value) / maximum * 100)}%` }}/></div>
        <strong>{item.value.toLocaleString(undefined, { maximumFractionDigits: 2 })}</strong>
      </div>)}
    </div>
  </section>;
}


export default function App() {
  const [page, setPage] = useState("overview");
  const [health, setHealth] = useState<"online" | "offline" | "checking">("checking");
  const [healthInfo, setHealthInfo] = useState<Health | null>(null);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [question, setQuestion] = useState("");
  const [datasets, setDatasets] = useState<DatasetOption[]>([]);
  const [datasetId, setDatasetId] = useState("hr");
  const [busy, setBusy] = useState(false);
  const [queryResult, setQueryResult] = useState<QueryPayload | null>(null);
  const [queryError, setQueryError] = useState("");
  const [access, setAccess] = useState<Access | null>(null);
  const [securityEvents, setSecurityEvents] = useState<EventResponse | null>(null);
  const [auditEvents, setAuditEvents] = useState<EventResponse | null>(null);
  const [auditAccessDenied, setAuditAccessDenied] = useState(false);
  const [auditError, setAuditError] = useState("");
  const [evaluation, setEvaluation] = useState<EvaluationReport | null>(null);
  const [evaluationError, setEvaluationError] = useState("");
  const [evaluationDenied, setEvaluationDenied] = useState(false);
  const [evaluationLoading, setEvaluationLoading] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    let active = true;
    fetch("/api/datasets")
      .then(response => {
        if (!response.ok) throw new Error("Dataset catalog unavailable");
        return response.json();
      })
      .then(data => {
        if (!active) return;
        const available = Array.isArray(data.datasets) ? data.datasets as DatasetOption[] : [];
        setDatasets(available);
        if (available.length && !available.some(item => item.id === datasetId)) {
          setDatasetId(available[0].id);
        }
      })
      .catch(() => { if (active) setDatasets([]); });
    return () => { active = false; };
  }, []);

  const rows = queryResult?.results ?? [];
  const columns = useMemo(() => [...new Set(rows.flatMap(row => Object.keys(row)))], [rows]);
  const chartData = useMemo(() => {
    const metric = columns.find(column =>
      !column.toLowerCase().includes("id") &&
      rows.some(row => typeof row[column] === "number")
    );
    const category = columns.find(column => {
      const values = rows.map(row => row[column]).filter(value => typeof value === "string");
      return new Set(values).size > 1 && new Set(values).size <= 8;
    });
    if (!metric || !category) return null;
    const groups = new Map<string, number[]>();
    for (const row of rows) {
      const label = row[category];
      const value = row[metric];
      if (typeof label !== "string" || typeof value !== "number") continue;
      groups.set(label, [...(groups.get(label) ?? []), value]);
    }
    const data = [...groups.entries()].map(([label, values]) => ({
      label,
      value: values.reduce((total, value) => total + value, 0) / values.length
    })).sort((left, right) => right.value - left.value).slice(0, 8);
    return data.length > 1 ? { title: `Average ${metric} by ${category}`, data } : null;
  }, [rows, columns]);

  const checkHealth = async () => {
    setHealth("checking");
    try {
      const response = await fetch("/health");
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json() as Health;
      setHealthInfo(data);
      setHealth("online");
      try {
        const readyResponse = await fetch("/ready");
        setReadiness(await readyResponse.json() as Readiness);
      } catch {
        setReadiness(null);
      }
    } catch {
      setHealthInfo(null);
      setReadiness(null);
      setHealth("offline");
    }
  };

  useEffect(() => {
    void checkHealth();
    const timer = window.setInterval(() => { void checkHealth(); }, 30000);
    return () => window.clearInterval(timer);
  }, []);

  const loadAuditEvents = async (key = apiKey.trim()) => {
    if (!key) return;
    setAuditError("");
    try {
      const response = await fetch("/api/audit?limit=50", {
        headers: { "X-API-Key": key }
      });
      if (response.status === 403) {
        setAuditEvents(null);
        setAuditAccessDenied(true);
        return;
      }
      if (!response.ok) throw new Error(`Audit request failed (HTTP ${response.status}).`);
      setAuditEvents(await response.json() as EventResponse);
      setAuditAccessDenied(false);
    } catch (error) {
      setAuditError(error instanceof Error ? error.message : "Could not load audit events.");
    }
  };

  const loadEvaluation = async (key = apiKey.trim()) => {
    if (!key) return;
    setEvaluationLoading(true);
    setEvaluationError("");
    try {
      const response = await fetch("/api/evaluation/latest", {
        headers: { "X-API-Key": key }
      });
      if (response.status === 403) {
        setEvaluation(null);
        setEvaluationDenied(true);
        return;
      }
      if (!response.ok) throw new Error(`Evaluation request failed (HTTP ${response.status}).`);
      setEvaluation(await response.json() as EvaluationReport);
      setEvaluationDenied(false);
    } catch (error) {
      setEvaluationError(error instanceof Error ? error.message : "Could not load evaluation report.");
    } finally {
      setEvaluationLoading(false);
    }
  };

  useEffect(() => {
    if (page === "evaluation" && access && apiKey.trim()) void loadEvaluation();
  }, [page, access, apiKey]);

  const authenticate = async () => {
    if (!apiKey.trim()) {
      setConnectionError("Enter your API key to authenticate with the backend.");
      return;
    }
    setConnectionError("");
    try {
      const response = await fetch("/api/access-controls", { headers: { "X-API-Key": apiKey.trim() } });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Authentication failed (HTTP ${response.status}).`);
      setAccess(data as Access);
      const [auditResponse, securityResponse] = await Promise.all([
        fetch("/api/audit?limit=20", { headers: { "X-API-Key": apiKey.trim() } }),
        fetch("/api/security-events?limit=20", { headers: { "X-API-Key": apiKey.trim() } })
      ]);
      if (securityResponse.ok) setSecurityEvents(await securityResponse.json() as EventResponse);
      else if (securityResponse.status === 403) setSecurityEvents(null);
      if (auditResponse.ok) {
        setAuditEvents(await auditResponse.json() as EventResponse);
        setAuditAccessDenied(false);
      } else if (auditResponse.status === 403) {
        setAuditEvents(null);
        setAuditAccessDenied(true);
      } else {
        setConnectionError("Authenticated, but the audit endpoint could not be loaded.");
      }
    } catch (error) {
      setAccess(null);
      setConnectionError(error instanceof Error ? error.message : "Could not authenticate.");
    }
  };

  const runQuery = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!question.trim() || !apiKey.trim()) {
      setQueryError("Enter both your API key and a business question.");
      return;
    }
    setBusy(true);
    setQueryError("");
    setQueryResult(null);
    try {
      const response = await fetch("/query", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-API-Key": apiKey.trim() },
        body: JSON.stringify({ question: question.trim(), ...(datasets.length ? { dataset_id: datasetId } : {}) })
      });
      const payload = await response.json();
      if (!response.ok) {
        const detail = typeof payload.detail === "string" ? payload.detail : payload.detail?.message ?? `Request rejected (HTTP ${response.status}).`;
        throw new Error(detail);
      }
      setQueryResult(payload as QueryPayload);
      if (payload.error) setQueryError(payload.error);
      await loadAuditEvents(apiKey.trim());
    } catch (error) {
      setQueryError(error instanceof Error ? error.message : "The query request failed.");
    } finally {
      setBusy(false);
    }
  };

  const exportCsv = () => {
    if (!rows.length || !columns.length) return;
    const quote = (value: unknown) => `"${String(value ?? "").replace(/"/g, '""')}"`;
    const csv = [columns.map(quote).join(","), ...rows.map(row => columns.map(column => quote(row[column])).join(","))].join("\r\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "querymind-results.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  };

  const current = pageMeta[page] ?? pageMeta.overview;
  const examples = examplesByDataset[datasetId] ?? examplesByDataset.hr;

  return <div className="app-shell">
    <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
      <div className="brand">
        <div className="brand-mark"><Sparkles size={21}/></div>
        <div><div className="brand-name">QUERY<span>MIND</span></div><div className="brand-caption">ENTERPRISE INTELLIGENCE</div></div>
        <button className="mobile-close" onClick={() => setSidebarOpen(false)} aria-label="Close navigation"><X size={18}/></button>
      </div>
      <div className="workspace-switch"><div className="workspace-avatar">Q</div><div className="workspace-copy"><strong>QueryMind workspace</strong><span>Local environment</span></div><ChevronDown size={15}/></div>
      <nav className="navigation">
        {nav.map(group => <div className="nav-group" key={group.label}>
          <div className="nav-label">{group.label}</div>
          {group.items.map(item => {
            const Icon = item.icon;
            return <button key={item.id} className={`nav-item ${page === item.id ? "active" : ""}`} onClick={() => { setPage(item.id); setSidebarOpen(false); }}>
              <Icon size={17}/><span>{item.label}</span>{page === item.id && <span className="nav-active-indicator"/>}
            </button>;
          })}
        </div>)}
      </nav>
      <div className="sidebar-bottom">
        <div className="sidebar-status"><StatusDot state={health}/><span>API {health}</span><button onClick={() => void checkHealth()} title="Refresh health"><RefreshCw size={13}/></button></div>
        <div className="sidebar-footer"><div className="user-avatar">QM</div><div><strong>Development workspace</strong><span>Governed analytics</span></div></div>
      </div>
    </aside>

    <main className="main-area">
      <header className="topbar">
        <div className="topbar-left"><button className="mobile-menu" onClick={() => setSidebarOpen(true)} aria-label="Open navigation"><Menu size={19}/></button><div className="breadcrumb">PLATFORM <span>/</span> <strong>{page.toUpperCase()}</strong></div></div>
        <div className="topbar-right"><div className="environment-pill"><span/> LOCAL DEVELOPMENT</div><div className="topbar-divider"/><button className="help-button" title="QueryMind workspace"><CircleHelp size={17}/></button><div className="top-avatar">QM</div></div>
      </header>

      <div className="page-content">
        <section className="page-heading">
          <div><div className="eyebrow"><span className="eyebrow-line"/>{current.eyebrow}</div><h1>{current.title}</h1><p>{current.subtitle}</p></div>
          <div className="heading-actions"><div className={`api-indicator ${health}`}><StatusDot state={health}/>{health === "online" ? "Backend operational" : health === "offline" ? "Backend unavailable" : "Checking backend"}</div></div>
        </section>

        {page === "overview" && <>
          <section className="hero-banner">
            <div className="hero-glow hero-glow-one"/><div className="hero-glow hero-glow-two"/>
            <div className="hero-content"><div className="hero-overline"><Zap size={13}/> GOVERNED AI ANALYTICS</div><h2>Ask better questions.<br/><span>Make trusted decisions.</span></h2><p>Explore enterprise data through natural language while keeping SQL execution, access controls and auditability in your existing governed backend.</p><button className="hero-button" onClick={() => setPage("studio")}>Open intelligence studio <ArrowUpRight size={15}/></button></div>
            <div className="hero-art" aria-hidden="true"><div className="orbit orbit-a"/><div className="orbit orbit-b"/><div className="orbit-core"><BrainCircuit size={45}/></div><div className="orbit-node node-a"><Database size={16}/></div><div className="orbit-node node-b"><ShieldCheck size={16}/></div><div className="orbit-node node-c"><Network size={16}/></div></div>
            <div className="hero-index">QM / 01</div>
          </section>

          <section className="metric-grid">
            <MetricCard label="BACKEND STATUS" value={health === "online" ? "Operational" : health === "offline" ? "Offline" : "Checking"} detail={healthInfo?.version ? `FastAPI v${healthInfo.version}` : "Live /health check"} icon={Activity} tone="tone-cyan"/>
            <MetricCard label="AUTHENTICATION" value={access ? "Verified" : "Not connected"} detail={access ? `Role: ${access.current_role ?? access.role ?? "authenticated"}` : "Connect with your API key"} icon={LockKeyhole} tone="tone-violet"/>
            <MetricCard label="QUERY EXECUTION" value={queryResult ? "Response received" : "Ready"} detail={queryResult ? `${queryResult.row_count ?? rows.length} rows in latest response` : "Governed /query endpoint"} icon={Command} tone="tone-blue"/>
            <MetricCard label="SECURITY MODEL" value="Server enforced" detail="RBAC · read-only · row limits" icon={ShieldCheck} tone="tone-green"/>
          </section>

          <section className="content-grid overview-grid">
            <article className="surface query-launch">
              <div className="surface-heading"><div><span className="section-kicker">START EXPLORING</span><h3>Ask your data a question</h3><p>Go from business question to inspectable SQL.</p></div><div className="heading-symbol"><Sparkles size={19}/></div></div>
              <form onSubmit={runQuery}>
                <label className="field-label" htmlFor="overview-dataset">DATA SOURCE</label>
                <select id="overview-dataset" className="text-input" value={datasetId} onChange={event => setDatasetId(event.target.value)} disabled={!datasets.length}>
                  {datasets.map(dataset => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
                </select>
                {!datasets.length && <p className="muted-note">No demo sources are ready yet. Queries will use the server-configured database until demo datasets are generated.</p>}
                <label className="field-label" htmlFor="overview-question">YOUR QUESTION</label>
                <textarea id="overview-question" className="question-input" value={question} onChange={event => setQuestion(event.target.value)} placeholder="e.g. Show monthly revenue trends for the last 12 months..." rows={3}/>
                <div className="form-bottom"><span>Requires an authenticated API key</span><button className="primary-button" type="submit" disabled={busy || !apiKey.trim() || !question.trim()}><Play size={14} fill="currentColor"/>{busy ? "Executing..." : "Run query"}</button></div>
              </form>
              <div className="example-list">{examples.map(example => <button key={example} onClick={() => { setQuestion(example); setPage("studio"); }}>{example}<ArrowUpRight size={12}/></button>)}</div>
              {queryError && <div className="inline-error">{queryError}</div>}
            </article>
            <article className="surface connection-card">
              <div className="surface-heading"><div><span className="section-kicker">CONNECTION</span><h3>Secure workspace access</h3><p>Authenticate against your local API.</p></div><div className="heading-symbol violet"><LockKeyhole size={18}/></div></div>
              <label className="field-label" htmlFor="api-key">API KEY</label>
              <input id="api-key" className="text-input" type="password" autoComplete="off" placeholder="Enter backend API key" value={apiKey} onChange={event => { setApiKey(event.target.value); setAccess(null); }} />
              <button className="secondary-button full-button" onClick={() => void authenticate()}><ShieldCheck size={14}/> Authenticate workspace</button>
              {connectionError && <div className="inline-error">{connectionError}</div>}
              <div className="connection-foot"><StatusDot state={access ? "online" : "checking"}/>{access ? `Authenticated · ${access.current_role ?? access.role ?? "role assigned"}` : "Key is held in page memory only"}</div>
            </article>
          </section>
          <section className="content-grid lower-grid">
            <article className="surface">
              <div className="surface-heading compact"><div><span className="section-kicker">PLATFORM SERVICES</span><h3>System readiness</h3></div><button className="icon-button" onClick={() => void checkHealth()} title="Refresh"><RefreshCw size={15}/></button></div>
              <div className="service-row"><div className="service-icon cyan"><Activity size={16}/></div><div className="service-copy"><strong>FastAPI liveness</strong><span>{healthInfo?.service ?? "QueryMind API"}</span></div><span className={`service-state ${health}`}>{health}</span></div>
              <div className="service-row"><div className="service-icon blue"><Database size={16}/></div><div className="service-copy"><strong>Database readiness</strong><span>Read-only database connectivity</span></div><span className={`service-state ${readiness?.checks?.database ? "online" : "offline"}`}>{readiness?.checks?.database ? "ready" : readiness ? "not ready" : "unknown"}</span></div>
              <div className="service-row"><div className="service-icon green"><ShieldCheck size={16}/></div><div className="service-copy"><strong>Authentication configuration</strong><span>Server-side API key configuration</span></div><span className={`service-state ${readiness?.checks?.authentication ? "online" : "offline"}`}>{readiness?.checks?.authentication ? "configured" : readiness ? "missing" : "unknown"}</span></div>
            </article>
            <article className="surface">
              <div className="surface-heading compact"><div><span className="section-kicker">LATEST RESPONSE</span><h3>Query intelligence</h3></div><span className="response-tag">{queryResult ? "RECEIVED" : "AWAITING QUERY"}</span></div>
              {queryResult ? <div className="response-summary"><div className="response-number">{queryResult.row_count ?? rows.length}</div><div><strong>Rows reported</strong><span>{queryResult.confidence !== undefined ? `Confidence ${queryResult.confidence}/10` : "Confidence not provided"}</span></div></div> : <div className="empty-state"><div className="empty-icon"><BrainCircuit size={21}/></div><p>Your latest SQL response, reasoning and result summary will appear here.</p></div>}
            </article>
          </section>
        </>}

        {page === "studio" && <section className="surface studio-surface">
          <div className="surface-heading"><div><span className="section-kicker">NATURAL LANGUAGE TO SQL</span><h3>Query workspace</h3><p>Requests are processed by your existing authenticated FastAPI pipeline.</p></div><span className="response-tag">GOVERNED EXECUTION</span></div>
          <form onSubmit={runQuery}>
            <label className="field-label" htmlFor="studio-dataset">DATA SOURCE</label>
            <select id="studio-dataset" className="text-input" value={datasetId} onChange={event => setDatasetId(event.target.value)} disabled={!datasets.length}>
              {datasets.map(dataset => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
            </select>
            {!datasets.length && <p className="muted-note">No demo sources are ready yet. Queries will use the server-configured database until demo datasets are generated.</p>}
            <label className="field-label" htmlFor="studio-question">BUSINESS QUESTION</label>
            <textarea id="studio-question" className="question-input studio-question" value={question} onChange={event => setQuestion(event.target.value)} placeholder="Describe the data you want to understand..." rows={4}/>
            <div className="form-bottom"><span>Maximum question length is enforced by the backend.</span><button className="primary-button" type="submit" disabled={busy || !apiKey.trim() || !question.trim()}><Play size={14} fill="currentColor"/>{busy ? "Executing..." : "Execute query"}</button></div>
          </form>
          {queryError && <div className="inline-error">{queryError}</div>}
          {queryResult && <div className="result-stack">
            {chartData && <MiniBarChart title={chartData.title} data={chartData.data}/>}
            {queryResult.ml_insights?.status !== "insufficient_data" && queryResult.ml_insights && <section className="ml-insights">
              <div className="decision-brief-header"><div><span className="section-kicker">ML SIGNAL SCAN · {queryResult.ml_insights.method}</span><h3>{queryResult.ml_insights.flagged_count ?? 0} potential outliers</h3></div><span className="response-tag">{queryResult.ml_insights.status === "signals_found" ? "REVIEW SIGNALS" : "NO SIGNALS"}</span></div>
              {queryResult.ml_insights.anomalies?.length ? <div className="table-scroll"><table className="data-table"><thead><tr><th>Metric</th><th>Result row</th><th>Value</th><th>Anomaly score</th></tr></thead><tbody>{queryResult.ml_insights.anomalies.map((item,index) => <tr key={index}><td>{item.column}</td><td>{item.row_number}</td><td>{item.value.toLocaleString()}</td><td>{item.anomaly_score}</td></tr>)}</tbody></table></div> : <p className="decision-brief-note">No statistical outliers were flagged in the analyzed numeric columns.</p>}
              <p className="decision-brief-note">{queryResult.ml_insights.caveat}</p>
            </section>}
            {queryResult.decision_brief?.status === "ready" && <section className="decision-brief">
              <div className="decision-brief-header"><div><span className="section-kicker">EVIDENCE-BACKED SUMMARY</span><h3>{queryResult.decision_brief.title ?? "Decision brief"}</h3></div><span className="response-tag">DATA GROUNDED</span></div>
              <p className="decision-brief-summary">{queryResult.decision_brief.summary}</p>
              {!!queryResult.decision_brief.observations?.length && <><h4>What the returned data shows</h4><ul>{queryResult.decision_brief.observations.map((item,index) => <li key={index}>{item}</li>)}</ul></>}
              {!!queryResult.decision_brief.follow_up_questions?.length && <><h4>Questions to investigate next</h4><ul>{queryResult.decision_brief.follow_up_questions.map((item,index) => <li key={index}>{item}</li>)}</ul></>}
              {!!queryResult.decision_brief.limitations?.length && <p className="decision-brief-note">{queryResult.decision_brief.limitations.join(" ")}</p>}
            </section>}
            <div className="result-heading"><div><span className="section-kicker">EXECUTION OUTPUT</span><h3>Generated SQL</h3></div><span className="response-tag">{queryResult.dataset?.name ?? "SELECTED DATA"} · {queryResult.row_count ?? rows.length} ROWS</span></div>
            <pre className="sql-block">{queryResult.final_sql ?? "No SQL returned by the backend."}</pre>
            {queryResult.reasoning && <div className="reasoning-box"><strong>Agent reasoning</strong><p>{queryResult.reasoning}</p></div>}
            {queryResult.confidence !== undefined && <div className="confidence-row"><span>Model confidence</span><strong>{queryResult.confidence}/10</strong></div>}
            {queryResult.error && <div className="inline-error">{queryResult.error} {queryResult.error_type ? `(${queryResult.error_type})` : ""}</div>}
            <div className="result-heading"><div><span className="section-kicker">DATASET</span><h3>Query results</h3></div><button className="secondary-button" onClick={exportCsv} disabled={!rows.length}><Download size={14}/> Export CSV</button></div>
            {rows.length ? <div className="table-scroll"><table className="data-table"><thead><tr>{columns.map(column => <th key={column}>{column}</th>)}</tr></thead><tbody>{rows.map((row,index) => <tr key={index}>{columns.map(column => <td key={column}>{row[column] === null || row[column] === undefined ? "—" : typeof row[column] === "object" ? JSON.stringify(row[column]) : String(row[column])}</td>)}</tr>)}</tbody></table></div> : <div className="empty-state">No tabular rows were returned.</div>}
            {queryResult.truncated && <div className="notice">The backend truncated this result according to its configured row limit.</div>}
            {!!queryResult.attempts?.length && <details className="attempt-details"><summary>Inspect execution attempts ({queryResult.attempts.length})</summary><pre>{JSON.stringify(queryResult.attempts,null,2)}</pre></details>}
          </div>}
        </section>}

        {page === "datasets" && <section className="content-grid dataset-grid">
          {datasets.length ? datasets.map(dataset => <article className="surface dataset-card" key={dataset.id}>
            <div className="surface-heading"><div><span className="section-kicker">{dataset.domain.toUpperCase()} DOMAIN</span><h3>{dataset.name}</h3><p>{dataset.description}</p></div><div className="heading-symbol"><Database size={18}/></div></div>
            <div className="dataset-tables">{(dataset.tables ?? []).map(table => <span key={table}>{table}</span>)}</div>
            <button className="primary-button full-button" onClick={() => { setDatasetId(dataset.id); setPage("studio"); }}>Ask this dataset <ArrowUpRight size={14}/></button>
          </article>) : <article className="surface dataset-empty">
            <div className="empty-icon"><Database size={21}/></div><h3>No demo datasets generated yet</h3>
            <p>Generate the synthetic HR, finance and customer-operations databases, then generate the retail demo database. QueryMind will list each available source here.</p>
            <code>python app/demo/seed_domain_demos.py</code>
            <code>python app/demo/seed_retail_demo.py</code>
          </article>}
        </section>}

        {page === "security" && <section className="content-grid security-grid">
          <article className="surface"><div className="surface-heading"><div><span className="section-kicker">AUTHENTICATED SESSION</span><h3>Effective access controls</h3><p>Returned by /api/access-controls.</p></div><ShieldCheck className="large-heading-icon"/></div>
            <div className="security-facts">
              <div><span>Authentication</span><strong>{access ? "Verified" : "Not authenticated"}</strong></div>
              <div><span>Assigned role</span><strong>{access?.current_role ?? access?.role ?? "—"}</strong></div>
              <div><span>Database access</span><strong>{access?.database_access ?? "—"}</strong></div>
              <div><span>Query-only mode</span><strong>{access ? (access.query_only ? "Enabled" : "Not reported") : "—"}</strong></div>
              <div><span>Maximum rows</span><strong>{access?.maximum_rows ?? "—"}</strong></div>
              <div><span>Rate limit</span><strong>{access?.rate_limit_per_minute ? `${access.rate_limit_per_minute} / minute` : "—"}</strong></div>
            </div>
            <button className="secondary-button" onClick={() => void authenticate()} disabled={!apiKey.trim()}><RefreshCw size={14}/> Refresh access controls</button>
            {!access && <p className="muted-note">Enter your API key on the overview page and authenticate to inspect your effective permissions.</p>}
            {access?.permissions && <><h4 className="subheading">Effective permissions</h4><ul className="permission-list">{access.permissions.map(permission => <li key={permission}><ShieldCheck size={14}/>{permission}</li>)}</ul></>}
          </article>
          <article className="surface"><div className="surface-heading"><div><span className="section-kicker">SECURITY TELEMETRY</span><h3>Recent security events</h3><p>Admin-only endpoint, when permitted.</p></div><button className="icon-button" onClick={() => void authenticate()} title="Refresh security events"><RefreshCw size={15}/></button></div>
            {securityEvents?.events?.length ? securityEvents.events.map((event,index) => <div className="event-row" key={index}><div className="event-icon"><LockKeyhole size={14}/></div><div><strong>{String(event.event_type ?? "Security event")}</strong><span>{String(event.timestamp ?? "Timestamp unavailable")}</span></div><span className="event-severity">{String(event.severity ?? "logged")}</span></div>) : <div className="empty-state"><div className="empty-icon"><ShieldCheck size={21}/></div><p>{access ? "No admin security events returned, or this role cannot access the endpoint." : "Authenticate to request security telemetry."}</p></div>}
          </article>
        </section>}

        {page === "observability" && <section className="surface studio-surface">
          <div className="surface-heading">
            <div><span className="section-kicker">LIVE BACKEND AUDIT LOG</span><h3>Query activity and execution outcomes</h3><p>Recent events returned by the administrator-only /api/audit endpoint.</p></div>
            <button className="secondary-button" onClick={() => void loadAuditEvents()} disabled={!apiKey.trim()}><RefreshCw size={14}/> Refresh telemetry</button>
          </div>
          {auditError && <div className="inline-error">{auditError}</div>}
          {auditAccessDenied && <div className="notice">Your API key is authenticated, but this role does not have administrator access to audit records.</div>}
          {!access && <div className="empty-state"><div className="empty-icon"><Radio size={21}/></div><p>Authenticate with an administrator API key to inspect query audit events.</p></div>}
          {access && !auditAccessDenied && !auditError && <>
            <div className="response-summary">
              <div className="response-number">{auditEvents?.count ?? 0}</div>
              <div><strong>Recent audit events</strong><span>Latest {auditEvents?.events?.length ?? 0} records · newest first</span></div>
            </div>
            {auditEvents?.events?.length ? <div className="table-scroll" style={{ marginTop: 16 }}>
              <table className="data-table">
                <thead><tr><th>Timestamp</th><th>Role</th><th>Business question</th><th>Outcome</th><th>Rows</th><th>Duration</th><th>Request ID</th></tr></thead>
                <tbody>{auditEvents.events.map((event, index) => <tr key={String(event.request_id ?? index)}>
                  <td>{String(event.timestamp ?? "—")}</td>
                  <td>{String(event.role ?? "—")}</td>
                  <td style={{ whiteSpace: "normal", minWidth: 220 }}>{String(event.question ?? "—")}</td>
                  <td><span className={event.success ? "service-state online" : "service-state offline"}>{event.success ? "Success" : "Failed"}</span></td>
                  <td>{String(event.row_count ?? "—")}</td>
                  <td>{event.duration_ms === null || event.duration_ms === undefined ? "—" : `${String(event.duration_ms)} ms`}</td>
                  <td><code>{String(event.request_id ?? "—")}</code></td>
                </tr>)}</tbody>
              </table>
            </div> : <div className="empty-state"><div className="empty-icon"><Activity size={21}/></div><p>No audit events have been recorded yet. Run a query in Intelligence Studio and refresh this view.</p></div>}
          </>}
        </section>}

        {page === "evaluation" && <section className="surface studio-surface">
          <div className="surface-heading">
            <div><span className="section-kicker">REGRESSION QUALITY GATE</span><h3>Latest evaluation run</h3><p>Results are read from the report generated by the existing regression runner. This page never invents benchmark scores.</p></div>
            <button className="secondary-button" onClick={() => void loadEvaluation()} disabled={!apiKey.trim() || evaluationLoading}><RefreshCw size={14}/>{evaluationLoading ? "Refreshing..." : "Refresh report"}</button>
          </div>
          {!access && <div className="empty-state"><div className="empty-icon"><GitBranch size={21}/></div><p>Authenticate with an administrator API key to inspect regression results.</p></div>}
          {evaluationDenied && <div className="notice">Your current role cannot view evaluation reports. Administrator access is required.</div>}
          {evaluationError && <div className="inline-error">{evaluationError}</div>}
          {access && !evaluationDenied && !evaluationError && evaluationLoading && <div className="empty-state">Loading the latest persisted evaluation report...</div>}
          {access && !evaluationDenied && !evaluationError && !evaluationLoading && evaluation && !evaluation.available && <div className="empty-state"><div className="empty-icon"><GitBranch size={21}/></div><p>No regression report exists yet. Run the existing app/regression/run_regression.py suite to create the first report, then refresh this page.</p></div>}
          {access && !evaluationDenied && !evaluationError && evaluation?.available && <>
            <div className="metric-grid evaluation-metrics">
              <MetricCard label="TOTAL CASES" value={String(evaluation.summary?.total ?? 0)} detail="Cases in latest run" icon={GitBranch} tone="tone-blue"/>
              <MetricCard label="PASSED" value={String(evaluation.summary?.passed ?? 0)} detail="Verified expectations met" icon={ShieldCheck} tone="tone-green"/>
              <MetricCard label="FAILED" value={String(evaluation.summary?.failed ?? 0)} detail="Expectations not met" icon={Activity} tone="tone-violet"/>
              <MetricCard label="PASS RATE" value={`${evaluation.summary?.pass_rate ?? 0}%`} detail="Latest run only" icon={Gauge} tone="tone-cyan"/>
            </div>
            <div className="response-summary">
              <div><strong>Report generated</strong><span>{evaluation.generated_at ? new Date(evaluation.generated_at).toLocaleString() : "Timestamp not recorded"}</span></div>
            </div>
            {!!evaluation.by_dataset && <div className="domain-quality-grid">
              {Object.entries(evaluation.by_dataset).map(([domain, metrics]) => <div className="domain-quality-card" key={domain}>
                <span>{domain.replace("_", " ").toUpperCase()}</span><strong>{metrics.pass_rate}%</strong><small>{metrics.passed}/{metrics.total} cases passed · {metrics.failed} failed</small>
              </div>)}
            </div>}
            <div className="table-scroll" style={{ marginTop: 16 }}>
              <table className="data-table">
                <thead><tr><th>Case</th><th>Scenario</th><th>Domain</th><th>Role</th><th>Result</th><th>Latency</th><th>Confidence</th><th>Details</th></tr></thead>
                <tbody>{evaluation.results.map((item, index) => <tr key={item.id ?? index}>
                  <td>{item.id ?? "—"}</td><td style={{ whiteSpace: "normal", minWidth: 180 }}>{item.description ?? item.question ?? "—"}</td>
                  <td>{item.dataset_id ?? "—"}</td><td>{item.role ?? "—"}</td>
                  <td><span className={item.passed ? "service-state online" : "service-state offline"}>{item.passed ? "Passed" : "Failed"}</span></td>
                  <td>{typeof item.latency_seconds === "number" ? `${item.latency_seconds.toFixed(3)} s` : "—"}</td>
                  <td>{item.confidence ?? "—"}</td><td style={{ whiteSpace: "normal", minWidth: 220 }}>{item.reason ?? item.error_type ?? "—"}</td>
                </tr>)}</tbody>
              </table>
            </div>
          </>}
        </section>}

        {page !== "overview" && page !== "studio" && page !== "datasets" && page !== "security" && page !== "observability" && page !== "evaluation" && <section className="surface module-surface">
          <div className="module-illustration"><div className="module-orbit"><Sparkles size={31}/></div></div>
          <span className="section-kicker">CAPABILITY WORKSPACE</span>
          <h2>{current.title}</h2>
          <p>{page === "agents" ? "The current backend exposes a governed query pipeline. This workspace is reserved for explicit agent roles, hand-offs, tool permissions and traceable execution; no simulated agents are presented as live." :
             page === "knowledge" ? "QueryMind already includes schema retrieval and a semantic layer. The next integration step is to expose retrieval context and source attribution through a stable API contract." :
             page === "predictive" ? "This module will host validated forecasting and ML outputs when a supported model pipeline and evaluation data are connected." :
             page === "workflows" ? "Workflow execution will be added with explicit triggers, approval gates, run history and server-side permission checks." :
             page === "industries" ? "Industry packs will define domain-specific semantic models, metrics, sample questions and access policies without weakening core SQL governance." :
             page === "evaluation" ? "Connect the existing evaluation and regression suites here to display benchmark runs, pass rates, failure categories and historical comparisons." :
             "Service health and query telemetry will be expanded with request correlation, latency distributions and structured operational events."}</p>
          <div className="module-status"><span className="status-dot checking"/><strong>Integration phase</strong><span>Planned capability · not represented as live functionality</span></div>
          <button className="secondary-button" onClick={() => setPage("studio")}>Open working query studio <ArrowUpRight size={14}/></button>
        </section>}

        <footer className="app-footer"><span><strong>QUERYMIND</strong> · GOVERNED ENTERPRISE INTELLIGENCE</span><span>Frontend preview · React + TypeScript</span></footer>
      </div>
    </main>
  </div>;
}

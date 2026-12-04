
import { useEffect, useMemo, useState } from "react";
import "./index.css";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const navItems = [
  ["Overview", "◫"],
  ["Playground", "⌘"],
  ["Agent Lab", "✳"],
  ["Benchmark Studio", "▤"],
  ["Dataset Explorer", "▦"],
  ["Model Arena", "⚖"],
  ["Analytics", "◷"],
  ["Research", "✳"],
];

const samplePrompts = {
  English: "Where is my order ORD101?",
  Hindi: "मेरा ऑर्डर ORD102 कहाँ है?",
  Hinglish: "ORD103 ki delivery track karo",
  "Romanized Hindi": "Mere last 3 orders dikhao",
};

const languageLabels = {
  english: "English",
  hindi: "Hindi",
  hinglish: "Hinglish",
  romanized_hindi: "Romanized Hindi",
};

const categoryLabels = {
  tool_call: "Tool call",
  no_tool: "No tool",
  clarification: "Clarification",
  unsupported: "Unsupported",
};

const emptyStats = {
  total_tasks: 0,
  core_tasks: 0,
  challenge_tasks: 0,
  languages: {},
  categories: {},
};

function toApiLanguage(language) {
  return (
    Object.entries(languageLabels).find(
      ([, label]) => label === language
    )?.[0] || language
  );
}

function toDisplayLanguage(language) {
  return languageLabels[language] || language || "Unknown";
}

function formatCategory(category) {
  return categoryLabels[category] || category || "Unknown";
}

function createThreadId() {
  return globalThis.crypto?.randomUUID?.() || `thread_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

export default function App() {
  const [page, setPage] = useState("Overview");
  const [dark, setDark] = useState(false);

  // Playground state
  const [language, setLanguage] = useState("Hinglish");
  const [prompt, setPrompt] = useState(samplePrompts.Hinglish);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [apiError, setApiError] = useState("");

  // Dataset state
  const [tasks, setTasks] = useState([]);
  const [dataset, setDataset] = useState("all");
  const [search, setSearch] = useState("");
  const [languageFilter, setLanguageFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [selectedTask, setSelectedTask] = useState(null);
  const [datasetLoading, setDatasetLoading] = useState(false);
  const [datasetError, setDatasetError] = useState("");

  // Statistics state
  const [stats, setStats] = useState(emptyStats);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState("");

  // Other page state
  const [benchmarkDone, setBenchmarkDone] = useState(false);
  const [activeChart, setActiveChart] = useState("language");

  // Agent Lab state (separate from the direct Gemini Playground/benchmark).
  const [agentThreadId, setAgentThreadId] = useState(createThreadId);
  const [agentInput, setAgentInput] = useState("");
  const [agentMessages, setAgentMessages] = useState([]);
  const [agentEvents, setAgentEvents] = useState([]);
  const [agentRunning, setAgentRunning] = useState(false);
  const [agentError, setAgentError] = useState("");

  // Load dataset from backend whenever filters change.
  useEffect(() => {
    let cancelled = false;

    async function loadDataset() {
      setDatasetLoading(true);
      setDatasetError("");

      try {
        const params = new URLSearchParams();

        params.set("dataset", dataset);

        if (languageFilter !== "all") {
          params.set("language", languageFilter);
        }

        if (categoryFilter !== "all") {
          params.set("category", categoryFilter);
        }

        if (search.trim()) {
          params.set("search", search.trim());
        }

        const response = await fetch(
          `${API_BASE_URL}/api/dataset?${params.toString()}`
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || `Dataset request failed (${response.status})`
          );
        }

        if (cancelled) return;

        const receivedTasks = data.tasks || [];
        setTasks(receivedTasks);

        setSelectedTask((current) => {
          if (!receivedTasks.length) return null;

          const existing = receivedTasks.find(
            (task) => task.id === current?.id
          );

          return existing || receivedTasks[0];
        });
      } catch (error) {
        if (!cancelled) {
          setDatasetError(
            error.message || "Unable to load the dataset."
          );
          setTasks([]);
          setSelectedTask(null);
        }
      } finally {
        if (!cancelled) setDatasetLoading(false);
      }
    }

    loadDataset();

    return () => {
      cancelled = true;
    };
  }, [dataset, languageFilter, categoryFilter, search]);

  // Load combined dataset statistics.
  useEffect(() => {
    let cancelled = false;

    async function loadStats() {
      setStatsLoading(true);
      setStatsError("");

      try {
        const response = await fetch(
          `${API_BASE_URL}/api/dataset/stats`
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || `Statistics request failed (${response.status})`
          );
        }

        if (!cancelled) setStats(data);
      } catch (error) {
        if (!cancelled) {
          setStatsError(
            error.message || "Unable to load dataset statistics."
          );
        }
      } finally {
        if (!cancelled) setStatsLoading(false);
      }
    }

    loadStats();

    return () => {
      cancelled = true;
    };
  }, []);

  // REAL GEMINI PLAYGROUND REQUEST
  async function runDemo() {
    if (!prompt.trim() || running) return;

    setRunning(true);
    setResult(null);
    setApiError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/playground/run`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            language,
            prompt: prompt.trim(),
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || `Request failed (${response.status})`
        );
      }

      setResult({
        status: data.status,
        language: data.language,
        prompt: data.prompt,
        tool: data.tool,
        args: data.arguments || {},
        output: data.tool_output,
        response: data.response,
      });
    } catch (error) {
      console.error("Playground API error:", error);
      setApiError(
        error.message ||
          "Unable to connect to the BhashaSetu backend."
      );
    } finally {
      setRunning(false);
    }
  }

  function startBenchmark() {
    setBenchmarkDone(false);
    setTimeout(() => setBenchmarkDone(true), 1000);
  }

  async function sendAgentMessage(event) {
    event?.preventDefault();
    const message = agentInput.trim();
    if (!message || agentRunning) return;

    setAgentInput("");
    setAgentError("");
    setAgentEvents([]);
    setAgentMessages((current) => [
      ...current,
      { role: "user", content: message },
    ]);
    setAgentRunning(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/agent/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, thread_id: agentThreadId }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Agent request failed (${response.status})`);
      }

      setAgentEvents(data.events || []);
      setAgentMessages((current) => [
        ...current,
        { role: "assistant", content: data.response || "The agent returned no text response." },
      ]);
    } catch (error) {
      setAgentError(error.message || "Unable to connect to the Agent Lab API.");
    } finally {
      setAgentRunning(false);
    }
  }

  function startNewAgentConversation() {
    if (agentRunning) return;
    setAgentThreadId(createThreadId());
    setAgentMessages([]);
    setAgentEvents([]);
    setAgentInput("");
    setAgentError("");
  }

  function tryTaskInPlayground(task) {
    setLanguage(toDisplayLanguage(task.language));
    setPrompt(task.query);
    setResult(null);
    setApiError("");
    setPage("Playground");
  }

  const themeClass = dark ? "app dark" : "app";

  const languageEntries = Object.entries(stats.languages || {});
  const categoryEntries = Object.entries(stats.categories || {});

  const toolCallCount = stats.categories?.tool_call || 0;
  const noToolCount = stats.categories?.no_tool || 0;
  const clarificationCount = stats.categories?.clarification || 0;
  const unsupportedCount = stats.categories?.unsupported || 0;

  return (
    <div className={themeClass}>
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-symbol">भ</div>
          <div>
            <div className="brand-name">
              BhashaSetu<span>.</span>
            </div>
            <div className="brand-caption">
              MULTILINGUAL AI LAB
            </div>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="nav-list">
          {navItems.map(([name, symbol]) => (
            <button
              key={name}
              onClick={() => setPage(name)}
              className={`nav-item ${page === name ? "active" : ""}`}
            >
              <span className="nav-icon">{symbol}</span>
              {name}
              {name === "Playground" && (
                <span className="nav-live">LIVE</span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="status-card">
            <div className="status-dot" />
            <div>
              <strong>Research environment</strong>
              <small>Prototype mode · v0.3</small>
            </div>
          </div>

          <div className="profile">
            <div className="profile-avatar">BS</div>
            <div>
              <strong>Research workspace</strong>
              <small>Personal project</small>
            </div>
            <span>•••</span>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> {page}
          </div>

          <div className="topbar-actions">
            <span className="environment-tag">
              <span /> Gemini connected
            </span>

            <button
              className="theme-toggle"
              onClick={() => setDark(!dark)}
            >
              {dark ? "☀ Light mode" : "☾ Dark mode"}
            </button>

            <div className="top-avatar">B</div>
          </div>
        </header>

        <div className="page-content">
          {/* OVERVIEW */}
          {page === "Overview" && (
            <>
              <section className="hero">
                <div className="hero-copy">
                  <div className="eyebrow">
                    <span /> THE MULTILINGUAL AI RESEARCH PLATFORM
                  </div>

                  <h1>
                    Bridging languages.
                    <br />
                    <em>Benchmarking intelligence.</em>
                  </h1>

                  <p>
                    Explore how reliably AI agents understand
                    instructions, select tools, and execute actions
                    across languages.
                  </p>

                  <div className="hero-actions">
                    <button
                      className="primary-btn"
                      onClick={() => setPage("Playground")}
                    >
                      Explore Playground ↗
                    </button>

                    <button
                      className="secondary-btn"
                      onClick={() => setPage("Dataset Explorer")}
                    >
                      Explore dataset
                    </button>
                  </div>
                </div>

                <div className="hero-art">
                  <div className="orbit orbit-one" />
                  <div className="orbit orbit-two" />

                  <div className="orbit-core">
                    भाषा
                    <br />
                    <span>↔</span>
                    <br />
                    AI
                  </div>

                  <div className="orbit-label label-one">
                    EN · English
                  </div>
                  <div className="orbit-label label-two">
                    HI · हिन्दी
                  </div>
                  <div className="orbit-label label-three">
                    HINGLISH
                  </div>
                  <div className="orbit-label label-four">
                    ROMANIZED
                  </div>
                </div>
              </section>

              <div className="section-heading">
                <div>
                  <div className="eyebrow">AT A GLANCE</div>
                  <h2>Benchmark overview</h2>
                </div>
                <span className="updated-label">
                  {statsLoading
                    ? "Loading statistics..."
                    : `${stats.total_tasks} total tasks`}
                </span>
              </div>

              {statsError && (
                <div className="error-message">
                  <strong>Statistics unavailable</strong>
                  <p>{statsError}</p>
                </div>
              )}

              <div className="stats-grid">
                <Stat
                  number={statsLoading ? "—" : stats.core_tasks}
                  label="Core tasks"
                  detail="Curated test cases"
                  icon="▤"
                />
                <Stat
                  number={statsLoading ? "—" : languageEntries.length}
                  label="Languages"
                  detail="English, Hindi & more"
                  icon="文"
                />
                <Stat
                  number="3"
                  label="Tool functions"
                  detail="Mock tool environment"
                  icon="⌘"
                />
                <Stat
                  number={statsLoading ? "—" : stats.challenge_tasks}
                  label="Challenge tasks"
                  detail="Advanced evaluation"
                  icon="✳"
                />
              </div>

              <div className="overview-grid">
                <section className="panel distribution-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">
                        DATASET COMPOSITION
                      </span>
                      <h3>Language distribution</h3>
                    </div>
                    <span className="mini-tag">ALL DATA</span>
                  </div>

                  {languageEntries.map(([key, value]) => {
                    const percent = stats.total_tasks
                      ? (value / stats.total_tasks) * 100
                      : 0;

                    return (
                      <div className="distribution-row" key={key}>
                        <div>
                          <span>{toDisplayLanguage(key)}</span>
                          <strong>{value} tasks</strong>
                        </div>
                        <div className="progress-track">
                          <div
                            className="progress-fill"
                            style={{ width: `${percent}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}

                  {!statsLoading && languageEntries.length === 0 && (
                    <p className="empty-message">
                      No language statistics available.
                    </p>
                  )}
                </section>

                <section className="panel quick-panel">
                  <span className="eyebrow">QUICK ACCESS</span>
                  <h3>Continue exploring</h3>

                  {[
                    [
                      "⌘",
                      "Test a prompt",
                      "Try multilingual tool calling",
                      "Playground",
                    ],
                    [
                      "▦",
                      "Browse examples",
                      "Inspect annotated benchmark tasks",
                      "Dataset Explorer",
                    ],
                    [
                      "◷",
                      "View performance",
                      "Explore evaluation metrics",
                      "Analytics",
                    ],
                  ].map(([icon, title, description, target]) => (
                    <button
                      className="quick-link"
                      key={title}
                      onClick={() => setPage(target)}
                    >
                      <span className="quick-icon">{icon}</span>
                      <span>
                        <strong>{title}</strong>
                        <small>{description}</small>
                      </span>
                      <b>↗</b>
                    </button>
                  ))}
                </section>
              </div>

              <div className="bottom-note">
                <span>✳</span> Research focus: multilingual reliability,
                tool selection and argument extraction.
              </div>
            </>
          )}

          {/* PLAYGROUND */}
          {page === "Playground" && (
            <>
              <PageTitle
                eyebrow="INTERACTIVE EXPERIMENT"
                title="AI Playground"
                subtitle="Test how an AI agent interprets instructions across languages."
              />

              <div className="playground-layout">
                <section className="panel playground-input">
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">YOUR EXPERIMENT</span>
                      <h3>Enter an instruction</h3>
                    </div>
                    <span className="mini-tag">LIVE GEMINI</span>
                  </div>

                  <label className="field-label">
                    Select language
                  </label>

                  <div className="language-options">
                    {[
                      "English",
                      "Hindi",
                      "Hinglish",
                      "Romanized Hindi",
                    ].map((lang) => (
                      <button
                        key={lang}
                        onClick={() => {
                          setLanguage(lang);
                          setPrompt(samplePrompts[lang]);
                          setResult(null);
                          setApiError("");
                        }}
                        className={language === lang ? "selected" : ""}
                      >
                        {lang}
                      </button>
                    ))}
                  </div>

                  <label className="field-label">
                    Instruction
                  </label>

                  <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder="Type your instruction..."
                    rows="5"
                  />

                  <div className="input-footer">
                    <span>{prompt.length} characters</span>

                    <button
                      className="primary-btn"
                      onClick={runDemo}
                      disabled={running || !prompt.trim()}
                    >
                      {running
                        ? "Processing..."
                        : "▶ Run experiment"}
                    </button>
                  </div>

                  <div className="demo-hint">
                    ✳ Live Gemini API · Actual tool execution
                  </div>

                  {apiError && (
                    <div className="error-message">
                      <strong>Execution failed</strong>
                      <p>{apiError}</p>
                    </div>
                  )}
                </section>

                <section className="panel trace-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">
                        EXECUTION TRACE
                      </span>
                      <h3>Tool calling visualizer</h3>
                    </div>
                    <span className="mini-tag">TRACE</span>
                  </div>

                  {!result && !running && (
                    <div className="empty-trace">
                      <div className="empty-orbit">⌘</div>
                      <strong>Waiting for an experiment</strong>
                      <p>
                        Run an instruction to see the actual model
                        response and tool execution flow.
                      </p>
                    </div>
                  )}

                  {running && (
                    <div className="empty-trace">
                      <div className="loading-ring" />
                      <strong>
                        Gemini is interpreting your instruction...
                      </strong>
                      <p>
                        Waiting for the model response and tool execution.
                      </p>
                    </div>
                  )}

                  {result && (
                    <div className="trace-flow">
                      <TraceStep
                        number="01"
                        title="User instruction"
                        detail={result.prompt}
                      />

                      <div className="trace-connector" />

                      <TraceStep
                        number="02"
                        title="Execution decision"
                        detail={
                          result.status === "tool_call"
                            ? "Tool call selected"
                            : "No tool call"
                        }
                      />

                      {result.status === "tool_call" && (
                        <>
                          <div className="trace-connector" />

                          <TraceStep
                            number="03"
                            title="Selected tool"
                            detail={result.tool}
                            code
                          />

                          <div className="trace-connector" />

                          <TraceStep
                            number="04"
                            title="Arguments extracted"
                            detail={JSON.stringify(
                              result.args,
                              null,
                              2
                            )}
                            code
                          />

                          <div className="trace-connector" />

                          <TraceStep
                            number="05"
                            title="Actual tool output"
                            detail={JSON.stringify(
                              result.output,
                              null,
                              2
                            )}
                            code
                          />
                        </>
                      )}

                      <div className="response-box">
                        <span>FINAL RESPONSE</span>
                        <p>
                          {result.response ||
                            "The model returned no text response."}
                        </p>
                      </div>

                      <div className="demo-hint">
                        Execution status: {result.status}
                      </div>
                    </div>
                  )}
                </section>
              </div>
            </>
          )}

          {/* AGENT LAB */}
          {page === "Agent Lab" && (
            <>
              <PageTitle
                eyebrow="LANGGRAPH · MULTI-TURN AGENT"
                title="Agent Lab"
                subtitle="Explore multilingual conversations, tool execution and contextual memory."
              />

              <div className="agent-lab-layout">
                <section className="panel agent-chat-panel">
                  <div className="agent-panel-heading">
                    <div>
                      <span className="eyebrow">CONVERSATION WORKSPACE</span>
                      <h3>Talk to BhashaSetu</h3>
                    </div>
                    <button className="secondary-btn agent-new-btn" onClick={startNewAgentConversation} disabled={agentRunning}>
                      + New conversation
                    </button>
                  </div>

                  <div className="agent-session-meta">
                    <span className="agent-status-dot" /> Memory session
                    <code title={agentThreadId}>{agentThreadId}</code>
                  </div>

                  <div className="agent-messages" aria-live="polite">
                    {agentMessages.length === 0 && !agentRunning && (
                      <div className="agent-welcome">
                        <div className="empty-orbit">✳</div>
                        <strong>Start a multilingual conversation</strong>
                        <p>Try asking about an order, then follow up without repeating its ID.</p>
                        <div className="agent-suggestions">
                          {[
                            "Mera order ORD103 track karo.",
                            "Where is my order ORD101?",
                            "मेरा ऑर्डर ORD102 कहाँ है?",
                          ].map((sample) => (
                            <button key={sample} onClick={() => setAgentInput(sample)}>{sample}</button>
                          ))}
                        </div>
                      </div>
                    )}

                    {agentMessages.map((message, index) => (
                      <div className={`agent-message ${message.role}`} key={`${message.role}-${index}`}>
                        <span>{message.role === "user" ? "YOU" : "BHASHASETU AGENT"}</span>
                        <p>{message.content}</p>
                      </div>
                    ))}

                    {agentRunning && (
                      <div className="agent-thinking"><div className="loading-ring" /> Agent is thinking and executing tools...</div>
                    )}
                  </div>

                  {agentError && (
                    <div className="error-message">
                      <strong>Agent request failed</strong>
                      <p>{agentError}</p>
                    </div>
                  )}

                  <form className="agent-composer" onSubmit={sendAgentMessage}>
                    <textarea
                      value={agentInput}
                      onChange={(event) => setAgentInput(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" && !event.shiftKey) {
                          event.preventDefault();
                          sendAgentMessage(event);
                        }
                      }}
                      placeholder="Ask in English, Hindi or Hinglish..."
                      rows={3}
                      disabled={agentRunning}
                    />
                    <div className="agent-composer-footer">
                      <span>Enter to send · Shift + Enter for a new line</span>
                      <button className="primary-btn" type="submit" disabled={agentRunning || !agentInput.trim()}>
                        {agentRunning ? "Running..." : "Send message ↗"}
                      </button>
                    </div>
                  </form>
                </section>

                <section className="panel agent-trace-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">LIVE EXECUTION TRACE</span>
                      <h3>Agent activity</h3>
                    </div>
                    <span className="mini-tag">LANGGRAPH</span>
                  </div>

                  {agentEvents.length === 0 ? (
                    <div className="empty-trace agent-empty-trace">
                      <div className="empty-orbit">⌘</div>
                      <strong>No execution events yet</strong>
                      <p>Tool calls, arguments, results and agent responses will appear here.</p>
                    </div>
                  ) : (
                    <div className="agent-event-list">
                      {agentEvents.map((item, index) => (
                        <div className="agent-event" key={`${item.execution_id}-${index}`}>
                          <div className="agent-event-topline">
                            <span className={`agent-event-type ${item.type}`}>{item.type.replaceAll("_", " ")}</span>
                            <small>{item.timestamp ? new Date(item.timestamp).toLocaleTimeString() : ""}</small>
                          </div>
                          {item.tool && <strong>{item.tool}</strong>}
                          {item.arguments && <><small>Arguments</small><pre>{JSON.stringify(item.arguments, null, 2)}</pre></>}
                          {item.result !== undefined && <><small>Tool result</small><pre>{JSON.stringify(item.result, null, 2)}</pre></>}
                          {item.response && <p>{item.response}</p>}
                          {item.error && <p className="agent-event-error">{item.error}</p>}
                          {item.status && <small>Status: {item.status}</small>}
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              </div>
              <p className="demo-hint">Memory currently uses an in-process LangGraph checkpointer. Conversations reset when the backend process restarts.</p>
            </>
          )}

          {/* DATASET EXPLORER */}
          {page === "Dataset Explorer" && (
            <>
              <PageTitle
                eyebrow="DATASET INSPECTION"
                title="Dataset Explorer"
                subtitle="Search, filter and inspect multilingual benchmark examples."
              />

              <div className="dataset-summary">
                <div>
                  <strong>{statsLoading ? "—" : stats.total_tasks}</strong>
                  <span>Total tasks</span>
                </div>
                <div>
                  <strong>{statsLoading ? "—" : toolCallCount}</strong>
                  <span>Tool calling</span>
                </div>
                <div>
                  <strong>{statsLoading ? "—" : noToolCount}</strong>
                  <span>No tool</span>
                </div>
                <div>
                  <strong>{statsLoading ? "—" : clarificationCount}</strong>
                  <span>Clarification</span>
                </div>
              </div>

              <section className="panel dataset-panel">
                <div className="dataset-toolbar">
                  <input
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="⌕ Search by ID, language, prompt or tool..."
                  />

                  <select
                    value={dataset}
                    onChange={(e) => setDataset(e.target.value)}
                  >
                    <option value="all">All datasets</option>
                    <option value="core">Core dataset</option>
                    <option value="challenge">Challenge dataset</option>
                  </select>

                  <select
                    value={languageFilter}
                    onChange={(e) => setLanguageFilter(e.target.value)}
                  >
                    <option value="all">All languages</option>
                    <option value="english">English</option>
                    <option value="hindi">Hindi</option>
                    <option value="hinglish">Hinglish</option>
                    <option value="romanized_hindi">
                      Romanized Hindi
                    </option>
                  </select>

                  <select
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                  >
                    <option value="all">All categories</option>
                    <option value="tool_call">Tool call</option>
                    <option value="no_tool">No tool</option>
                    <option value="clarification">Clarification</option>
                    <option value="unsupported">Unsupported</option>
                  </select>
                </div>

                <div className="demo-hint">
                  Showing {tasks.length} matching tasks
                  {dataset !== "all" ? ` · ${dataset} dataset` : " · all datasets"}
                </div>

                {datasetError && (
                  <div className="error-message">
                    <strong>Could not load dataset</strong>
                    <p>{datasetError}</p>
                  </div>
                )}

                <div className="dataset-layout">
                  <div className="task-list">
                    {datasetLoading && (
                      <div className="empty-trace">
                        <div className="loading-ring" />
                        <strong>Loading benchmark tasks...</strong>
                      </div>
                    )}

                    {!datasetLoading &&
                      tasks.map((task) => (
                        <button
                          key={task.id}
                          onClick={() => setSelectedTask(task)}
                          className={`task-row ${
                            selectedTask?.id === task.id ? "selected" : ""
                          }`}
                        >
                          <div>
                            <strong>{task.id}</strong>
                            <span
                              className={`category-dot ${task.category}`}
                            />
                          </div>
                          <p>{task.query}</p>
                          <small>
                            {toDisplayLanguage(task.language)} ·{" "}
                            {formatCategory(task.category)}
                          </small>
                        </button>
                      ))}

                    {!datasetLoading &&
                      !datasetError &&
                      tasks.length === 0 && (
                        <p className="empty-message">
                          No matching tasks found.
                        </p>
                      )}
                  </div>

                  <div className="task-detail">
                    {!selectedTask ? (
                      <>
                        <span className="eyebrow">SELECTED TASK</span>
                        <h3>No task selected</h3>
                        <p>Select a benchmark task to inspect its details.</p>
                      </>
                    ) : (
                      <>
                        <span className="eyebrow">SELECTED TASK</span>
                        <h2>{selectedTask.id}</h2>
                        <span className="detail-language">
                          {toDisplayLanguage(selectedTask.language)}
                        </span>

                        <h4>Dataset</h4>
                        <span className="category-pill">
                          {selectedTask.dataset}
                        </span>

                        <h4>Input prompt</h4>
                        <p className="prompt-card">
                          {selectedTask.query}
                        </p>

                        <h4>Expected category</h4>
                        <span className="category-pill">
                          {formatCategory(selectedTask.category)}
                        </span>

                        <h4>Expected tool</h4>
                        <code>
                          {selectedTask.expected_tool || "None"}
                        </code>

                        <h4>Expected arguments</h4>
                        <pre>
                          {JSON.stringify(
                            selectedTask.expected_arguments || {},
                            null,
                            2
                          )}
                        </pre>

                        <button
                          className="secondary-btn"
                          onClick={() => tryTaskInPlayground(selectedTask)}
                        >
                          Try in Playground ↗
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </section>
            </>
          )}

          {/* BENCHMARK STUDIO */}
          {page === "Benchmark Studio" && (
            <>
              <PageTitle
                eyebrow="EVALUATION WORKSPACE"
                title="Benchmark Studio"
                subtitle="Configure and launch benchmark evaluations."
              />

              <div className="benchmark-layout">
                <section className="panel">
                  <span className="eyebrow">CONFIGURATION</span>
                  <h3>Evaluation setup</h3>

                  <label className="field-label">Dataset</label>
                  <select className="wide-select">
                    <option>Core dataset · 52 tasks</option>
                    <option>Challenge dataset · 8 tasks</option>
                    <option>Both datasets · 60 tasks</option>
                  </select>

                  <label className="field-label">Model</label>
                  <select className="wide-select">
                    <option>Gemini · Connected to Playground</option>
                    <option>Custom model · Coming soon</option>
                  </select>

                  <label className="field-label">
                    Evaluation metrics
                  </label>

                  {[
                    "Tool selection accuracy",
                    "Argument exact-match accuracy",
                    "Language-wise performance",
                    "Clarification behaviour",
                    "Unsupported action handling",
                  ].map((metric) => (
                    <label className="check-row" key={metric}>
                      <input type="checkbox" defaultChecked />
                      {metric}
                    </label>
                  ))}

                  <button
                    className="primary-btn full-btn"
                    onClick={startBenchmark}
                  >
                    {benchmarkDone
                      ? "✓ Demo evaluation complete"
                      : "▶ Run demo evaluation"}
                  </button>

                  {benchmarkDone && (
                    <p className="success-note">
                      Demo complete. The actual benchmark evaluator
                      is not connected to this button yet.
                    </p>
                  )}
                </section>

                <section className="panel benchmark-visual">
                  <span className="eyebrow">EVALUATION PIPELINE</span>
                  <h3>From prompt to metrics</h3>

                  <div className="pipeline">
                    {[
                      "Load dataset",
                      "Send multilingual prompts",
                      "Capture tool calls",
                      "Compare expected outputs",
                      "Generate report",
                    ].map((step, i) => (
                      <div className="pipeline-step" key={step}>
                        <span>{String(i + 1).padStart(2, "0")}</span>
                        <strong>{step}</strong>
                        <b>→</b>
                      </div>
                    ))}
                  </div>

                  <div className="pipeline-foot">
                    Evaluation status
                    <strong>
                      {benchmarkDone
                        ? "Demo completed"
                        : "Awaiting execution"}
                    </strong>
                  </div>
                </section>
              </div>
            </>
          )}

          {/* ANALYTICS */}
          {page === "Analytics" && (
            <>
              <PageTitle
                eyebrow="PERFORMANCE INSIGHTS"
                title="Analytics dashboard"
                subtitle="Explore benchmark composition and evaluation metrics."
              />

              {statsError && (
                <div className="error-message">
                  <strong>Analytics unavailable</strong>
                  <p>{statsError}</p>
                </div>
              )}

              <div className="analytics-tabs">
                <button
                  className={activeChart === "language" ? "active" : ""}
                  onClick={() => setActiveChart("language")}
                >
                  Language breakdown
                </button>

                <button
                  className={activeChart === "category" ? "active" : ""}
                  onClick={() => setActiveChart("category")}
                >
                  Task categories
                </button>
              </div>

              <div className="analytics-grid">
                <section className="panel chart-panel">
                  <span className="eyebrow">DATA DISTRIBUTION</span>
                  <h3>
                    {activeChart === "language"
                      ? "Tasks by language"
                      : "Tasks by category"}
                  </h3>

                  {statsLoading ? (
                    <p className="empty-message">
                      Loading analytics...
                    </p>
                  ) : (
                    (activeChart === "language"
                      ? languageEntries.map(([key, value]) => [
                          toDisplayLanguage(key),
                          value,
                        ])
                      : categoryEntries.map(([key, value]) => [
                          formatCategory(key),
                          value,
                        ])
                    ).map(([name, value]) => {
                      const percentage = stats.total_tasks
                        ? (value / stats.total_tasks) * 100
                        : 0;

                      return (
                        <div className="bar-row" key={name}>
                          <div>
                            <span>{name}</span>
                            <strong>{value}</strong>
                          </div>
                          <div className="bar-track">
                            <div
                              className="bar-fill"
                              style={{ width: `${percentage}%` }}
                            />
                          </div>
                        </div>
                      );
                    })
                  )}
                </section>

                <section className="panel insight-panel">
                  <span className="eyebrow">RESEARCH NOTES</span>
                  <h3>What we're measuring</h3>

                  <div className="insight-item">
                    <span>01</span>
                    <div>
                      <strong>Tool selection</strong>
                      <p>
                        Does the model select the appropriate function?
                      </p>
                    </div>
                  </div>

                  <div className="insight-item">
                    <span>02</span>
                    <div>
                      <strong>Argument extraction</strong>
                      <p>
                        Are the extracted arguments exactly correct?
                      </p>
                    </div>
                  </div>

                  <div className="insight-item">
                    <span>03</span>
                    <div>
                      <strong>Language reliability</strong>
                      <p>
                        Does performance vary across language styles?
                      </p>
                    </div>
                  </div>

                  <div className="insight-item">
                    <span>04</span>
                    <div>
                      <strong>Safe behaviour</strong>
                      <p>
                        Does the agent clarify or refuse when appropriate?
                      </p>
                    </div>
                  </div>
                </section>
              </div>

              <p className="demo-hint">
                Charts show dataset composition, not live model
                performance. Run a benchmark evaluation to measure
                model performance.
              </p>
            </>
          )}

          {/* MODEL ARENA */}
          {page === "Model Arena" && (
            <>
              <PageTitle
                eyebrow="MODEL COMPARISON"
                title="Model Arena"
                subtitle="Compare how different models handle the same multilingual tasks."
              />

              <div className="panel arena-panel">
                <div className="arena-header">
                  <div>
                    <span className="eyebrow">
                      COMPARISON WORKSPACE
                    </span>
                    <h3>Head-to-head evaluation</h3>
                  </div>
                  <span className="mini-tag">COMING SOON</span>
                </div>

                <div className="arena-columns">
                  <div>
                    <span>MODEL A</span>
                    <h2>Gemini</h2>
                    <p>Current integration target</p>
                  </div>

                  <div className="versus">VS</div>

                  <div>
                    <span>MODEL B</span>
                    <h2>Custom model</h2>
                    <p>Bring another model later</p>
                  </div>
                </div>

                <button
                  className="primary-btn"
                  onClick={() => setPage("Benchmark Studio")}
                >
                  Configure evaluation ↗
                </button>
              </div>
            </>
          )}

          {/* RESEARCH */}
          {page === "Research" && (
            <>
              <PageTitle
                eyebrow="PROJECT DOCUMENTATION"
                title="Research & methodology"
                subtitle="The research foundations behind BhashaSetu."
              />

              <div className="research-grid">
                <ResearchCard
                  number="01"
                  title="Research question"
                  text="How reliably do LLM-based agents select tools and extract arguments when instructions are expressed in English, Hindi, Romanized Hindi and Hinglish?"
                />

                <ResearchCard
                  number="02"
                  title="Benchmark design"
                  text="A multilingual dataset with tool-call, no-tool, clarification and unsupported-action scenarios."
                />

                <ResearchCard
                  number="03"
                  title="Evaluation methodology"
                  text="Measure tool selection, argument exact match, language-wise performance and appropriate non-action behaviour."
                />

                <ResearchCard
                  number="04"
                  title="Error analysis"
                  text="Inspect wrong tools, incorrect arguments, transliteration, code-mixing, ambiguity and unsupported requests."
                />
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  );
}

function Stat({ number, label, detail, icon }) {
  return (
    <div className="stat-card">
      <div className="stat-icon">{icon}</div>
      <strong>{number}</strong>
      <span>{label}</span>
      <small>{detail}</small>
    </div>
  );
}

function PageTitle({ eyebrow, title, subtitle }) {
  return (
    <div className="page-title">
      <span className="eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      <p>{subtitle}</p>
    </div>
  );
}

function TraceStep({ number, title, detail, code }) {
  return (
    <div className="trace-step">
      <span className="trace-number">{number}</span>
      <div>
        <strong>{title}</strong>
        {code ? <pre>{detail}</pre> : <p>{detail}</p>}
      </div>
    </div>
  );
}

function ResearchCard({ number, title, text }) {
  return (
    <div className="panel research-card">
      <span>{number}</span>
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}

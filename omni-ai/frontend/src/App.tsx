/**
 * OmniAI App — login gate + 5 tab: Chat · Agent · RAG · Data · Memory.
 * Mọi gọi API qua src/api.ts (token tự gắn, SSE helper cho streaming).
 */
import { useEffect, useRef, useState } from "react";
import { api, clearToken, getToken, isLoggedIn, login, streamSSE, uploadFile } from "./api";

type Tab = "chat" | "agent" | "rag" | "data" | "memory";
const TABS: { key: Tab; label: string }[] = [
  { key: "chat", label: "💬 Chat" },
  { key: "agent", label: "🤖 Agent" },
  { key: "rag", label: "📚 Tài liệu" },
  { key: "data", label: "📊 Dữ liệu" },
  { key: "memory", label: "🧠 Memory" },
];

/* ---------------- LOGIN ---------------- */
function Login() {
  const [email, setEmail] = useState("admin@example.com");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await login(email, password);
      location.reload();
    } catch (err: any) {
      setError(err.message);
    }
  }
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-900">
      <form onSubmit={submit} className="bg-slate-800 p-8 rounded-xl w-96 space-y-4">
        <h1 className="text-xl font-bold text-white">🤖 OmniAI — Đăng nhập</h1>
        <input className="w-full bg-slate-700 text-white rounded p-2" value={email}
               onChange={(e) => setEmail(e.target.value)} placeholder="email" />
        <input className="w-full bg-slate-700 text-white rounded p-2" type="password" value={password}
               onChange={(e) => setPassword(e.target.value)} placeholder="mật khẩu" />
        {error && <p className="text-red-400 text-sm">{error}</p>}
        <button className="w-full bg-blue-600 text-white rounded p-2 hover:bg-blue-500" type="submit">
          Đăng nhập
        </button>
        <p className="text-slate-400 text-xs">User đầu tiên đăng ký = admin (chạy seed.py có sẵn admin@example.com)</p>
      </form>
    </div>
  );
}

/* ---------------- CHAT (SSE streaming + history) ---------------- */
function ChatTab() {
  const [messages, setMessages] = useState<{ role: string; content: string }[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => { boxRef.current?.scrollTo(0, boxRef.current.scrollHeight); }, [messages]);

  async function send() {
    const text = input.trim();
    if (!text || streaming) return;
    setStreaming(true);
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);
    setInput("");

    let answer = "";
    await streamSSE("/chat/stream", { message: text, conversation_id: conversationId }, (event) => {
      if (event.type === "delta") {
        answer += event.delta;
        setMessages((m) => {
          const copy = [...m];
          copy[copy.length - 1] = { role: "assistant", content: answer };
          return copy;
        });
      } else if (event.type === "done") {
        setConversationId(event.conversation_id);
      }
    });
    setStreaming(false);
  }

  return (
    <div className="flex flex-col h-full">
      <div ref={boxRef} className="flex-1 overflow-y-auto space-y-3 p-4">
        {messages.map((m, i) => (
          <div key={i} className={`p-3 rounded-xl max-w-[80%] whitespace-pre-wrap ${m.role === "user" ? "bg-blue-600 ml-auto" : "bg-slate-800"}`}>
            {m.content}
          </div>
        ))}
        {!messages.length && <p className="text-slate-500">Chat với AI — lịch sử lưu vào PostgreSQL, streaming từng chữ.</p>}
      </div>
      <form className="flex gap-2 p-3" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <input className="flex-1 bg-slate-800 rounded p-2 text-white" value={input}
               onChange={(e) => setInput(e.target.value)} placeholder="Nhập tin nhắn..." />
        <button className="bg-blue-600 px-4 rounded text-white" disabled={streaming} type="submit">
          {streaming ? "..." : "Gửi"}
        </button>
      </form>
    </div>
  );
}

/* ---------------- AGENT (events theo node + tool trace) ---------------- */
function AgentTab() {
  const [events, setEvents] = useState<any[]>([]);
  const [answer, setAnswer] = useState("");
  const [goal, setGoal] = useState("");
  const [running, setRunning] = useState(false);

  async function run() {
    if (!goal.trim() || running) return;
    setRunning(true);
    setEvents([]);
    setAnswer("");
    await streamSSE("/agent/run/stream", { goal }, (event) => {
      if (event.type === "node") {
        setEvents((e) => [...e, { node: event.node, summary: event.summary }]);
      } else if (event.type === "done") {
        setAnswer(event.answer || "");
        setEvents((e) => [...e, ...event.tool_trace.map((t: any) => ({ node: "🔧 " + t.tool, summary: JSON.stringify(t.args) }))]);
      }
    });
    setRunning(false);
  }

  return (
    <div className="p-4 space-y-3 overflow-y-auto">
      <div className="flex gap-2">
        <input className="flex-1 bg-slate-800 rounded p-2 text-white" value={goal}
               onChange={(e) => setGoal(e.target.value)}
               placeholder="Mục tiêu — vd: Tìm tin mới về AI rồi tóm tắt" />
        <button className="bg-purple-600 px-4 rounded text-white" onClick={run} disabled={running}>
          {running ? "Đang chạy..." : "Chạy Agent"}
        </button>
      </div>
      {events.length > 0 && (
        <div className="bg-slate-800 rounded p-3 text-sm space-y-1">
          <p className="text-slate-400 font-semibold">Hành trình agent (LangGraph):</p>
          {events.map((e, i) => (
            <p key={i} className="text-slate-300">▸ <b className="text-purple-300">{e.node}</b> — {e.summary}</p>
          ))}
        </div>
      )}
      {answer && <div className="bg-slate-800 rounded p-3 whitespace-pre-wrap">{answer}</div>}
    </div>
  );
}

/* ---------------- RAG (upload + hỏi đáp citation) ---------------- */
function RagTab() {
  const [docs, setDocs] = useState<any[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<any>(null);
  const [error, setError] = useState("");

  async function refresh() {
    setDocs(await api("/rag/documents"));
  }
  useEffect(() => { refresh().catch(console.error); }, []);

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await uploadFile("/rag/documents/upload", file);
      setError("");
      refresh();
    } catch (err: any) { setError(err.message); }
  }

  async function ask() {
    setAnswer(null); setError("");
    try {
      setAnswer(await api("/rag/ask", { method: "POST", body: JSON.stringify({ question }) }));
    } catch (err: any) { setError(err.message); }
  }

  return (
    <div className="p-4 space-y-3 overflow-y-auto">
      <label className="inline-block bg-slate-700 rounded px-3 py-2 cursor-pointer text-sm">
        📄 Upload tài liệu (PDF/DOCX/CSV/TXT)
        <input className="hidden" type="file" onChange={upload} accept=".pdf,.docx,.csv,.xlsx,.txt,.md" />
      </label>
      {error && <p className="text-red-400 text-sm">{error}</p>}
      <ul className="text-sm text-slate-300">
        {docs.map((d) => <li key={d.id}>📄 {d.title} — {d.chunks} chunks · indexed: {d.indexed}</li>)}
      </ul>
      <div className="flex gap-2">
        <input className="flex-1 bg-slate-800 rounded p-2 text-white" value={question}
               onChange={(e) => setQuestion(e.target.value)} placeholder="Hỏi về tài liệu của bạn..." />
        <button className="bg-emerald-600 px-4 rounded text-white" onClick={ask}>Hỏi</button>
      </div>
      {answer && (
        <div className="bg-slate-800 rounded p-3 whitespace-pre-wrap">
          {answer.answer}
          <div className="meta mt-2 text-xs text-sky-300">
            📌 {answer.sources.map((s: any) => `[${s.title}${s.page ? ", trang " + s.page : ""}]`).join(" ")}
          </div>
        </div>
      )}
    </div>
  );
}

/* ---------------- DATA (upload CSV + ops + Plotly chart) ---------------- */
function DataTab() {
  const [datasetId, setDatasetId] = useState<number | null>(null);
  const [summary, setSummary] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const created = await uploadFile("/data/upload", file);
      setDatasetId(created.id);
      setError("");
      setSummary(await api(`/data/${created.id}/summary`));
    } catch (err: any) { setError(err.message); }
  }

  async function runOp(operation: string, params: any = {}) {
    if (!datasetId) return;
    try {
      setResult(await api(`/data/${datasetId}/analyze`, {
        method: "POST", body: JSON.stringify({ operation, params }),
      }));
    } catch (err: any) { setError(err.message); }
  }

  async function chart() {
    if (!datasetId) return;
    try {
      const spec = await api(`/data/${datasetId}/chart`, {
        method: "POST", body: JSON.stringify({ kind: "bar", labels_col: "san_pham", values_col: "doanh_thu" }),
      });
      (window as any).Plotly.newPlot("chart", spec.plotly_json.data, spec.plotly_json.layout);
    } catch (err: any) { setError(err.message); }
  }

  return (
    <div className="p-4 space-y-3 overflow-y-auto">
      <label className="inline-block bg-slate-700 rounded px-3 py-2 cursor-pointer text-sm">
        📊 Upload CSV/Excel
        <input className="hidden" type="file" accept=".csv,.xlsx,.xls" onChange={upload} />
      </label>
      {error && <p className="text-red-400 text-sm">{error}</p>}
      {summary && (
        <div className="bg-slate-800 rounded p-3 text-sm">
          {summary.rows} dòng · cột: {summary.columns.join(", ")}
          <div className="flex gap-2 mt-2">
            <button className="bg-slate-700 px-2 py-1 rounded text-xs" onClick={() => runOp("describe")}>describe</button>
            <button className="bg-slate-700 px-2 py-1 rounded text-xs" onClick={() => runOp("head", { n: 5 })}>head 5</button>
            <button className="bg-slate-700 px-2 py-1 rounded text-xs" onClick={() => runOp("columns")}>columns</button>
            <button className="bg-purple-700 px-2 py-1 rounded text-xs" onClick={chart}>📊 vẽ biểu đồ</button>
          </div>
        </div>
      )}
      {result && <pre className="bg-slate-800 rounded p-3 text-xs overflow-x-auto">{JSON.stringify(result.result, null, 2)}</pre>}
      <div id="chart" />
    </div>
  );
}

/* ---------------- MEMORY ---------------- */
function MemoryTab() {
  const [memory, setMemory] = useState<any>({ preferences: {}, facts: [] });
  const [key, setKey] = useState("");
  const [value, setValue] = useState("");
  const [fact, setFact] = useState("");

  async function refresh() { setMemory(await api("/memory")); }
  useEffect(() => { refresh().catch(console.error); }, []);

  return (
    <div className="p-4 space-y-4 overflow-y-auto text-sm">
      <div className="bg-slate-800 rounded p-3">
        <p className="font-semibold text-slate-300 mb-2">🧠 Memory (G8) — AI tự nhận context này mỗi lượt chat</p>
        <p className="text-slate-400">Preferences: {JSON.stringify(memory.preferences)}</p>
        <ul className="text-slate-400">Facts: {memory.facts.map((f: any) => f.content).join(" · ") || "(trống)"}</ul>
      </div>
      <div className="flex gap-2">
        <input className="bg-slate-800 rounded p-2 text-white flex-1" value={key} onChange={(e) => setKey(e.target.value)} placeholder="key (vd: language)" />
        <input className="bg-slate-800 rounded p-2 text-white flex-1" value={value} onChange={(e) => setValue(e.target.value)} placeholder="value" />
        <button className="bg-emerald-600 px-3 rounded text-white" onClick={async () => {
          await api(`/memory/preferences/${key}`, { method: "PUT", body: JSON.stringify({ key, value }) });
          setKey(""); setValue(""); refresh();
        }}>Lưu</button>
      </div>
      <div className="flex gap-2">
        <input className="bg-slate-800 rounded p-2 text-white flex-1" value={fact} onChange={(e) => setFact(e.target.value)} placeholder="Thêm fact (vd: Toi ten Nam)" />
        <button className="bg-emerald-600 px-3 rounded text-white" onClick={async () => {
          await api("/memory/facts", { method: "POST", body: JSON.stringify({ content: fact }) });
          setFact(""); refresh();
        }}>Thêm fact</button>
      </div>
    </div>
  );
}

/* ---------------- APP ---------------- */
export default function App() {
  const [tab, setTab] = useState<Tab>("chat");
  if (!isLoggedIn()) return <Login />;

  return (
    <div className="h-screen flex flex-col bg-slate-900 text-slate-200">
      <header className="flex items-center justify-between px-4 py-3 bg-slate-800 border-b border-slate-700">
        <h1 className="font-bold text-white">🤖 OmniAI</h1>
        <div className="flex gap-1">
          {TABS.map((t) => (
            <button key={t.key} onClick={() => setTab(t.key)}
                    className={`px-3 py-1 rounded text-sm ${tab === t.key ? "bg-blue-600 text-white" : "text-slate-300 hover:bg-slate-700"}`}>
              {t.label}
            </button>
          ))}
        </div>
        <button className="text-slate-400 text-sm hover:text-white"
                onClick={() => { clearToken(); location.reload(); }}>
          Đăng xuất
        </button>
      </header>
      <main className="flex-1 min-h-0">
        {tab === "chat" && <ChatTab />}
        {tab === "agent" && <AgentTab />}
        {tab === "rag" && <RagTab />}
        {tab === "data" && <DataTab />}
        {tab === "memory" && <MemoryTab />}
      </main>
    </div>
  );
}

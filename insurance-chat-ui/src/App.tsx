import React, { useEffect, useMemo, useRef, useState } from "react";
import { PolicySummaryCard, ClaimStatusTable } from "./components/InsuranceCards";

// Tailwind is assumed to be available (index.css includes Tailwind base/components/utilities)
// This component expects a backend endpoint at POST /api/chat with JSON body:
// { text: string, thread_id?: string }
// and JSON response: { reply: string, expected_output?: object, route?: string }

// ---- UI helpers ----
function classNames(...xs: (string | false | null | undefined)[]) {
  return xs.filter(Boolean).join(" ");
}

type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  expected_output?: any;
  ui?: { type: "policy_details" | "claim_status"; data: any };
};

// ---- Helpers to render cards from structured outputs ----
function isPolicyPayload(obj: any): boolean {
  if (!obj || typeof obj !== "object") return false;
  const keys = Object.keys(obj);
  return (
    keys.includes("collision_coverage") ||
    keys.includes("deductible") ||
    keys.includes("plan")
  );
}

function isClaimPayload(obj: any): boolean {
  if (!obj || typeof obj !== "object") return false;
  const keys = Object.keys(obj);
  return keys.includes("claim_id") || (keys.includes("status") && keys.includes("policy_id"));
}

function parseLooseJSON(text: string): any | undefined {
  if (!text || typeof text !== "string") return undefined;
  const trimmed = text.trim();
  // Quick guard for obvious non-JSON
  if (!(trimmed.startsWith("{") || trimmed.startsWith("["))) return undefined;
  try {
    return JSON.parse(trimmed);
  } catch {
    // Try to coerce python-like prints into JSON
    try {
      const coerced = trimmed
        .replace(/'([^']*)'/g, '"$1"')
        .replace(/\bTrue\b/g, "true")
        .replace(/\bFalse\b/g, "false")
        .replace(/\bNone\b/g, "null");
      return JSON.parse(coerced);
    } catch {
      return undefined;
    }
  }
}

function shapeUiFromAny(output: any): { type: "policy_details" | "claim_status"; data: any } | undefined {
  if (output == null) return undefined;
  if (Array.isArray(output)) {
    if (output.length === 0) return undefined;
    if (isClaimPayload(output[0])) return { type: "claim_status", data: output };
  } else if (typeof output === "object") {
    if (isPolicyPayload(output)) return { type: "policy_details", data: output };
    if (isClaimPayload(output)) return { type: "claim_status", data: output };
  }
  return undefined;
}

function looksLikeJsonString(text?: string): boolean {
  if (!text) return false;
  const t = text.trim();
  return t.startsWith("{") || t.startsWith("[");
}



export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: crypto.randomUUID(),
      role: "assistant",
      content:
        "Welcome to Insurance Assistant! I can show your policy details, check claim status, submit a claim, and estimate premium changes. Try: 'policy details USER-001' or 'claim status 98765'.",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const threadId = useMemo(() => {
    // Persist one thread per tab/session
    const key = "agents-thread-id";
    const existing = window.sessionStorage.getItem(key);
    if (existing) return existing;
    const t = `web-${crypto.randomUUID()}`;
    window.sessionStorage.setItem(key, t);
    return t;
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, busy]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setBusy(true);

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
    };
    setMessages((m) => [...m, userMsg]);
    setInput("");

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, thread_id: threadId }),
      });
      if (!res.ok) {
        const errText = await res.text();
        throw new Error(errText || `HTTP ${res.status}`);
      }
      const data = await res.json();
      const assistantText: string = data.reply ?? "(no reply)";
      const expected: any = data.expected_output;
      let ui: any = data.ui;

      // If backend returned plain JSON in reply (no ui field), try to infer a card
      if (!ui && looksLikeJsonString(assistantText)) {
        const parsed = parseLooseJSON(assistantText);
        const shaped = shapeUiFromAny(parsed);
        if (shaped) {
          ui = shaped;
        }
      }

      // If we have a UI block, suppress raw JSON text in the bubble
      const contentToShow = ui ? "" : assistantText;

      setMessages((m) => [
        ...m,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: contentToShow,
          expected_output: expected,
          ui: ui,
        },
      ]);
    } catch (e: any) {
      setMessages((m) => [
        ...m,
        {
          id: crypto.randomUUID(),
          role: "system",
          content: `Error: ${e?.message || e}`,
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    void send(input);
  }

  return (
    <div className="min-h-screen w-full bg-zinc-100 text-zinc-900 flex flex-col">
      <header className="sticky top-0 z-10 border-b border-zinc-200 bg-white/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-none items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-600 text-white font-semibold">IA</span>
            <div className="font-semibold">Insurance Assistant</div>
            <div className="ml-3 rounded-full bg-zinc-100 px-2 py-0.5 text-xs text-zinc-600">orchestrator • memory</div>
          </div>
          <div className="text-xs text-zinc-500">thread: {threadId}</div>
        </div>
      </header>

      <main className="flex-1 overflow-hidden flex flex-col">
        {/* Messages Container - Takes available space */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="w-full">
            {messages.map((m) => (
              <MessageBubble key={m.id} msg={m} />
            ))}
            {busy && (
              <div className="flex gap-2 p-2 text-sm text-zinc-500">
                <div className="h-2 w-2 animate-bounce rounded-full bg-zinc-400" />
                <div className="h-2 w-2 animate-bounce rounded-full bg-zinc-400 [animation-delay:120ms]" />
                <div className="h-2 w-2 animate-bounce rounded-full bg-zinc-400 [animation-delay:240ms]" />
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        </div>

        {/* Input Container - Fixed at Bottom */}
        <div className="border-t border-zinc-200 bg-white px-4 py-4 mt-auto">
          <div className="w-full">
            <form onSubmit={onSubmit} className="flex items-center gap-3">
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder='Type a message… e.g., "What if I increase collision coverage from 50k to 80k?"'
                className="flex-1 rounded-xl border border-zinc-300 bg-white px-4 py-3 text-sm outline-none ring-indigo-200 focus:ring focus:border-indigo-500"
              />
              <button
                type="submit"
                disabled={busy || !input.trim()}
                className={classNames(
                  "rounded-xl px-6 py-3 text-sm font-medium shadow-sm transition-colors min-w-[80px]",
                  busy || !input.trim() 
                    ? "bg-gray-300 text-gray-600 cursor-not-allowed" 
                    : "bg-indigo-600 text-white hover:bg-indigo-700 hover:shadow-md"
                )}
              >
                Send
              </button>
            </form>
            
            <div className="mt-2 text-xs text-zinc-500 text-center">
              Tip: ask for policy details (USER-002), claim status (98765), submit a claim, or calculate premium.
            </div>
          </div>
        </div>
      </main>

      <footer className="px-4 py-3 text-center text-xs text-zinc-400 border-t border-zinc-200 bg-white">
        Built with OpenAI Agents SDK • Your backend should expose POST /api/chat
      </footer>
    </div>
  );
}

function MessageBubble({ msg }: { msg: ChatMessage }) {
  const isUser = msg.role === "user";
  const isSystem = msg.role === "system";
  return (
    <div className={classNames("my-2 flex w-full", isUser ? "justify-end" : "justify-start")}>      
      <div
        className={classNames(
          "max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm",
          isSystem && "bg-amber-50 text-amber-900 border border-amber-200",
          isUser && !isSystem && "bg-indigo-600 text-white",
          !isUser && !isSystem && "bg-zinc-100 text-zinc-900"
        )}
      >
        <div>{msg.content}</div>

        {msg.expected_output && (
          <div className="mt-2 overflow-hidden rounded-xl border border-zinc-200 bg-white">
            <div className="border-b bg-zinc-50 px-3 py-2 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">Expected Output</div>
            <pre className="max-h-72 overflow-auto px-3 py-2 text-[12px] leading-relaxed text-zinc-800">
              {JSON.stringify(msg.expected_output, null, 2)}
            </pre>
          </div>
        )}
                {/* NEW: UI components */}
        {msg.ui?.type === "policy_details" && (
          <div className="mt-3">
            <PolicySummaryCard data={msg.ui.data} />
          </div>
        )}

        {msg.ui?.type === "claim_status" && (
          <div className="mt-3">
            <ClaimStatusTable items={msg.ui.data} />
          </div>
        )}
      </div>
    </div>
  );
}

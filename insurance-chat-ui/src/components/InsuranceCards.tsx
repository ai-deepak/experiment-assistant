import React from "react";

// ---------------------------------------------------------------------------
// Lightweight UI components for rendering API results from your Agents backend
// - PolicySummaryCard
// - ClaimStatusTable
// Tailwind CSS classes are used for minimal styling.
// ---------------------------------------------------------------------------

// Shared formatters
export const formatCurrency = (n?: number) =>
  typeof n === "number" ? n.toLocaleString(undefined, { style: "currency", currency: "USD" }) : "—";

export const formatNumber = (n?: number) =>
  typeof n === "number" ? n.toLocaleString() : "—";

export const formatBool = (b?: boolean) => (b ? "Yes" : b === false ? "No" : "—");

export const formatDate = (iso?: string) => {
  if (!iso) return "—";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso; // fallback if server sends non-ISO
  return d.toLocaleString();
};

// ---------------------------------------------------------------------------
// PolicySummaryCard
// ---------------------------------------------------------------------------
export type PolicySummary = {
  user_id?: string;
  policy_id?: string;
  plan?: string; // e.g., "Silver", "Gold", "Platinum"
  collision_coverage?: number; // e.g., 30000
  roadside_assistance?: boolean; // true/false
  deductible?: number; // e.g., 750
};

export function PolicySummaryCard({ data, title }: { data: PolicySummary; title?: string }) {
  const {
    user_id,
    policy_id,
    plan,
    collision_coverage,
    roadside_assistance,
    deductible,
  } = data || {};

  return (
    <div className="w-full overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b bg-zinc-50 px-4 py-3">
        <div className="text-sm font-semibold text-zinc-800">
          {title || "Policy Summary"}
        </div>
        {plan && (
          <span className="rounded-full bg-indigo-600/10 px-2.5 py-1 text-xs font-medium text-indigo-700">
            {plan}
          </span>
        )}
      </div>

      <div className="grid gap-3 p-4 sm:grid-cols-2">
        {user_id && (
          <KV label="User ID" value={<code className="text-[12px]">{user_id}</code>} />
        )}
        {policy_id && (
          <KV label="Policy ID" value={<code className="text-[12px]">{policy_id}</code>} />
        )}
        <KV label="Collision Coverage" value={formatCurrency(collision_coverage)} />
        <KV label="Roadside Assistance" value={formatBool(roadside_assistance)} />
        <KV label="Deductible" value={formatCurrency(deductible)} />
      </div>
    </div>
  );
}

function KV({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between rounded-xl border border-zinc-100 bg-zinc-50 px-3 py-2">
      <div className="text-[12px] font-medium text-zinc-500">{label}</div>
      <div className="text-[13px] text-zinc-800">{value}</div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// ClaimStatusTable
// Accepts a single status object or a list. Renders responsive table.
// ---------------------------------------------------------------------------
export type ClaimStatus = {
  claim_id?: string;
  status?: string; // e.g., "Submitted", "In Review", "Approved", "Rejected"
  last_updated?: string; // ISO string or any date-like string
};

export function ClaimStatusTable({ items, title }: { items: ClaimStatus[] | ClaimStatus; title?: string }) {
  const rows = Array.isArray(items) ? items : [items];

  return (
    <div className="w-full overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm">
      <div className="border-b bg-zinc-50 px-4 py-3 text-sm font-semibold text-zinc-800">
        {title || "Claim Status"}
      </div>
      <div className="w-full overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-white">
            <tr className="border-b">
              <TH>Claim ID</TH>
              <TH>Status</TH>
              <TH>Last Updated</TH>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.claim_id || i} className="border-b hover:bg-zinc-50/60">
                <TD>{r.claim_id ? <code className="text-[12px]">{r.claim_id}</code> : "—"}</TD>
                <TD>
                  {r.status ? (
                    <span className="rounded-full bg-emerald-600/10 px-2 py-0.5 text-xs font-medium text-emerald-700">
                      {r.status}
                    </span>
                  ) : (
                    "—"
                  )}
                </TD>
                <TD>{formatDate(r.last_updated)}</TD>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function TH({ children }: { children: React.ReactNode }) {
  return <th className="px-3 py-2 text-[12px] font-semibold text-zinc-500">{children}</th>;
}

function TD({ children }: { children: React.ReactNode }) {
  return <td className="px-3 py-2 text-[13px] text-zinc-800">{children}</td>;
}

// ---------------------------------------------------------------------------
// Example: integrate into your existing MessageBubble
// ---------------------------------------------------------------------------
// In your App.tsx, adapt the message type to allow an optional UI hint.
// type ChatMessage = {
//   id: string;
//   role: "user" | "assistant" | "system";
//   content: string;
//   expected_output?: any;
//   ui?: { type: "policy_details" | "claim_status"; data: any };
// };
//
// Then in <MessageBubble> render conditionally:
//
// {msg.ui?.type === "policy_details" && (
//   <div className="mt-3"><PolicySummaryCard data={msg.ui.data} /></div>
// )}
//
// {msg.ui?.type === "claim_status" && (
//   <div className="mt-3"><ClaimStatusTable items={msg.ui.data} /></div>
// )}
//
// If your backend can't be changed to return msg.ui yet,
// you can infer from payload shape:
//   - if expected_output or data has keys ["plan","collision_coverage","deductible"], render PolicySummaryCard
//   - if it has keys like ["claim_id","status"] or a list of such, render ClaimStatusTable
// ---------------------------------------------------------------------------

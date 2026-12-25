"use client";

import React, { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { Search, Loader2, X } from "lucide-react";

const formatDateTime = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }) : "Never";

// Top-bar search: type a phone number or name, see when the customer was last contacted and their last feedback
export default function CustomerLookup() {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const term = q.trim();
    if (term.length < 2) {
      setResults([]);
      setLoading(false);
      return;
    }
    let cancelled = false;
    setLoading(true);
    const t = setTimeout(() => {
      api.contacts.lookup(term)
        .then((rows: any[]) => { if (!cancelled) setResults(rows); })
        .catch(() => { if (!cancelled) setResults([]); })
        .finally(() => { if (!cancelled) setLoading(false); });
    }, 250);
    return () => { cancelled = true; clearTimeout(t); };
  }, [q]);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  const showResults = open && q.trim().length >= 2;

  return (
    <div ref={boxRef} className="relative w-full max-w-md">
      <div className="flex items-center gap-2 px-3 py-2 rounded-xl border border-slate-800 bg-slate-950/60">
        <Search size={14} className="text-slate-500 shrink-0" />
        <input
          value={q}
          onChange={(e) => { setQ(e.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          placeholder="Find customer by phone or name…"
          className="flex-1 bg-transparent outline-none text-xs text-slate-200 placeholder:text-slate-600 min-w-0"
        />
        {loading && <Loader2 size={13} className="animate-spin text-amber-500" />}
        {q && (
          <button onClick={() => { setQ(""); setResults([]); }} className="text-slate-500 hover:text-slate-200 cursor-pointer" title="Clear">
            <X size={13} />
          </button>
        )}
      </div>

      {showResults && (
        <div className="absolute left-0 right-0 mt-2 z-50 rounded-xl border border-slate-800 bg-slate-900 shadow-2xl max-h-96 overflow-y-auto">
          {!loading && results.length === 0 && (
            <p className="p-4 text-xs text-slate-500 text-center">No customer found</p>
          )}
          {results.map((c) => (
            <div key={c.id} className="px-4 py-3 border-b border-slate-800 last:border-0">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm font-black text-slate-100 truncate">{c.full_name}</p>
                  <p className="text-[11px] text-slate-500">{c.phone || "No phone"} · {c.area || "No area"}</p>
                </div>
                <span className={`shrink-0 px-2 py-0.5 rounded-full text-[10px] font-black uppercase border ${c.is_active ? "border-emerald-500/40 text-emerald-400" : "border-slate-600 text-slate-400"}`}>
                  {c.is_active ? "Active" : "Inactive"}
                </span>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
                <div>
                  <p className="text-slate-500 font-bold uppercase tracking-wider text-[10px]">Last contacted</p>
                  <p className="text-slate-200 font-semibold">{formatDateTime(c.last_contacted_at)}</p>
                </div>
                <div>
                  <p className="text-slate-500 font-bold uppercase tracking-wider text-[10px]">Status</p>
                  <p className="text-slate-200 font-semibold">{c.status || "Waiting"}</p>
                </div>
              </div>
              <div className="mt-2 text-[11px]">
                <p className="text-slate-500 font-bold uppercase tracking-wider text-[10px]">Last feedback</p>
                <p className="text-slate-200 break-words">{c.feedback || "—"}</p>
              </div>
              {c.last_purchase_item && (
                <p className="mt-2 text-[11px] text-slate-400">Last bought: <span className="text-slate-200 font-semibold">{c.last_purchase_item}</span> on {formatDateTime(c.last_purchase_date)}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

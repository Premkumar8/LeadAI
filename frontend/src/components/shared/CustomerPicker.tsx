"use client";

import React, { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { Search, X } from "lucide-react";

type Props = {
  value: string;                       // selected customer id ("" for none)
  label: string;                       // selected customer's name, shown in the box
  onChange: (id: string, name: string) => void;
};

// Type a name or phone to find a customer; the full customer list is never loaded
export default function CustomerPicker({ value, label, onChange }: Props) {
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [results, setResults] = useState<any[]>([]);
  const boxRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const term = text.trim();
    if (!open || term.length < 2) { setResults([]); return; }
    let cancelled = false;
    const t = setTimeout(() => {
      api.contacts.lookup(term).then((rows: any[]) => { if (!cancelled) setResults(rows); }).catch(() => {});
    }, 250);
    return () => { cancelled = true; clearTimeout(t); };
  }, [text, open]);

  useEffect(() => {
    const onDown = (e: MouseEvent) => { if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, []);

  if (value) {
    return (
      <div className="w-full flex items-center justify-between gap-2 bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-slate-200">
        <span className="truncate">{label || "Linked customer"}</span>
        <button type="button" onClick={() => onChange("", "")} className="text-slate-500 hover:text-red-400 cursor-pointer" title="Remove link"><X size={13} /></button>
      </div>
    );
  }

  return (
    <div ref={boxRef} className="relative">
      <div className="flex items-center gap-2 bg-slate-950 border border-slate-800 focus-within:border-amber-500 rounded-xl px-3 py-2.5">
        <Search size={13} className="text-slate-500 shrink-0" />
        <input
          value={text}
          onChange={(e) => { setText(e.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          placeholder="Type a customer name or phone…"
          className="flex-1 bg-transparent outline-none text-xs text-slate-200 placeholder:text-slate-600 min-w-0"
        />
      </div>
      {open && text.trim().length >= 2 && (
        <div className="absolute left-0 right-0 mt-1 z-50 rounded-xl border border-slate-800 bg-slate-900 shadow-2xl max-h-56 overflow-y-auto">
          {results.length === 0 && <p className="p-3 text-xs text-slate-500">No customer found</p>}
          {results.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => { onChange(c.id, c.full_name); setText(""); setOpen(false); }}
              className="w-full text-left px-3 py-2 hover:bg-slate-800 cursor-pointer border-b border-slate-800 last:border-0"
            >
              <p className="text-xs font-bold text-slate-100 truncate">{c.full_name}</p>
              <p className="text-[10px] text-slate-500">{c.phone || "No phone"}{c.area ? ` · ${c.area}` : ""}</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

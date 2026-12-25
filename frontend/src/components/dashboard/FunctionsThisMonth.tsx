"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { CalendarDays, ChevronLeft, ChevronRight, Loader2 } from "lucide-react";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

const dayLabel = (iso: string) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short", day: "2-digit", month: "short" });

// Customers with a function (event) in the chosen month, nearest date first
export default function FunctionsThisMonth() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api.events.byMonth(year, month)
      .then((rows: any[]) => { if (!cancelled) setEvents(rows); })
      .catch(() => { if (!cancelled) setEvents([]); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [year, month]);

  const shift = (delta: number) => {
    const d = new Date(year, month - 1 + delta, 1);
    setYear(d.getFullYear());
    setMonth(d.getMonth() + 1);
  };

  return (
    <div className="bg-slate-900/40 backdrop-blur-md border border-slate-800/50 p-6 rounded-2xl shadow-lg">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
        <div className="flex items-center gap-2">
          <CalendarDays size={16} className="text-amber-400" />
          <h3 className="font-black text-slate-100 text-base">Functions in {MONTHS[month - 1]} {year}</h3>
          <span className="ml-1 px-2 py-0.5 rounded-full bg-slate-800 text-[11px] font-black text-slate-300">{events.length}</span>
        </div>
        <div className="flex items-center gap-1">
          <button onClick={() => shift(-1)} className="p-1.5 rounded-lg border border-slate-800 text-slate-400 hover:text-amber-400 hover:border-amber-500 cursor-pointer" title="Previous month"><ChevronLeft size={14} /></button>
          <button
            onClick={() => { setYear(now.getFullYear()); setMonth(now.getMonth() + 1); }}
            className="px-2.5 py-1 rounded-lg border border-slate-800 text-[11px] font-bold text-slate-300 hover:border-amber-500 cursor-pointer"
          >
            This month
          </button>
          <button onClick={() => shift(1)} className="p-1.5 rounded-lg border border-slate-800 text-slate-400 hover:text-amber-400 hover:border-amber-500 cursor-pointer" title="Next month"><ChevronRight size={14} /></button>
        </div>
      </div>

      {loading ? (
        <div className="py-8 flex justify-center"><Loader2 className="animate-spin text-amber-500" size={20} /></div>
      ) : events.length === 0 ? (
        <p className="text-sm text-slate-500 py-6 text-center">No functions scheduled this month.</p>
      ) : (
        <ul className="divide-y divide-slate-800">
          {events.map(ev => (
            <li key={ev.id} className="py-3 flex items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm font-black text-slate-100 truncate">{ev.customer_name}</p>
                <p className="text-[11px] text-slate-500 truncate">
                  {ev.event_name || "Function"}{ev.notes ? ` · ${ev.notes}` : ""}{ev.customer_phone ? ` · ${ev.customer_phone}` : ""}
                </p>
              </div>
              <div className="text-right shrink-0">
                <p className="text-xs font-black text-amber-400">{dayLabel(ev.event_date)}</p>
                {!ev.is_active && <p className="text-[10px] font-bold text-slate-500 uppercase">Inactive</p>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

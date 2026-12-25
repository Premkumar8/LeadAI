"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { maskPhone, maskEmail } from "@/lib/mask";
import { Download, Search, Loader2 } from "lucide-react";

const PAGE_SIZE = 50;

type HistoryRow = {
  sale_id: string;
  contact_id: string;
  customer_name: string;
  phone: string | null;
  email: string | null;
  area: string | null;
  campaign: string | null;
  jewellery_item: string | null;
  gold_grams: number;
  amount: number | null;
  sale_date: string | null;
};

type Campaign = { id: string; name: string };

function formatDate(iso: string | null) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export default function PurchaseHistoryPage() {
  const [q, setQ] = useState("");
  const [item, setItem] = useState("");
  const [campaignId, setCampaignId] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [page, setPage] = useState(1);
  const [rows, setRows] = useState<HistoryRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);

  useEffect(() => {
    api.campaigns.list().then((c: Campaign[]) => setCampaigns(c)).catch(() => setCampaigns([]));
  }, []);

  // Any filter change goes back to page 1
  useEffect(() => { setPage(1); }, [q, item, campaignId, from, to]);

  const filterParams = () => ({
    q: q.trim() || undefined,
    item: item.trim() || undefined,
    campaign_id: campaignId || undefined,
    date_from: from ? new Date(from + "T00:00:00").toISOString() : undefined,
    date_to: to ? new Date(new Date(to + "T00:00:00").getTime() + 86400000).toISOString() : undefined,
  });

  useEffect(() => {
    let cancelled = false;
    const timer = setTimeout(async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.sales.history({ ...filterParams(), page, page_size: PAGE_SIZE });
        if (!cancelled) {
          setRows(res.items);
          setTotal(res.total);
        }
      } catch (e: any) {
        if (!cancelled) setError(e.message || "Could not load purchases");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 250);
    return () => { cancelled = true; clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, item, campaignId, from, to, page]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const pageGrams = rows.reduce((sum, r) => sum + (r.gold_grams || 0), 0);

  const exportCsv = async () => {
    setExporting(true);
    try {
      const res: Response = await api.sales.historyExport(filterParams());
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "purchase-history.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setError(e.message || "Export failed");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Purchase History</h1>
          <p className="text-sm text-slate-400">Every purchase per customer, newest first. Filter, then export to Excel.</p>
        </div>
        <button
          onClick={exportCsv}
          disabled={exporting || total === 0}
          className="inline-flex items-center gap-2 bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-slate-950 font-semibold px-4 py-2 rounded-xl"
        >
          {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
          Export CSV ({total})
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-5 gap-3 bg-slate-900/40 border border-slate-900 p-4 rounded-2xl">
        <div className="md:col-span-2 relative">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-500" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Customer name, phone or area"
            className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-sm text-slate-100"
          />
        </div>
        <input
          value={item}
          onChange={(e) => setItem(e.target.value)}
          placeholder="Jewellery item"
          className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-100"
        />
        <select
          value={campaignId}
          onChange={(e) => setCampaignId(e.target.value)}
          className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-100"
        >
          <option value="">All campaigns</option>
          {campaigns.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <div className="flex gap-2">
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded-xl px-2 py-2 text-sm text-slate-100" aria-label="From date" />
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} className="w-full bg-slate-950 border border-slate-800 rounded-xl px-2 py-2 text-sm text-slate-100" aria-label="To date" />
        </div>
      </div>

      {error && <div className="text-sm text-rose-400 bg-rose-500/10 border border-rose-500/20 rounded-xl px-4 py-2">{error}</div>}

      <div className="bg-slate-900/40 border border-slate-900 rounded-2xl overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-left text-xs uppercase tracking-wider text-slate-500 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Phone</th>
              <th className="px-4 py-3">Jewellery</th>
              <th className="px-4 py-3 text-right">Gold (g)</th>
              <th className="px-4 py-3 text-right">Amount</th>
              <th className="px-4 py-3">Date</th>
              <th className="px-4 py-3">Campaign</th>
            </tr>
          </thead>
          <tbody className={loading ? "opacity-60" : ""}>
            {rows.map((r) => (
              <tr key={r.sale_id} className="border-b border-slate-900 hover:bg-slate-900/60">
                <td className="px-4 py-3 text-slate-100 font-medium">{r.customer_name}<div className="text-xs text-slate-500">{r.area || ""}</div></td>
                <td className="px-4 py-3 text-slate-400">{maskPhone(r.phone)}<div className="text-xs text-slate-500">{maskEmail(r.email)}</div></td>
                <td className="px-4 py-3 text-slate-300">{r.jewellery_item || "—"}</td>
                <td className="px-4 py-3 text-right text-slate-200">{(r.gold_grams || 0).toFixed(2)}</td>
                <td className="px-4 py-3 text-right text-slate-200">{r.amount == null ? "—" : `₹${r.amount.toLocaleString("en-IN")}`}</td>
                <td className="px-4 py-3 text-slate-300">{formatDate(r.sale_date)}</td>
                <td className="px-4 py-3 text-slate-400">{r.campaign || "—"}</td>
              </tr>
            ))}
            {!loading && rows.length === 0 && (
              <tr><td colSpan={7} className="px-4 py-10 text-center text-slate-500">No purchases match these filters.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-sm text-slate-400">
        <span>{total} purchases · {rows.length ? `${pageGrams.toFixed(2)} g on this page` : ""}</span>
        <div className="flex items-center gap-2">
          <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="px-3 py-1.5 rounded-lg border border-slate-800 disabled:opacity-40">Previous</button>
          <span>Page {page} of {totalPages}</span>
          <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)} className="px-3 py-1.5 rounded-lg border border-slate-800 disabled:opacity-40">Next</button>
        </div>
      </div>
    </div>
  );
}

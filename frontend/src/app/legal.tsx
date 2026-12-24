import React from "react";
import Link from "next/link";

// Shared shell for the public Terms and Privacy pages.
export function LegalShell({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-300 px-4 py-12">
      <div className="max-w-3xl mx-auto">
        <Link href="/login" className="text-xs text-amber-400 hover:text-amber-300">← Back to sign in</Link>
        <h1 className="text-3xl font-black text-white mt-4 mb-2">{title}</h1>
        <div className="mb-8 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-300">
          DRAFT for review by a qualified lawyer before use. Items in [square brackets] must be filled in by the company.
        </div>
        <div className="space-y-6 text-sm leading-relaxed">{children}</div>
        <p className="text-[11px] text-slate-600 mt-12">Last updated: [date]</p>
      </div>
    </div>
  );
}

export function Section({ heading, children }: { heading: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="text-base font-bold text-slate-100 mb-2">{heading}</h2>
      <div className="space-y-2">{children}</div>
    </section>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ShieldCheck } from "lucide-react";

type Role = "admin" | "manager" | "member";

interface StaffUser {
  id: string;
  name: string;
  email: string;
  role: Role;
  created_at?: string;
}

const ROLE_HELP: Record<Role, string> = {
  admin: "Full access, including deleting customers and campaigns, and managing staff.",
  manager: "Works with customers, campaigns and sales. Cannot manage staff.",
  member: "Telecalling and sales entry only. Cannot delete records.",
};

export default function TeamAccessPage() {
  const [me, setMe] = useState<StaffUser | null>(null);
  const [users, setUsers] = useState<StaffUser[]>([]);
  const [error, setError] = useState("");
  const [savingId, setSavingId] = useState<string | null>(null);
  const [notice, setNotice] = useState("");

  const load = async () => {
    setError("");
    try {
      const [self, list] = await Promise.all([api.auth.getMe(), api.auth.listUsers()]);
      setMe(self);
      setUsers(list);
    } catch (err: any) {
      setError(err.message || "Could not load staff accounts.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const changeRole = async (target: StaffUser, role: Role) => {
    setNotice("");
    setError("");
    setSavingId(target.id);
    try {
      const updated = await api.auth.setUserRole(target.id, role);
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? { ...u, role: updated.role } : u)));
      setNotice(`${target.name} is now ${role}.`);
    } catch (err: any) {
      setError(err.message || "Could not change role.");
    } finally {
      setSavingId(null);
    }
  };

  if (error && !me) {
    return (
      <div className="p-6">
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</div>
      </div>
    );
  }

  return (
    <div className="p-6 max-w-4xl">
      <div className="flex items-center gap-3 mb-6">
        <ShieldCheck className="text-amber-400" size={22} />
        <div>
          <h1 className="text-xl font-bold text-slate-100">Team & Access</h1>
          <p className="text-sm text-slate-500">Choose what each staff member can do. Only admins see this page.</p>
        </div>
      </div>

      {error && <div className="mb-4 rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</div>}
      {notice && <div className="mb-4 rounded-xl border border-emerald-500/20 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{notice}</div>}

      <div className="rounded-2xl border border-slate-800 bg-slate-900/40 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-slate-900/80 text-xs uppercase tracking-wider text-slate-500">
            <tr>
              <th className="text-left px-4 py-3">Name</th>
              <th className="text-left px-4 py-3">Email</th>
              <th className="text-left px-4 py-3">Role</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => {
              const isSelf = me?.id === u.id;
              return (
                <tr key={u.id} className="border-t border-slate-800">
                  <td className="px-4 py-3 text-slate-200">
                    {u.name} {isSelf && <span className="ml-1 text-[10px] text-amber-400">(you)</span>}
                  </td>
                  <td className="px-4 py-3 text-slate-400">{u.email}</td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      disabled={savingId === u.id || isSelf}
                      onChange={(e) => changeRole(u, e.target.value as Role)}
                      className="bg-slate-950 border border-slate-800 rounded-lg px-2 py-1.5 text-slate-200 disabled:opacity-50"
                      title={isSelf ? "You cannot change your own role" : ROLE_HELP[u.role]}
                    >
                      <option value="admin">Admin</option>
                      <option value="manager">Manager</option>
                      <option value="member">Member</option>
                    </select>
                  </td>
                </tr>
              );
            })}
            {users.length === 0 && !error && (
              <tr><td colSpan={3} className="px-4 py-6 text-center text-slate-500">No staff accounts yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="mt-5 grid gap-2 text-xs text-slate-500">
        {(Object.keys(ROLE_HELP) as Role[]).map((r) => (
          <p key={r}><span className="font-semibold text-slate-300 capitalize">{r}:</span> {ROLE_HELP[r]}</p>
        ))}
      </div>
    </div>
  );
}

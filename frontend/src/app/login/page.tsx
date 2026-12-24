"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { LogIn, ShieldCheck } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.auth.login(email, password);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Incorrect email or password.");
    } finally {
      setLoading(false);
    }
  };

  const googleClientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
  const googleDivRef = useRef<HTMLDivElement>(null);

  // Google Identity Services: Google shows its own button and returns a signed ID token
  // ("credential"). The backend verifies that token before it issues our session.
  useEffect(() => {
    if (!googleClientId) return;
    const init = () => {
      const gis = (window as any).google?.accounts?.id;
      if (!gis || !googleDivRef.current) return;
      gis.initialize({
        client_id: googleClientId,
        callback: async (resp: { credential: string }) => {
          setError("");
          setLoading(true);
          try {
            await api.auth.googleLogin({ credential: resp.credential });
            router.push("/dashboard");
          } catch (err: any) {
            setError(err.message || "Google authentication failed.");
          } finally {
            setLoading(false);
          }
        },
      });
      gis.renderButton(googleDivRef.current, { theme: "filled_black", size: "large", width: 320, text: "continue_with" });
    };
    if ((window as any).google?.accounts?.id) {
      init();
      return;
    }
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = init;
    document.head.appendChild(script);
  }, [googleClientId, router]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 px-4 relative overflow-hidden">
      {/* Background Decorative Blur */}
      <div className="absolute top-1/4 left-1/4 -translate-x-1/2 -translate-y-1/2 w-80 h-80 bg-amber-600/10 rounded-full blur-3xl"></div>
      <div className="absolute bottom-1/4 right-1/4 translate-x-1/2 translate-y-1/2 w-96 h-96 bg-amber-600/10 rounded-full blur-3xl"></div>

      <div className="w-full max-w-md bg-slate-900/40 backdrop-blur-md border border-slate-900 p-8 rounded-2xl shadow-2xl relative z-10 shadow-neon-accent">
        <div className="flex flex-col items-center mb-6">
          <div className="h-12 w-12 rounded-xl bg-gradient-to-tr from-amber-500 to-amber-400 flex items-center justify-center font-bold text-snow text-2xl shadow-lg shadow-amber-500/20 mb-3">
            A
          </div>
          <h1 className="text-2xl font-black tracking-tight text-white">Welcome to Swamy Jewellery</h1>
          <p className="text-sm text-slate-400 text-center mt-1">
            Enterprise Client Acquisition & Intelligence Hub
          </p>
        </div>

        {error && (
          <div className="mb-4 bg-red-500/10 border border-red-500/20 text-red-400 text-xs py-3 px-4 rounded-xl font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-350 uppercase tracking-wider mb-1">
              Email Address
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full bg-slate-950 border border-slate-805 border-slate-900 focus:border-amber-500 focus:ring-1 focus:ring-amber-500 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-650 outline-none transition-all"
              placeholder="you@company.com"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-355 uppercase tracking-wider mb-1">
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full bg-slate-950 border border-slate-805 border-slate-900 focus:border-amber-500 focus:ring-1 focus:ring-amber-500 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-650 outline-none transition-all"
              placeholder="••••••••"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-amber-600 to-amber-600 hover:from-amber-500 hover:to-amber-500 text-snow font-semibold text-sm py-2.5 rounded-xl transition-all shadow-lg shadow-amber-600/10 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
          >
            {loading ? (
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"></div>
            ) : (
              <>
                <LogIn size={16} />
                <span>Sign In Securely</span>
              </>
            )}
          </button>
        </form>

        <div className="relative my-6 flex items-center">
          <div className="flex-grow border-t border-slate-900"></div>
          <span className="mx-4 text-xs font-bold text-slate-500 uppercase">or</span>
          <div className="flex-grow border-t border-slate-900"></div>
        </div>

        {googleClientId ? (
          <div ref={googleDivRef} className="flex justify-center" />
        ) : (
          <p className="text-center text-xs text-slate-500">Google sign-in is not configured yet. Use your email and password.</p>
        )}

        <div className="mt-8 border-t border-slate-900 pt-4 flex items-center justify-center gap-1.5 text-[10px] text-slate-500 font-medium">
          <ShieldCheck size={12} className="text-amber-400" />
          <span>Secure staff dashboard</span>
        </div>
        <div className="mt-3 flex justify-center gap-4 text-[11px] text-slate-500">
          <Link href="/terms" className="hover:text-amber-400">Terms of Use</Link>
          <Link href="/privacy" className="hover:text-amber-400">Privacy Notice</Link>
        </div>
      </div>
    </div>
  );
}

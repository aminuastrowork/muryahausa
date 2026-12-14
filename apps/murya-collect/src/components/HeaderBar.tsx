"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { loadStoredUser, refreshCurrentUser } from "@/lib/api";
import type { UserProfile } from "@/types/murya";

export function HeaderBar() {
  const [user, setUser] = useState<UserProfile | null>(null);

  useEffect(() => {
    setUser(loadStoredUser());
    refreshCurrentUser().then((fresh) => {
      if (fresh) setUser(fresh);
    });

    const onAuthChanged = () => setUser(loadStoredUser());
    window.addEventListener("murya-auth-changed", onAuthChanged);
    return () => window.removeEventListener("murya-auth-changed", onAuthChanged);
  }, []);

  return (
    <header className="mb-4 flex items-center justify-between border-b border-slate-700/50 pb-3">
      <Link href="/" className="flex items-center gap-2.5">
        <span
          aria-hidden="true"
          className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/40 bg-gradient-to-br from-emerald-500/20 via-cyan-500/20 to-violet-500/20 text-base text-cyan-300 shadow-cosmo"
        >
          ✦
        </span>
        <div>
          <h1 className="bg-gradient-to-r from-emerald-300 via-cyan-200 to-violet-300 bg-clip-text text-base font-extrabold tracking-tight text-transparent">
            MuryaHausa
          </h1>
          <p className="text-[11px] text-slate-400">Cosmo Voice Lab • 3G PWA</p>
        </div>
      </Link>

      <Link
        href="/auth"
        className="flex min-h-[38px] items-center gap-1.5 rounded-full border border-indigo-400/30 bg-slate-900/80 px-3 text-xs font-semibold text-cyan-200 transition hover:border-cyan-400/60"
      >
        {user ? (
          <>
            <span>@{user.handle}</span>
            <span className="rounded-full bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-bold text-emerald-300">
              {user.points}p
            </span>
          </>
        ) : (
          <span>Sign In</span>
        )}
      </Link>
    </header>
  );
}

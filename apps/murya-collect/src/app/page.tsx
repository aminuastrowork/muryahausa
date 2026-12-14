"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { InstallPwaBanner } from "@/components/InstallPwaBanner";
import { loadStoredUser, refreshCurrentUser } from "@/lib/api";
import { countQueuedRecordings, syncQueuedRecordings } from "@/lib/offlineQueue";
import type { UserProfile } from "@/types/murya";

export default function HomePage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [queued, setQueued] = useState(0);
  const [syncMessage, setSyncMessage] = useState<string | null>(null);

  useEffect(() => {
    setUser(loadStoredUser());
    refreshCurrentUser().then((fresh) => {
      if (fresh) setUser(fresh);
    });
    countQueuedRecordings().then(setQueued).catch(() => undefined);

    const onAuthChanged = () => setUser(loadStoredUser());
    window.addEventListener("murya-auth-changed", onAuthChanged);
    return () => window.removeEventListener("murya-auth-changed", onAuthChanged);
  }, []);

  async function handleSyncNow() {
    setSyncMessage("Syncing queued clips...");
    const result = await syncQueuedRecordings();
    setQueued(result.remaining);
    window.dispatchEvent(new Event("murya-queue-updated"));
    setSyncMessage(
      result.synced > 0
        ? `Synced ${result.synced} clip(s) to cloud. ${result.remaining} remaining.`
        : `Sign in or reconnect to sync ${result.remaining} queued clip(s).`
    );
  }

  return (
    <div className="space-y-4">
      <InstallPwaBanner />

      <section className="cosmo-card rounded-3xl p-5 shadow-cosmo">
        {user ? (
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-widest text-cyan-300">
                Verified Pilot
              </p>
              <h2 className="mt-0.5 text-xl font-extrabold text-white">@{user.handle}</h2>
              <p className="mt-1 text-xs text-slate-300">
                Dialect: <span className="font-semibold capitalize text-emerald-300">{user.dialect}</span>{" "}
                • <span className="font-semibold text-violet-300">{user.points} pts</span>
              </p>
            </div>
            <Link
              href="/auth"
              className="min-h-[40px] rounded-xl border border-slate-600/70 bg-slate-900/70 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:border-cyan-400"
            >
              Account
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            <p className="text-[11px] font-semibold uppercase tracking-widest text-cyan-300">
              Open Hausa Voice Mission
            </p>
            <h2 className="text-xl font-extrabold text-white">Barka da zuwa MuryaHausa</h2>
            <p className="text-sm leading-relaxed text-slate-300">
              Sign in or create your contributor account to record Kano, Sokoto, Zaria, Bauchi, or
              Engausa voice clips and earn rewards across devices.
            </p>
            <div className="grid grid-cols-2 gap-2.5 pt-1">
              <Link
                href="/auth?mode=register"
                className="flex min-h-[46px] items-center justify-center rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-3 text-xs font-bold text-slate-950 shadow-cosmo"
              >
                Create Account
              </Link>
              <Link
                href="/auth?mode=login"
                className="flex min-h-[46px] items-center justify-center rounded-2xl border border-indigo-400/30 bg-slate-900/80 px-3 text-xs font-semibold text-slate-100 hover:border-cyan-400"
              >
                Sign In
              </Link>
            </div>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Link
          href="/record"
          className="cosmo-card group rounded-3xl border-emerald-400/30 p-5 transition hover:border-emerald-400/70"
        >
          <p className="text-[11px] font-semibold uppercase tracking-widest text-emerald-300">
            Speak Mission
          </p>
          <h3 className="mt-1 text-lg font-extrabold text-white group-hover:text-emerald-200">
            Yi Magana
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            Record low-bandwidth Hausa &amp; Engausa clips with live waveform &amp; offline vault.
          </p>
        </Link>

        <Link
          href="/validate"
          className="cosmo-card group rounded-3xl border-violet-400/30 p-5 transition hover:border-violet-400/70"
        >
          <p className="text-[11px] font-semibold uppercase tracking-widest text-violet-300">
            Peer Review
          </p>
          <h3 className="mt-1 text-lg font-extrabold text-white group-hover:text-violet-200">
            Tabbatar
          </h3>
          <p className="mt-1 text-xs text-slate-300">
            Listen to saved recordings and cast 2-vote consensus approvals.
          </p>
        </Link>
      </div>

      {queued > 0 && (
        <section className="cosmo-card rounded-2xl border-amber-400/40 bg-amber-500/10 p-4">
          <div className="flex items-center justify-between gap-2">
            <div>
              <p className="text-sm font-semibold text-amber-200">
                {queued} clip(s) stored in offline vault
              </p>
              {syncMessage && <p className="text-xs text-amber-100/90">{syncMessage}</p>}
            </div>
            <button
              type="button"
              onClick={handleSyncNow}
              className="min-h-[44px] rounded-xl bg-amber-400 px-3.5 text-xs font-bold text-slate-950 hover:bg-amber-300"
            >
              Sync Now
            </button>
          </div>
        </section>
      )}
    </div>
  );
}

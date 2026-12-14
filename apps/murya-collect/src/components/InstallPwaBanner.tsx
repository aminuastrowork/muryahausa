"use client";

import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export function InstallPwaBanner() {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  if (!deferredPrompt || dismissed) return null;

  async function handleInstall() {
    if (!deferredPrompt) return;
    await deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    setDeferredPrompt(null);
  }

  return (
    <div className="cosmo-card flex items-center justify-between gap-3 rounded-2xl border-cyan-400/30 px-4 py-3 shadow-cosmo">
      <div>
        <p className="text-xs font-bold text-cyan-200">Install MuryaHausa PWA</p>
        <p className="text-[11px] text-slate-300">
          Add to home screen for instant offline recording on 3G.
        </p>
      </div>
      <div className="flex items-center gap-1.5">
        <button
          type="button"
          onClick={() => setDismissed(true)}
          className="rounded-lg px-2 py-2 text-xs text-slate-400 hover:text-white"
        >
          Later
        </button>
        <button
          type="button"
          onClick={handleInstall}
          className="min-h-[38px] rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-3 text-xs font-bold text-slate-950"
        >
          Install
        </button>
      </div>
    </div>
  );
}

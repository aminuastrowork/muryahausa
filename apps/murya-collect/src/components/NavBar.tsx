"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { countQueuedRecordings, syncQueuedRecordings } from "@/lib/offlineQueue";

const NAV_ITEMS = [
  { href: "/", label: "Hub", icon: "✦" },
  { href: "/record", label: "Yi Magana", icon: "◉" },
  { href: "/validate", label: "Tabbatar", icon: "✓" },
  { href: "/leaderboard", label: "Orbit", icon: "★" },
];

export function NavBar() {
  const pathname = usePathname();
  const [isOnline, setIsOnline] = useState(true);
  const [queuedCount, setQueuedCount] = useState(0);

  useEffect(() => {
    setIsOnline(navigator.onLine);
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    }

    const refreshQueue = () => {
      countQueuedRecordings().then(setQueuedCount).catch(() => undefined);
    };
    refreshQueue();

    const handleOnline = async () => {
      setIsOnline(true);
      await syncQueuedRecordings().catch(() => undefined);
      refreshQueue();
    };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    window.addEventListener("murya-queue-updated", refreshQueue);

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
      window.removeEventListener("murya-queue-updated", refreshQueue);
    };
  }, []);

  return (
    <nav
      aria-label="Primary navigation"
      className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-700/50 bg-[#070b1a]/90 pb-[max(0.35rem,env(safe-area-inset-bottom))] pt-1.5 backdrop-blur-xl"
    >
      <div className="mx-auto max-w-lg px-2.5">
        {(!isOnline || queuedCount > 0) && (
          <div className="mb-1.5 flex items-center justify-between rounded-lg border border-amber-400/30 bg-amber-500/10 px-2.5 py-1 text-[11px] text-amber-200">
            <span>{isOnline ? "Telemetry Online" : "Offline Vault Active"}</span>
            {queuedCount > 0 && <span className="font-bold">{queuedCount} queued</span>}
          </div>
        )}
        <ul className="grid grid-cols-4 gap-1.5">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={`flex min-h-[48px] flex-col items-center justify-center rounded-xl px-1 text-[11px] font-semibold transition-all ${
                    active
                      ? "bg-gradient-to-r from-emerald-500/90 to-cyan-500/90 text-slate-950 shadow-cosmo"
                      : "text-slate-300 hover:bg-slate-800/70 hover:text-white"
                  }`}
                >
                  <span aria-hidden="true" className="text-sm leading-none">
                    {item.icon}
                  </span>
                  <span className="mt-1 leading-none">{item.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </div>
    </nav>
  );
}

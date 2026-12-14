import Link from "next/link";

export default function OfflinePage() {
  return (
    <div className="cosmo-card space-y-3 rounded-3xl p-6 text-center shadow-cosmo">
      <p className="text-xs font-semibold uppercase tracking-widest text-amber-300">Offline Vault</p>
      <h2 className="text-lg font-extrabold text-white">You are currently offline</h2>
      <p className="text-xs leading-relaxed text-slate-300">
        Your previously cached screens and any recordings saved in IndexedDB remain safe. Reconnect
        to sync queued clips or fetch new prompts.
      </p>
      <Link
        href="/"
        className="inline-flex min-h-[44px] items-center justify-center rounded-2xl bg-gradient-to-r from-emerald-500 to-cyan-500 px-4 text-xs font-bold text-slate-950"
      >
        Return to Hub
      </Link>
    </div>
  );
}

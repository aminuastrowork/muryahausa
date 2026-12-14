"use client";

import { useEffect, useState } from "react";
import { fetchLeaderboard } from "@/lib/api";
import type { LeaderboardEntry } from "@/types/murya";

export default function LeaderboardPage() {
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchLeaderboard(25)
      .then(setEntries)
      .catch((err) => setError(err instanceof Error ? err.message : "Could not load leaderboard"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-lg font-extrabold text-white">Cosmic Orbit Leaderboard</h2>
        <p className="text-xs text-slate-300">
          +10 points per validated recording • +2 points per peer validation vote
        </p>
      </div>

      {loading ? (
        <p className="cosmo-card rounded-3xl p-6 text-center text-sm text-slate-400">
          Loading rankings...
        </p>
      ) : error ? (
        <p className="rounded-2xl border border-rose-400/40 bg-rose-500/10 p-4 text-xs font-medium text-rose-200">
          {error}
        </p>
      ) : entries.length === 0 ? (
        <p className="cosmo-card rounded-3xl p-6 text-center text-sm text-slate-300">
          No contributors yet. Be the first to record!
        </p>
      ) : (
        <div className="space-y-2.5">
          {entries.map((item) => (
            <div
              key={item.user_id}
              className="cosmo-card flex items-center justify-between rounded-2xl px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-full border border-cyan-400/40 bg-cyan-400/10 text-xs font-extrabold text-cyan-200">
                  #{item.rank}
                </span>
                <div>
                  <p className="text-sm font-bold text-white">@{item.handle}</p>
                  <p className="text-xs text-slate-300">
                    <span className="capitalize text-violet-300">{item.dialect}</span> •{" "}
                    {item.validated_clips} validated • {item.votes_cast} votes
                  </p>
                </div>
              </div>
              <span className="text-sm font-extrabold text-emerald-300">{item.points} pts</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

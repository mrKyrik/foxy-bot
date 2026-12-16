// Overview loading / empty / error classification (pure, testable).
//
// 'loading' = no stats yet and no error (incl. no active guild yet —
// the zero-guild experience itself lives in MainLayout/NoGuildState and
// is not rendered here). 'error' = no stats and a load failed.
// With stats present the panel is 'ready' (recent logs exist) or
// 'empty' (no recent logs) even while a background refresh is running
// or failed — the loadError banner then describes stale data, it must
// not replace the ledger with an error/loading card.
export function classifyOverview({ activeGuildId, loading, loadError, stats } = {}) {
  void activeGuildId; void loading;
  if (stats) {
    return Array.isArray(stats.recent_logs) && stats.recent_logs.length > 0
      ? 'ready'
      : 'empty';
  }
  if (loadError) return 'error';
  return 'loading';
}

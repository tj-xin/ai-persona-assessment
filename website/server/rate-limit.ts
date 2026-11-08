// Fixed, process-wide limits. No client IP or unbounded per-key state.
export function fixedWindow(limit: number, duration = 60000) {
  let resetAt = 0;
  let used = 0;
  return (now = Date.now()) => {
    if (now >= resetAt) {
      resetAt = now + duration;
      used = 0;
    }
    if (used >= limit) return Math.ceil((resetAt - now) / 1000);
    used++;
    return 0;
  };
}

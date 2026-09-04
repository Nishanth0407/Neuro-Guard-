/**
 * Evaluates whether a given time (defaulting to current client time)
 * falls within the configured [restricted_start, restricted_end] window.
 *
 * Matches the backend 4-tier decision engine logic in backend/evidence.py:
 * - Normal daytime range (e.g. 09:00 -> 18:00): start <= current <= end
 * - Overnight range spanning midnight (e.g. 22:00 -> 06:00): current >= start || current <= end
 * - 24-hour range (e.g. 00:00 -> 23:59 or 00:00 -> 00:00): true
 */
export const checkIsRestrictedHours = (
  startStr: string = '22:00',
  endStr: string = '06:00',
  now: Date = new Date()
): boolean => {
  const currentMin = now.getHours() * 60 + now.getMinutes();

  const parseMin = (s?: string, fallbackMin: number = 0): number => {
    if (!s || typeof s !== 'string') return fallbackMin;
    const parts = s.trim().split(':').map((p) => parseInt(p, 10));
    if (parts.length >= 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
      const h = Math.max(0, Math.min(23, parts[0]));
      const m = Math.max(0, Math.min(59, parts[1]));
      return h * 60 + m;
    }
    return fallbackMin;
  };

  const startMin = parseMin(startStr, 22 * 60);
  const endMin = parseMin(endStr, 6 * 60);

  if (startMin === endMin || (startStr === '00:00' && (endStr === '23:59' || endStr === '00:00'))) {
    return true; // 24-hour continuous restricted zone
  } else if (startMin < endMin) {
    // Daytime range
    return currentMin >= startMin && currentMin <= endMin;
  } else {
    // Overnight range (e.g. 22:00 -> 06:00)
    return currentMin >= startMin || currentMin <= endMin;
  }
};

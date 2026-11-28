// UV index helpers: WHO categories and daily summaries of MET Norway's hourly clear-sky UV index.

/** WHO categories: 0-2 low, 3-5 moderate, 6-7 high, 8-10 very high, 11+ extreme */
export const UV_COLOR = ['#4eb400', '#f7e400', '#f85900', '#d8001d', '#998cff'];
export const UV_NAMES = {
  fi: ['matala', 'kohtalainen', 'korkea', 'erittäin korkea', 'äärimmäinen'],
  en: ['low', 'moderate', 'high', 'very high', 'extreme'],
};
/** Sun protection is advised from UV index 3 up (WHO). */
export const UV_PROTECT = 3;

/** UV index as reported: rounded to a whole number (WHO). */
export const uvRound = (v: number) => Math.round(v);

export function uvLevel(v: number): number {
  const r = uvRound(v);
  return r <= 2 ? 0 : r <= 5 ? 1 : r <= 7 ? 2 : r <= 10 ? 3 : 4;
}

export const uvColor = (v: number) => UV_COLOR[uvLevel(v)];

export interface UvDay {
  /** local date YYYY-MM-DD */
  date: string;
  max: number;
  /** local hour of the peak */
  peak: number;
  /** local hours [from, to) when the index is at least 3, or null */
  protect: [number, number] | null;
  /** hours covered (a partial day has fewer than 24) */
  hours: number;
  /** covers the hours around solar noon (10-16 local), so the max is the day's max */
  midday: boolean;
}

function localParts(t: number, tz: string): { date: string; hour: number } {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(t));
  const g = (k: string) => p.find((x) => x.type === k)!.value;
  return { date: `${g('year')}-${g('month')}-${g('day')}`, hour: Number(g('hour')) };
}

export function localDate(t: Date | number, tz: string): string {
  return localParts(typeof t === 'number' ? t : t.getTime(), tz).date;
}

/** Hourly values (from `start`, ISO UTC) grouped into local days. */
export function uvDays(start: string, values: number[], tz: string): UvDay[] {
  const t0 = Date.parse(start);
  const days = new Map<string, { h: number; v: number }[]>();
  values.forEach((v, i) => {
    const { date, hour } = localParts(t0 + i * 3600_000, tz);
    if (!days.has(date)) days.set(date, []);
    days.get(date)!.push({ h: hour, v });
  });
  return [...days.entries()].map(([date, hs]) => {
    const top = hs.reduce((a, b) => (b.v > a.v ? b : a));
    const over = hs.filter((x) => uvRound(x.v) >= UV_PROTECT);
    return {
      date,
      max: top.v,
      peak: top.h,
      protect: over.length ? [over[0].h, over[over.length - 1].h + 1] : null,
      hours: hs.length,
      midday: [10, 13, 16].every((h) => hs.some((x) => x.h === h)),
    };
  });
}

/** Clear-sky curve for today (local), one value per hour 0-23 (null outside the forecast). */
export function uvTodayCurve(start: string, values: number[], tz: string, today: string): (number | null)[] {
  const out: (number | null)[] = Array(24).fill(null);
  const t0 = Date.parse(start);
  values.forEach((v, i) => {
    const { date, hour } = localParts(t0 + i * 3600_000, tz);
    if (date === today) out[hour] = v;
  });
  return out;
}

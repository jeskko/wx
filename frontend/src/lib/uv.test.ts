import { describe, expect, it } from 'vitest';
import { uvDays, uvLevel, uvTodayCurve } from './uv';

// a midsummer-like clear-sky day: bell curve peaking at 13 local (10 UTC), max 6.2
const bell = (h: number) => Math.max(0, 6.2 * Math.cos(((h - 10) / 8) * (Math.PI / 2)));

describe('uv', () => {
  it('uses the WHO categories on the rounded index', () => {
    expect([0, 2.4, 2.5, 5.4, 5.5, 7.4, 7.6, 10.4, 10.5].map(uvLevel)).toEqual([0, 0, 1, 1, 2, 2, 3, 3, 4]);
  });

  it('groups hourly values into local days with the peak and the protection window', () => {
    // start at local midnight (21 UTC the day before, summer time)
    const vals = Array.from({ length: 48 }, (_, i) => Math.round(bell(((i + 21) % 24) - 0) * 10) / 10);
    const days = uvDays('2026-06-20T21:00:00Z', vals, 'Europe/Helsinki');
    expect(days.map((d) => d.date)).toEqual(['2026-06-21', '2026-06-22']);
    expect(days[0].max).toBe(6.2);
    expect(days[0].peak).toBe(13);
    expect(days[0].hours).toBe(24);
    expect(days[0].midday).toBe(true);
    // value >= 2.5 (rounds to 3) from 05 to 15 UTC = 08-18 local
    expect(days[0].protect).toEqual([8, 19]);
  });

  it('has no protection window on a low day', () => {
    const d = uvDays('2026-11-27T22:00:00Z', [0, 0.1, 0.2, 0.1], 'Europe/Helsinki');
    expect(d[0].protect).toBeNull();
  });

  it('builds a local-hour curve for today', () => {
    const c = uvTodayCurve('2026-06-21T05:00:00Z', [1, 2, 3], 'Europe/Helsinki', '2026-06-21');
    expect(c[8]).toBe(1);
    expect(c[10]).toBe(3);
    expect(c[7]).toBeNull();
  });
});

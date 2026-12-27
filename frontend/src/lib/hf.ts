/** hf-now.json: MUF per HF region with the F2 layer observed by NOAA GloTEC (see backend sources/glotec.py) */
export interface HfNowFile {
  updated: string;
  /** time of the ionosphere map */
  time: string;
  regions: { id: string; muf: number | null; median_muf: number | null; observed: boolean }[];
}

export interface HfNow {
  time: string;
  /** MHz by region id; only paths with observations behind them */
  muf: Record<string, number>;
}

/** maps come ~25 min late every 10 min; an older one no longer says "now" */
const MAX_AGE = 2 * 3600_000;

export function liveMuf(file: HfNowFile | null, now: Date): HfNow | null {
  if (!file || now.getTime() - Date.parse(file.time) > MAX_AGE) return null;
  const muf = Object.fromEntries(file.regions.filter((r) => r.observed && r.muf != null).map((r) => [r.id, r.muf!]));
  return Object.keys(muf).length ? { time: file.time, muf } : null;
}

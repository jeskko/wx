<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { MapLabel } from '../map/MapView.svelte';
  import type { Grid } from '../map/grid';
  import type { PressureCentre } from '../map/raster';
  export interface PressurePoint {
    name: string;
    lat: number;
    lon: number;
  }
  export interface PressureData {
    base: Basemap;
    /** hourly sea-level pressure, field 'p', starting 3 h before now */
    grid: Grid;
    centres: PressureCentre[][];
    labels: MapLabel[];
    points: PressurePoint[];
    origin: string;
  }

  /** 3-hour tendency (hPa) → [r, g, b, a]: falling red, rising blue, near-steady clear. */
  export function tendencyRgba(dp: number): [number, number, number, number] {
    const a = Math.abs(dp);
    if (!(a >= 0.7)) return [0, 0, 0, 0];
    const alpha = Math.round(255 * Math.min(0.62, 0.1 + a * 0.09));
    return dp < 0 ? [255, 70, 50, alpha] : [70, 190, 255, alpha];
  }

  /** Trend symbol for a 3-hour tendency, same thresholds as the current conditions slide. */
  export function trendArrow(dp: number): string {
    return dp > 0.7 ? '▲' : dp < -0.7 ? '▼' : '►';
  }

  export const ISOBAR_STEP = 4;
</script>

<script lang="ts">
  // Sea-level pressure for the next 48 h, animated: isobars, high/low centres, 3 h tendency.
  import MapView from '../map/MapView.svelte';
  import { fitLoop, loopFraction } from '../lib/loop';
  import { mapSize } from '../map/basemap';
  import { forward, pixel } from '../map/proj';
  import { contours } from '../map/contour';
  import { drawGridImage } from '../map/render';
  import { capitalize, num, time, weekday } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<PressureData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const LETTER = $derived(L === 'fi' ? { H: 'K', L: 'M' } : { H: 'H', L: 'L' });

  const LEGEND: { dp: number; fi: string; en: string }[] = [
    // two columns: falling on the left, rising on the right
    { dp: -4.5, fi: 'Laskee yli 3 hPa', en: 'Falling over 3 hPa' },
    { dp: 4.5, fi: 'Nousee yli 3 hPa', en: 'Rising over 3 hPa' },
    { dp: -2, fi: 'Laskee 1–3 hPa', en: 'Falling 1–3 hPa' },
    { dp: 2, fi: 'Nousee 1–3 hPa', en: 'Rising 1–3 hPa' },
  ];

  let canvas: HTMLCanvasElement | undefined = $state();
  let tLabel = $state(0);
  let progress = $state(0);
  let now = $state<{ p: number; dp: number }[]>([]);

  $effect(() => {
    if (!canvas) return;
    const g = data.grid;
    const { nx, ny } = g;
    const W = size.w;
    const H = size.h;
    const small = document.createElement('canvas');
    small.width = nx;
    small.height = ny;
    const sctx = small.getContext('2d')!;
    const img = sctx.createImageData(nx, ny);
    canvas.width = W;
    canvas.height = H;
    const c2d = canvas.getContext('2d')!;
    const px = pixel(data.base.extent, W, H);
    const toPx = (gx: number, gy: number) => px.fromMap(g.extent[0] + gx * g.step, g.extent[1] + gy * g.step);
    const pts = data.points.map((p) => forward(p.lat, p.lon));
    const font = getComputedStyle(canvas).fontFamily || 'sans-serif';
    const cur = new Float32Array(nx * ny);
    const tend = new Float32Array(nx * ny);

    // the frames start 3 h before now; the tendency needs 3 h of history
    const start = Math.max(3, g.timeIndex(ctx.now.getTime()));
    const end = g.times.length - 1;
    const span = Math.max(1, end - start);
    const plan = fitLoop(ctx.duration, 11000, 1500);
    const t0 = performance.now();
    let raf = 0;
    let lastKey = -1;

    /** field p at fractional time index tf into `out` */
    const interp = (tf: number, out: Float32Array) => {
      const i0 = Math.max(0, Math.min(end, Math.floor(tf)));
      const i1 = Math.min(end, i0 + 1);
      const ft = tf - i0;
      const a = g.field('p', i0);
      const b = g.field('p', i1);
      for (let k = 0; k < out.length; k++) out[k] = a[k] + (b[k] - a[k]) * ft;
    };

    const halo = (text: string, x: number, y: number, fill: string, sizePx: number, weight = 700) => {
      c2d.font = `${weight} ${sizePx}px ${font}`;
      c2d.lineWidth = Math.max(3, sizePx / 6);
      c2d.strokeStyle = 'rgba(0,0,0,0.8)';
      c2d.lineJoin = 'round';
      c2d.strokeText(text, x, y);
      c2d.fillStyle = fill;
      c2d.fillText(text, x, y);
    };

    const drawIsobars = (avoid: [number, number][]) => {
      let lo = Infinity;
      let hi = -Infinity;
      for (const v of cur) {
        if (v < lo) lo = v;
        if (v > hi) hi = v;
      }
      if (!Number.isFinite(lo)) return;
      const placed: [number, number][] = [];
      c2d.lineJoin = 'round';
      c2d.lineCap = 'round';
      for (let lv = Math.ceil(lo / ISOBAR_STEP) * ISOBAR_STEP; lv <= hi; lv += ISOBAR_STEP) {
        const lines = contours(cur, nx, ny, lv);
        c2d.strokeStyle = 'rgba(255,255,255,0.85)';
        c2d.lineWidth = lv % 20 === 0 ? 2.6 : 1.5;
        c2d.beginPath();
        for (const ln of lines) {
          ln.pts.forEach(([x, y], k) => {
            const [sx, sy] = toPx(x, y);
            if (k === 0) c2d.moveTo(sx, sy);
            else c2d.lineTo(sx, sy);
          });
          if (ln.closed) c2d.closePath();
        }
        c2d.stroke();
        // label open lines at one end (the more south-westerly one, so labels move smoothly)
        for (const ln of lines) {
          if (ln.closed || ln.pts.length < 6) continue;
          const a = toPx(...ln.pts[0]);
          const b = toPx(...ln.pts[ln.pts.length - 1]);
          let [x, y] = a[1] - a[0] >= b[1] - b[0] ? a : b;
          x = Math.min(W - 26, Math.max(26, x));
          y = Math.min(H - 12, Math.max(14, y));
          if (placed.some(([u, v]) => Math.abs(u - x) < 46 && Math.abs(v - y) < 22)) continue;
          if (avoid.some(([u, v]) => Math.abs(u - x) < 50 && Math.abs(v - y) < 60)) continue;
          placed.push([x, y]);
          c2d.textAlign = 'center';
          c2d.textBaseline = 'middle';
          halo(String(lv), x, y, '#fff', 15, 600);
        }
      }
    };

    /** centres at a fractional time, matched between the two frames (or faded in/out) */
    const centresAt = (tf: number) => {
      const i0 = Math.max(0, Math.min(end, Math.floor(tf)));
      const i1 = Math.min(end, i0 + 1);
      const ft = tf - i0;
      const A = data.centres[i0] ?? [];
      const B = data.centres[i1] ?? [];
      const near = (c: PressureCentre, list: PressureCentre[]) =>
        list.find((d) => d.kind === c.kind && Math.hypot(d.x - c.x, d.y - c.y) < 250_000);
      const shown: { c: PressureCentre; alpha: number }[] = [];
      for (const a of A) {
        const b = near(a, B);
        shown.push(
          b
            ? { c: { kind: a.kind, x: a.x + (b.x - a.x) * ft, y: a.y + (b.y - a.y) * ft, hpa: a.hpa + (b.hpa - a.hpa) * ft }, alpha: 1 }
            : { c: a, alpha: 1 - ft },
        );
      }
      for (const b of B) if (!near(b, A)) shown.push({ c: b, alpha: ft });
      const inset = 30;
      return shown
        .filter(({ alpha }) => alpha >= 0.05)
        .map(({ c, alpha }) => {
          const [x, y] = px.fromMap(c.x, c.y);
          const off = x < 0 || y < 0 || x > W || y > H;
          const cx = Math.min(W - inset, Math.max(inset, x));
          const cy = Math.min(H - inset - 14, Math.max(inset, y));
          return { c, alpha, x, y, off, cx, cy };
        });
    };

    const drawCentres = (list: ReturnType<typeof centresAt>) => {
      c2d.textAlign = 'center';
      c2d.textBaseline = 'middle';
      for (const { c, alpha, x, y, off, cx, cy } of list) {
        const colour = c.kind === 'L' ? '#ff5a46' : '#6fc0ff';
        c2d.globalAlpha = alpha * (off ? 0.85 : 1);
        halo(LETTER[c.kind], cx, cy, colour, off ? 30 : 44, 800);
        halo(String(Math.round(c.hpa)), cx, cy + (off ? 25 : 32), '#fff', off ? 15 : 18, 700);
        if (off) {
          // arrow from the pinned letter towards the real position
          const ang = Math.atan2(y - cy, x - cx);
          const ax = cx + Math.cos(ang) * 24;
          const ay = cy + Math.sin(ang) * 24;
          c2d.save();
          c2d.translate(ax, ay);
          c2d.rotate(ang);
          c2d.beginPath();
          c2d.moveTo(8, 0);
          c2d.lineTo(-3, -6);
          c2d.lineTo(-3, 6);
          c2d.closePath();
          c2d.fillStyle = colour;
          c2d.strokeStyle = 'rgba(0,0,0,0.8)';
          c2d.lineWidth = 2;
          c2d.stroke();
          c2d.fill();
          c2d.restore();
        }
        c2d.globalAlpha = 1;
      }
    };

    const draw = (ms: number) => {
      const f = loopFraction(ms - t0, plan);
      const tf = start + f * span;
      progress = f;
      const i0 = Math.min(end, Math.floor(tf));
      const i1 = Math.min(end, i0 + 1);
      tLabel = g.times[i0] + (g.times[i1] - g.times[i0]) * (tf - i0);
      const key = Math.round(tf * 30);
      if (key !== lastKey) {
        lastKey = key;
        interp(tf, cur);
        interp(tf - 3, tend);
        const d = img.data;
        for (let j = 0; j < ny; j++) {
          for (let i = 0; i < nx; i++) {
            const k = j * nx + i;
            tend[k] = cur[k] - tend[k];
            const o = ((ny - 1 - j) * nx + i) * 4; // south row first -> flip
            const c = Number.isNaN(tend[k]) ? ([0, 0, 0, 0] as const) : tendencyRgba(tend[k]);
            d[o] = c[0];
            d[o + 1] = c[1];
            d[o + 2] = c[2];
            d[o + 3] = c[3];
          }
        }
        sctx.putImageData(img, 0, 0);
        c2d.clearRect(0, 0, W, H);
        drawGridImage(c2d, small, g, data.base.extent, W, H);
        const cs = centresAt(tf);
        drawIsobars(cs.map(({ cx, cy }) => [cx, cy + 12]));
        drawCentres(cs);
        now = pts.map(([e, n]) => {
          const p = g.sample('p', tf, e, n);
          return { p, dp: p - g.sample('p', tf - 3, e, n) };
        });
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  });

  const tz = 'Europe/Helsinki';
</script>

<div class="mapslide">
  <MapView base={data.base} w={size.w} h={size.h} labels={data.labels}>
    <canvas bind:this={canvas}></canvas>
  </MapView>
  <div class="panel side">
    <div class="day">{capitalize(weekday(L, new Date(tLabel), tz, 'long'))}</div>
    <div class="clock">{time(L, new Date(tLabel), tz)}</div>
    <div class="bar"><span style:width={`${progress * 100}%`}></span></div>
    <ul class="places">
      {#each data.points as p, i (p.name)}
        {@const s = now[i]}
        {#if s && !Number.isNaN(s.p)}
          <li>
            <span class="pn">{p.name}</span>
            <span class="pv">{Math.round(s.p)} <small>hPa</small></span>
            <span class="tr" class:down={s.dp < -0.7} class:up={s.dp > 0.7}>{trendArrow(s.dp)} {num(L, Math.abs(s.dp), 1)}</span>
          </li>
        {/if}
      {/each}
    </ul>
    <div class="lh">{L === 'fi' ? 'Paineen muutos 3 tunnissa' : 'Pressure change in 3 hours'}</div>
    <ul class="legend">
      {#each LEGEND as e (e.dp)}
        {@const c = tendencyRgba(e.dp)}
        <li><span class="sw" style:background={`rgba(${c[0]},${c[1]},${c[2]},${Math.min(1, (c[3] / 255) * 1.6)})`}></span>{e[L]}</li>
      {/each}
    </ul>
    <p class="note">
      {L === 'fi'
        ? `Isobaarit 4 hPa:n välein · ${LETTER.H} = korkeapaine, ${LETTER.L} = matalapaine · malli HARMONIE · Ilmatieteen laitos`
        : `Isobars every 4 hPa · ${LETTER.H} = high, ${LETTER.L} = low · HARMONIE model · Finnish Meteorological Institute`}
    </p>
  </div>
</div>

<style>
  .mapslide {
    display: flex;
    gap: 22px;
    height: 100%;
  }
  .side {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
  }
  .day {
    font-size: 32px;
    color: var(--c-accent);
  }
  .clock {
    font-size: 64px;
    font-weight: 700;
    line-height: 1;
    font-variant-numeric: tabular-nums;
  }
  .bar {
    height: 10px;
    background: var(--progress-track);
    border-radius: 3px;
    overflow: hidden;
    margin-bottom: 8px;
  }
  .bar span {
    display: block;
    height: 100%;
    background: var(--c-accent);
  }
  .places,
  .legend {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .places {
    display: grid;
    grid-template-columns: auto auto 1fr;
    gap: 2px 16px;
    font-size: 23px;
    align-items: baseline;
  }
  .places li {
    display: contents;
  }
  .pn {
    color: var(--c-label);
    white-space: nowrap;
  }
  .pv {
    color: var(--c-value);
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .pv small {
    font-size: 17px;
    color: var(--c-label);
  }
  .tr {
    color: var(--c-label);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .tr.down {
    color: #ff7a66;
  }
  .tr.up {
    color: #7fc8ff;
  }
  .lh {
    margin-top: 10px;
    font-size: 20px;
    color: var(--c-accent);
  }
  .legend {
    font-size: 19px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 14px;
  }
  .legend li {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .sw {
    width: 36px;
    height: 18px;
    border: 2px solid rgba(0, 0, 0, 0.5);
    flex: none;
  }
  .note {
    margin: auto 0 0;
    font-size: 17px;
    color: var(--c-label);
  }
</style>

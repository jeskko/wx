<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { RadiationStation } from '../lib/types';
  export interface RadRow {
    id: string;
    name: string;
    station: RadiationStation;
  }
  export interface RadiationData {
    base: Basemap;
    stations: RadiationStation[];
    rows: RadRow[];
    /** network median per hour, last 24 h: [iso, µSv/h] */
    series: [string, number][];
    time: string;
  }
  /** Rise over the station's own 24 h median that we call elevated (STUK's old alarm rule: background + 0.1 µSv/h). */
  export const RAD_RISE = 0.1;
  export const isElevated = (s: RadiationStation) => s.med != null && s.dr > s.med + RAD_RISE;

  // Finland's normal background is 0.05–0.30 µSv/h (STUK): a sequential scale over that range, warm colours above it.
  const STOPS: [number, [number, number, number]][] = [
    [0.05, [43, 94, 180]],
    [0.1, [32, 150, 200]],
    [0.15, [40, 190, 170]],
    [0.2, [150, 220, 110]],
    [0.25, [240, 230, 90]],
    [0.3, [255, 190, 60]],
  ];
  export function radColor(v: number): string {
    if (v >= 0.4) return 'rgb(230,40,40)';
    if (v > 0.3) return 'rgb(250,130,40)';
    if (v <= STOPS[0][0]) return `rgb(${STOPS[0][1].join(',')})`;
    for (let i = 1; i < STOPS.length; i++) {
      const [v1, c1] = STOPS[i];
      if (v <= v1) {
        const [v0, c0] = STOPS[i - 1];
        const f = (v - v0) / (v1 - v0);
        return `rgb(${c0.map((c, j) => Math.round(c + f * (c1[j] - c))).join(',')})`;
      }
    }
    return `rgb(${STOPS[STOPS.length - 1][1].join(',')})`;
  }
  export const RAD_GRADIENT = `linear-gradient(to right, ${STOPS.map(([v], i) => `${radColor(v)} ${(i / (STOPS.length - 1)) * 100}%`).join(', ')})`;
</script>

<script lang="ts">
  // External radiation: STUK's dose rate network (~250 stations), latest 10-min values on a map.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import { num, time } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<RadiationData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));
  const f2 = (v: number | null | undefined) => num(L, v, 2);

  // highest on top
  const dots = $derived(
    [...data.stations].sort((a, b) => a.dr - b.dr).map((s) => ({ ...s, xy: px.fromLatLon(s.lat, s.lon), up: isElevated(s) })),
  );
  const sorted = $derived([...data.stations].sort((a, b) => a.dr - b.dr));
  const lo = $derived(sorted[0]);
  const hi = $derived(sorted[sorted.length - 1]);
  const median = $derived(sorted[Math.floor(sorted.length / 2)].dr);
  const elevated = $derived(data.stations.filter(isElevated).sort((a, b) => b.dr - b.med! - (a.dr - a.med!)));
  const where = (s: RadiationStation) => (s.mun ? `${s.name} (${s.mun})` : s.name);

  // 24 h network median sparkline
  const SW = 300,
    SH = 44;
  const spark = $derived.by(() => {
    const s = data.series;
    if (s.length < 2) return null;
    const vs = s.map((x) => x[1]);
    // at least 0.04 µSv/h tall, so the usual ±0.01 wobble stays flat
    const mid = (Math.min(...vs) + Math.max(...vs)) / 2,
      half = Math.max(0.02, (Math.max(...vs) - Math.min(...vs)) / 2 + 0.005);
    const y0 = mid - half,
      y1 = mid + half;
    const t0 = Date.parse(s[0][0]),
      t1 = Date.parse(s[s.length - 1][0]);
    const pts = s.map(([t, v]) => `${(((Date.parse(t) - t0) / (t1 - t0)) * SW).toFixed(1)},${(SH - ((v - y0) / (y1 - y0)) * SH).toFixed(1)}`);
    return { pts: pts.join(' '), min: Math.min(...vs), max: Math.max(...vs) };
  });
</script>

<div class="rad">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="dots" width={size.w} height={size.h}>
      {#each dots as d (d.lat + ',' + d.lon)}
        {#if d.up}<circle class="ring" cx={d.xy[0]} cy={d.xy[1]} r="12" />{/if}
        <circle cx={d.xy[0]} cy={d.xy[1]} r="6" style:fill={radColor(d.dr)} />
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    <p class="lead">
      <b>{data.stations.length}</b>
      {L === 'fi' ? 'mittausasemaa, mediaani' : 'stations, median'}
      <b>{f2(median)}</b> µSv/h
    </p>
    {#if elevated.length}
      <p class="alert">
        {L === 'fi' ? 'Tavallista korkeampi:' : 'Higher than usual:'}
        {elevated[0].name} {f2(elevated[0].dr)}{#if elevated.length > 1}{L === 'fi'
            ? ` ja ${elevated.length - 1} ${elevated.length === 2 ? 'muu asema' : 'muuta asemaa'}`
            : ` and ${elevated.length - 1} more`}{/if}
      </p>
    {/if}
    <table>
      <thead>
        <tr>
          <th></th>
          <th>{L === 'fi' ? 'nyt' : 'now'}</th>
          <th>{L === 'fi' ? 'vrk max' : '24 h max'}</th>
        </tr>
      </thead>
      <tbody>
        {#each data.rows.slice(0, elevated.length ? 6 : 7) as r (r.id)}
          <tr>
            <td class="name">{r.name}</td>
            <td class="n"><i style:background={radColor(r.station.dr)}></i>{f2(r.station.dr)}</td>
            <td class="n dim">{f2(r.station.max)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
    <div class="extremes">
      <span>{L === 'fi' ? 'Korkein' : 'Highest'}</span> {where(hi)} <b>{f2(hi.dr)}</b> ·
      <span>{L === 'fi' ? 'matalin' : 'lowest'}</span> {where(lo)} <b>{f2(lo.dr)}</b>
    </div>
    {#if spark}
      <div class="spark">
        <span class="lbl">{L === 'fi' ? 'Mediaani 24 h' : 'Median, 24 h'}</span>
        <svg width={SW} height={SH} viewBox={`0 0 ${SW} ${SH}`}><polyline points={spark.pts} /></svg>
        <span class="rng">{f2(spark.min)}–{f2(spark.max)}</span>
      </div>
    {/if}
    <div class="scale">
      <span>{f2(0.05)}</span><i style:background={RAD_GRADIENT}></i><span>{f2(0.3)} µSv/h</span>
    </div>
    <p class="note">
      {L === 'fi'
        ? 'Ulkoisen säteilyn annosnopeus, normaalisti 0,05–0,30 µSv/h. Rengas: yli 0,1 µSv/h aseman vuorokauden mediaania korkeampi (esim. sade nostaa hetkeksi)'
        : 'External dose rate, normally 0.05–0.30 µSv/h. Ring: over 0.1 µSv/h above the station’s 24 h median (rain, for example, raises it briefly)'}
      · {time(L, data.time, 'Europe/Helsinki')} · STUK
    </p>
  </div>
</div>

<style>
  .rad {
    display: flex;
    gap: 22px;
    height: 100%;
  }
  .dots {
    position: absolute;
    inset: 0;
  }
  circle {
    stroke: #000;
    stroke-width: 1.2;
  }
  circle.ring {
    fill: none;
    stroke: #ff3b30;
    stroke-width: 3;
  }
  .side {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
  }
  .lead {
    margin: 0;
    font-size: 26px;
    color: var(--c-label);
  }
  .lead b {
    color: var(--c-value);
    font-weight: 600;
  }
  .alert {
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    font-size: 22px;
    color: #ff7a5c;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 24px;
  }
  th {
    font-size: 18px;
    font-weight: 400;
    color: var(--c-label);
    text-align: right;
    padding: 0 6px 2px;
  }
  td {
    padding: 2px 6px;
    white-space: nowrap;
  }
  .name {
    color: var(--c-value);
  }
  .n {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .dim {
    color: var(--c-label);
  }
  .n i {
    display: inline-block;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    border: 1.5px solid #000;
    margin-right: 8px;
    vertical-align: -1px;
  }
  .extremes {
    font-size: 21px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .extremes span,
  .spark .lbl,
  .spark .rng {
    color: var(--c-label);
    font-size: 18px;
  }
  .extremes b {
    font-variant-numeric: tabular-nums;
  }
  .spark {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .spark svg {
    flex: 0 1 auto;
    min-width: 0;
  }
  .spark polyline {
    fill: none;
    stroke: var(--c-value);
    stroke-width: 2.5;
    stroke-linejoin: round;
  }
  .scale {
    margin-top: auto;
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 18px;
    color: var(--c-label);
  }
  .scale i {
    flex: 1;
    max-width: 260px;
    height: 14px;
    border-radius: 7px;
    border: 1px solid #000;
  }
  .note {
    margin: 0;
    font-size: 16px;
    line-height: 1.3;
    color: var(--c-label);
  }
</style>

<script lang="ts" module>
  import type { UvDay } from '../lib/uv';
  export interface UvRow {
    id: string;
    name: string;
    /** today, tomorrow, the day after (local) */
    days: (UvDay | null)[];
  }
  export interface UvStationRow {
    id: string;
    name: string;
    now: number | null;
    max: number;
    maxTime: string;
    /** measured today, 10-min slots from local midnight */
    values: (number | null)[];
    /** clear-sky forecast for today per local hour */
    clear: (number | null)[];
  }
  export interface UvData {
    rows: UvRow[];
    /** local dates of the three columns */
    dates: string[];
    stations: UvStationRow[];
    step: number;
  }
</script>

<script lang="ts">
  // UV index: MET Norway's clear-sky forecast per place for three days + FMI's measured UV today.
  import { UV_COLOR, UV_NAMES, UV_PROTECT, uvColor, uvRound } from '../lib/uv';
  import { time, weekday } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<UvData> = $props();
  const L = $derived(ctx.lang);
  const TZ = 'Europe/Helsinki';

  const dayLabel = (d: string, i: number) =>
    i === 0 ? (L === 'fi' ? 'Tänään' : 'Today') : i === 1 ? (L === 'fi' ? 'Huomenna' : 'Tomorrow') : weekday(L, `${d}T12:00:00Z`, 'UTC', 'long');
  const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
  const hh = (h: number) => String(h).padStart(2, '0');

  // curves: local hours H0..H1, shared y scale
  const H0 = 4,
    H1 = 22,
    CW = 210,
    CH = 46;
  const ymax = $derived(
    Math.max(
      UV_PROTECT + 1,
      ...data.stations.flatMap((s) => [s.max, ...s.clear.map((v) => v ?? 0)]),
    ),
  );
  const x = (h: number) => ((h - H0) / (H1 - H0)) * CW;
  const y = (v: number) => CH - (v / ymax) * CH;
  function measured(s: UvStationRow): string {
    const per = 60 / data.step;
    const pts: string[] = [];
    s.values.forEach((v, i) => {
      const h = i / per;
      if (v != null && h >= H0 && h <= H1) pts.push(`${x(h).toFixed(1)},${y(v).toFixed(1)}`);
    });
    return pts.length ? `M${x(H0)},${CH} L${pts.join(' L')} L${pts[pts.length - 1].split(',')[0]},${CH} Z` : '';
  }
  function clear(s: UvStationRow): string {
    const pts = s.clear.map((v, h) => (v != null && h >= H0 && h <= H1 ? `${x(h).toFixed(1)},${y(v).toFixed(1)}` : null)).filter((p) => p);
    return pts.length > 1 ? `M${pts.join(' L')}` : '';
  }
</script>

<div class="uv">
  <div class="panel fc">
    <table>
      <thead>
        <tr>
          <th></th>
          {#each data.dates as d, i (d)}<th>{cap(dayLabel(d, i))}</th>{/each}
          <th class="prot">{L === 'fi' ? 'Suojaudu tänään' : 'Protect today'}</th>
        </tr>
      </thead>
      <tbody>
        {#each data.rows as r (r.id)}
          <tr>
            <td class="name">{r.name}</td>
            {#each r.days as d, i (i)}
              <td class="v">
                {#if d}<span class="chip" style:background={uvColor(d.max)} class:dark={uvRound(d.max) >= 3 && uvRound(d.max) <= 5}>{uvRound(d.max)}</span>{:else}–{/if}
              </td>
            {/each}
            <td class="prot">
              {#if r.days[0]?.protect}{hh(r.days[0].protect[0])}–{hh(r.days[0].protect[1])}{:else}–{/if}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
    <ul class="legend">
      {#each UV_NAMES[L] as nm, i (nm)}
        <li><i style:background={UV_COLOR[i]}></i>{['0–2', '3–5', '6–7', '8–10', '11+'][i]} {nm}</li>
      {/each}
    </ul>
    <p class="note">
      {L === 'fi'
        ? 'Päivän suurin UV-indeksi pilvettömällä säällä. Suojaudu auringolta, kun UV-indeksi on 3 tai yli.'
        : 'Highest UV index of the day under a clear sky. Protect yourself from the sun when the index is 3 or more.'}
      · MET Norway
    </p>
  </div>
  {#if data.stations.length}
    <div class="panel obs">
      <p class="lead">{L === 'fi' ? 'Mitattu tänään' : 'Measured today'}</p>
      <div class="colhdr"><span></span><span class="axis">{hh(H0)}<em>12</em>{hh(H1)}</span><span>{L === 'fi' ? 'nyt' : 'now'}</span><span>max</span></div>
      {#each data.stations as s (s.id)}
        <div class="st">
          <span class="name">{s.name}</span>
          <svg width={CW} height={CH} viewBox={`0 0 ${CW} ${CH}`}>
            <line class="noon" x1={x(12)} x2={x(12)} y1="0" y2={CH} />
            <line class="three" x1="0" x2={CW} y1={y(UV_PROTECT)} y2={y(UV_PROTECT)} />
            <path class="meas" d={measured(s)} style:fill={uvColor(s.max)} />
            <path class="clear" d={clear(s)} />
          </svg>
          <span class="n">{s.now == null ? '–' : uvRound(s.now)}</span>
          <span class="n mx">{uvRound(s.max)}{#if s.max > 0}<small>{time(L, s.maxTime, TZ)}</small>{/if}</span>
        </div>
      {/each}
      <p class="note">
        {L === 'fi' ? 'Täyttö: mitattu · viiva: pilvetön taivas · katkoviiva: indeksi 3' : 'Fill: measured · line: clear sky · dashed: index 3'} · {L === 'fi' ? 'Ilmatieteen laitos' : 'FMI'}
      </p>
    </div>
  {/if}
</div>

<style>
  .uv {
    display: flex;
    gap: 22px;
    height: 100%;
  }
  .panel {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }
  .fc {
    flex: 1.15;
  }
  .obs {
    flex: 1;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 26px;
  }
  th {
    font-size: 18px;
    font-weight: 400;
    color: var(--c-label);
    text-align: center;
    padding: 0 6px 4px;
    white-space: nowrap;
  }
  td {
    padding: 3px 6px;
    white-space: nowrap;
  }
  .name {
    color: var(--c-value);
  }
  .v {
    text-align: center;
  }
  .chip {
    display: inline-block;
    min-width: 44px;
    padding: 0 6px;
    border-radius: 8px;
    border: 1.5px solid #000;
    color: #fff;
    font-weight: 600;
    text-align: center;
    font-variant-numeric: tabular-nums;
    text-shadow: 0 1px 2px #0008;
  }
  .chip.dark {
    color: #111;
    text-shadow: none;
  }
  .prot {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  th.prot {
    text-align: right;
  }
  .legend {
    list-style: none;
    margin: auto 0 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 16px;
    font-size: 18px;
    color: var(--c-label);
  }
  .legend i {
    display: inline-block;
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1.5px solid #000;
    margin-right: 6px;
    vertical-align: -2px;
  }
  .note {
    margin: 0;
    font-size: 16px;
    line-height: 1.3;
    color: var(--c-label);
  }
  .lead {
    margin: 0;
    font-size: 24px;
    color: var(--c-value);
  }
  .colhdr,
  .st {
    display: grid;
    grid-template-columns: 1fr auto 36px 70px;
    gap: 10px;
    align-items: center;
  }
  .colhdr {
    font-size: 16px;
    color: var(--c-label);
    text-align: right;
  }
  .colhdr .axis {
    width: 210px;
    display: flex;
    justify-content: space-between;
    text-align: left;
  }
  .colhdr em {
    font-style: normal;
  }
  .st .name {
    font-size: 22px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .st .n {
    font-size: 24px;
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .mx small {
    display: block;
    font-size: 14px;
    color: var(--c-label);
    margin-top: -4px;
  }
  svg {
    display: block;
    border-bottom: 1px solid var(--c-label);
  }
  .meas {
    stroke: none;
    opacity: 0.85;
  }
  .clear {
    fill: none;
    stroke: var(--c-value);
    stroke-width: 2;
  }
  .noon {
    stroke: var(--c-label);
    stroke-width: 1;
    opacity: 0.4;
  }
  .three {
    stroke: var(--c-label);
    stroke-width: 1;
    stroke-dasharray: 4 4;
    opacity: 0.6;
  }
</style>

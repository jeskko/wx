<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { DailyStation } from '../lib/types';
  export interface SnowRow {
    id: string;
    name: string;
    snow: number;
  }
  export interface SnowData {
    base: Basemap;
    stations: DailyStation[];
    rows: SnowRow[];
    date: string;
  }
  // depth classes (cm, lower bounds); FMI's 0 = patchy snow, −1 = bare ground
  export const SNOW_CLASSES: [number, string][] = [
    [0, '#f4f4f4'],
    [1, '#a6d2f2'],
    [10, '#6cb1ea'],
    [25, '#3f86db'],
    [50, '#2d59bf'],
    [75, '#5a3fae'],
    [100, '#8c2aa0'],
  ];
  export function snowColor(cm: number): string {
    let c = SNOW_CLASSES[0][1];
    for (const [lo, col] of SNOW_CLASSES) if (cm >= lo) c = col;
    return c;
  }
</script>

<script lang="ts">
  // Snow depth this morning at FMI's stations (daily observation), on a map + places + deepest.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import { dateLong } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<SnowData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));

  const measured = $derived(data.stations.filter((s) => s.snow != null));
  // deepest on top; bare ground as small hollow dots underneath
  const dots = $derived([...measured].sort((a, b) => a.snow! - b.snow!).map((s) => ({ ...s, xy: px.fromLatLon(s.lat, s.lon) })));
  const withSnow = $derived(measured.filter((s) => s.snow! >= 1));
  const deepest = $derived([...withSnow].sort((a, b) => b.snow! - a.snow!).slice(0, 3));
  const word = (cm: number) =>
    cm < 0 ? (L === 'fi' ? 'ei lunta' : 'no snow') : cm === 0 ? (L === 'fi' ? 'laikuittain' : 'patchy') : `${cm} cm`;
  const legend = $derived(
    SNOW_CLASSES.map(([lo, c], i) => {
      const hi = SNOW_CLASSES[i + 1]?.[0];
      const label = lo === 0 ? (L === 'fi' ? 'laikuittain' : 'patchy') : hi ? `${lo}–${hi - 1}` : `${lo}+`;
      return { c, label };
    }),
  );
</script>

<div class="snow">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="dots" width={size.w} height={size.h}>
      {#each dots as d (d.lat + ',' + d.lon)}
        {#if d.snow! < 0}
          <circle class="bare" cx={d.xy[0]} cy={d.xy[1]} r="3.5" />
        {:else}
          <circle cx={d.xy[0]} cy={d.xy[1]} r="7" style:fill={snowColor(d.snow!)} />
        {/if}
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    <p class="lead">
      {#if withSnow.length}
        {L === 'fi' ? 'Lunta' : 'Snow at'} <b>{withSnow.length}</b> / {measured.length} {L === 'fi' ? 'asemalla' : 'stations'}
      {:else}
        {L === 'fi' ? 'Lunta vain laikuittain' : 'Only patchy snow'}
      {/if}
    </p>
    <table>
      <tbody>
        {#each data.rows as r (r.id)}
          <tr>
            <td class="name">{r.name}</td>
            <td class="n">
              {#if r.snow >= 0}<i style:background={snowColor(r.snow)}></i>{/if}{word(r.snow)}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
    {#if deepest.length}
      <div class="deep">
        <span>{L === 'fi' ? 'Eniten lunta' : 'Deepest snow'}</span>
        {#each deepest as s (s.name)}
          <div>{s.name} <b>{s.snow} cm</b></div>
        {/each}
      </div>
    {/if}
    <ul class="legend">
      {#each legend as g (g.label)}
        <li><i style:background={g.c}></i>{g.label}</li>
      {/each}
      <li><i class="bare"></i>{L === 'fi' ? 'ei lunta' : 'none'}</li>
    </ul>
    <p class="note">
      {L === 'fi' ? 'Lumensyvyys aamulla, cm' : 'Snow depth in the morning, cm'} · {dateLong(L, new Date(`${data.date}T12:00:00Z`), 'UTC')} ·
      {L === 'fi' ? 'Ilmatieteen laitos' : 'FMI'}
    </p>
  </div>
</div>

<style>
  .snow {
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
    stroke-width: 1.3;
  }
  circle.bare {
    fill: none;
    stroke: rgba(0, 0, 0, 0.55);
    stroke-width: 1.5;
  }
  .side {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }
  .lead {
    margin: 0;
    font-size: 25px;
    color: var(--c-label);
  }
  .lead b {
    color: var(--c-value);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 26px;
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
  .n i,
  .legend i {
    display: inline-block;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    border: 1.5px solid #000;
    margin-right: 8px;
    vertical-align: -1px;
  }
  .legend i.bare {
    width: 9px;
    height: 9px;
    background: none;
    vertical-align: 1px;
  }
  .deep {
    font-size: 21px;
  }
  .deep span {
    font-size: 18px;
    color: var(--c-label);
  }
  .deep b {
    font-variant-numeric: tabular-nums;
  }
  .legend {
    list-style: none;
    margin: auto 0 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 14px;
    font-size: 18px;
    color: var(--c-label);
  }
  .note {
    margin: 0;
    font-size: 16px;
    color: var(--c-label);
  }
</style>

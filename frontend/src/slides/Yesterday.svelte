<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { DailyStation } from '../lib/types';
  export interface YesterdayRow {
    id: string;
    name: string;
    station: DailyStation;
  }
  export interface YesterdayData {
    base: Basemap;
    stations: DailyStation[];
    rows: YesterdayRow[];
    date: string;
  }
</script>

<script lang="ts">
  // Yesterday's weather from FMI's daily observations: mean temperature on a map, national
  // extremes and min / max / precipitation for the places.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import { tempRgb } from '../map/render';
  import { dateLong, num } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<YesterdayData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));
  const rgb = (t: number) => `rgb(${tempRgb(t).join(',')})`;
  // one decimal, as in FMI's and Yle's daily observations
  const t1 = (v: number | null) => (v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${num(L, Math.abs(v), 1)}°`);

  const dots = $derived(data.stations.filter((s) => s.tday != null).map((s) => ({ ...s, xy: px.fromLatLon(s.lat, s.lon) })));
  const pick = <K extends 'tmax' | 'tmin' | 'rr'>(k: K, hi: boolean) => {
    const xs = data.stations.filter((s) => s[k] != null);
    return xs.length ? xs.reduce((a, b) => ((hi ? b[k]! > a[k]! : b[k]! < a[k]!) ? b : a)) : null;
  };
  const warmest = $derived(pick('tmax', true));
  const coldest = $derived(pick('tmin', false));
  const wettest = $derived(pick('rr', true));
  // FMI: −1 = no precipitation, 0 = a trace
  const rr = (v: number | null) => (v == null ? '–' : v < 0 ? '–' : v === 0 ? (L === 'fi' ? 'hiven' : 'trace') : `${num(L, v, 1)}`);
  const legendT = [-25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25];
</script>

<div class="yd">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="dots" width={size.w} height={size.h}>
      {#each dots as d (d.lat + ',' + d.lon)}
        <circle cx={d.xy[0]} cy={d.xy[1]} r="6.5" style:fill={rgb(d.tday!)} />
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    <p class="day">{dateLong(L, new Date(`${data.date}T12:00:00Z`), 'UTC')}</p>
    <div class="ext">
      {#if warmest}<div><span>{L === 'fi' ? 'Lämpimin' : 'Warmest'}</span> <b><i style:background={rgb(warmest.tmax!)}></i>{t1(warmest.tmax)}</b> {warmest.name}</div>{/if}
      {#if coldest}<div><span>{L === 'fi' ? 'Kylmin' : 'Coldest'}</span> <b><i style:background={rgb(coldest.tmin!)}></i>{t1(coldest.tmin)}</b> {coldest.name}</div>{/if}
      {#if wettest && wettest.rr! > 0}<div><span>{L === 'fi' ? 'Sateisin' : 'Wettest'}</span> <b><i style:background="#3d86d8"></i>{num(L, wettest.rr, 1)} mm</b> {wettest.name}</div>{/if}
    </div>
    <table>
      <thead>
        <tr><th></th><th>min</th><th>max</th><th>{L === 'fi' ? 'sade mm' : 'precip. mm'}</th></tr>
      </thead>
      <tbody>
        {#each data.rows as r (r.id)}
          <tr>
            <td class="name">{r.name}</td>
            <td class="n">{t1(r.station.tmin)}</td>
            <td class="n">{t1(r.station.tmax)}</td>
            <td class="n">{rr(r.station.rr)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
    <div class="scale">
      {#each legendT as t (t)}<i style:background={rgb(t)}>{t > 0 ? `+${t}` : t < 0 ? `−${-t}` : '0'}</i>{/each}
    </div>
    <p class="note">
      {L === 'fi' ? 'Kartalla vuorokauden keskilämpötila, °C' : 'Map: daily mean temperature, °C'} · {L === 'fi' ? 'Ilmatieteen laitos' : 'FMI'}
    </p>
  </div>
</div>

<style>
  .yd {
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
  .side {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
  }
  .day {
    margin: 0;
    font-size: 24px;
    color: var(--c-label);
  }
  .ext {
    font-size: 22px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .ext div {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .ext span {
    display: inline-block;
    min-width: 100px;
    font-size: 18px;
    color: var(--c-label);
  }
  .ext b {
    font-variant-numeric: tabular-nums;
    display: inline-block;
    min-width: 110px;
  }
  .ext b i {
    display: inline-block;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 1.5px solid #000;
    margin-right: 6px;
    vertical-align: 0;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 25px;
  }
  th {
    font-size: 17px;
    font-weight: 400;
    color: var(--c-label);
    text-align: right;
    padding: 0 6px 2px;
  }
  td {
    padding: 1px 6px;
    white-space: nowrap;
  }
  .name {
    color: var(--c-value);
  }
  .n {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .scale {
    margin-top: auto;
    display: flex;
  }
  .scale i {
    flex: 1;
    font-style: normal;
    font-size: 13px;
    text-align: center;
    color: #000;
    text-shadow: none;
    padding: 1px 0;
  }
  .note {
    margin: 0;
    font-size: 16px;
    color: var(--c-label);
  }
</style>

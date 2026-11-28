<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { LakesFile } from '../lib/types';
  export interface LakesData {
    base: Basemap;
    lakes: LakesFile;
  }
</script>

<script lang="ts">
  // Lakes and rivers (SYKE): surface water temperature and ice thickness at the observation sites.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import { tempRgb } from '../map/render';
  import { num } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<LakesData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));
  const rgb = (t: number) => `rgb(${tempRgb(t).join(',')})`;
  const day = (d: string) => {
    const [, m, dd] = d.split('-').map(Number);
    return L === 'fi' ? `${dd}.${m}.` : new Date(`${d}T12:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  };

  const temps = $derived(data.lakes.temps.map((s) => ({ ...s, xy: px.fromLatLon(s.lat, s.lon) })));
  const ice = $derived(data.lakes.ice.map((s) => ({ ...s, xy: px.fromLatLon(s.lat, s.lon) })));
  // room for 13 rows in all; one list may take it all
  const nT = $derived(ice.length ? Math.min(temps.length, Math.max(6, 13 - Math.min(ice.length, 7))) : 13);
  const nI = $derived(13 - Math.min(temps.length, nT));
  const iceText = (s: { weak: boolean; ice: number | null }) => (s.weak ? (L === 'fi' ? 'heikko' : 'weak') : `${s.ice} cm`);
  const short = (n: string) => n.replace(/\s+/g, ' ').trim();
</script>

<div class="lakes">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="marks" width={size.w} height={size.h}>
      {#each temps as s (s.id)}
        <circle cx={s.xy[0]} cy={s.xy[1]} r="7" style:fill={rgb(s.t)} />
      {/each}
      {#each ice as s (s.id)}
        <g transform={`translate(${s.xy[0]} ${s.xy[1]})`}>
          <rect class="ice" x="-22" y="-11" width="44" height="22" rx="4" class:weak={s.weak} />
          <text class="ice-t" y="6" text-anchor="middle">{s.weak ? '~' : s.ice}</text>
        </g>
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    {#if temps.length}
      <h3>{L === 'fi' ? 'Veden lämpötila' : 'Water temperature'}</h3>
      <table>
        <tbody>
          {#each data.lakes.temps.slice(0, nT) as s (s.id)}
            <tr>
              <td class="name">{short(s.name)}</td>
              <td class="n"><i style:background={rgb(s.t)}></i>{s.t > 0 ? '+' : ''}{num(L, s.t, 1)}°</td>
              <td class="d">{day(s.date)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}
    {#if ice.length}
      <h3>{L === 'fi' ? 'Jäänpaksuus' : 'Ice thickness'}</h3>
      <table>
        <tbody>
          {#each data.lakes.ice.slice(0, nI) as s (s.id)}
            <tr>
              <td class="name">{short(s.name)}</td>
              <td class="n">{iceText(s)}{#if s.snow}<small>&nbsp;+{s.snow} {L === 'fi' ? 'lunta' : 'snow'}</small>{/if}</td>
              <td class="d">{day(s.date)}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}
    <p class="note">
      {L === 'fi'
        ? 'Pintaveden lämpötila ja jäänpaksuus havaintopaikoilla · ~ heikko jää · Suomen ympäristökeskus (Syke)'
        : 'Surface water temperature and ice thickness at observation sites · ~ weak ice · Finnish Environment Institute (Syke)'}
    </p>
  </div>
</div>

<style>
  .lakes {
    display: flex;
    gap: 22px;
    height: 100%;
  }
  .marks {
    position: absolute;
    inset: 0;
  }
  circle {
    stroke: #000;
    stroke-width: 1.3;
  }
  .ice {
    fill: #f2f7fb;
    stroke: #1b3b5a;
    stroke-width: 1.5;
  }
  .ice.weak {
    fill: #c7d6e2;
  }
  .ice-t {
    font-size: 15px;
    font-weight: 700;
    fill: #10263b;
  }
  .side {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
  }
  h3 {
    margin: 0;
    font-size: 21px;
    font-weight: 600;
    color: var(--c-accent);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 22px;
  }
  td {
    padding: 1px 6px;
    white-space: nowrap;
  }
  .name {
    color: var(--c-value);
    max-width: 330px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .n {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .n small {
    font-size: 15px;
    color: var(--c-label);
  }
  .n i {
    display: inline-block;
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 1.5px solid #000;
    margin-right: 6px;
  }
  .d {
    text-align: right;
    font-size: 16px;
    color: var(--c-label);
  }
  .note {
    margin: auto 0 0;
    font-size: 16px;
    color: var(--c-label);
  }
</style>

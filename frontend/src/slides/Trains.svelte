<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { TrainsFile } from '../lib/types';
  export interface TrainsData {
    base: Basemap;
    file: TrainsFile;
  }
  export const delayColor = (d: number | null) => (d == null || d <= 3 ? '#3fbf5a' : d <= 10 ? '#ffd23a' : d <= 30 ? '#ff8a2a' : '#e8302a');
</script>

<script lang="ts">
  // Passenger trains running now (Fintraffic): positions coloured by delay, the most delayed
  // long-distance trains.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<TrainsData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));

  const trains = $derived(data.file.trains);
  // most delayed on top
  const dots = $derived(
    trains
      .filter((t) => t.lat != null)
      .map((t) => ({ ...t, xy: px.fromLatLon(t.lat!, t.lon!) }))
      .sort((a, b) => (a.delay ?? 0) - (b.delay ?? 0)),
  );
  const late = $derived(trains.filter((t) => (t.delay ?? 0) > 5));
  const longLate = $derived(trains.filter((t) => !t.commuter && (t.delay ?? 0) > 3).slice(0, 7));
  const commLate = $derived(trains.filter((t) => t.commuter && (t.delay ?? 0) > 5).slice(0, 5));
  const onTime = $derived(trains.length ? Math.round((100 * trains.filter((t) => (t.delay ?? 0) <= 5).length) / trains.length) : 0);
  const route = (t: (typeof trains)[number]) => (t.from && t.from === t.to ? (L === 'fi' ? 'Kehärata' : 'Ring Rail Line') : `${t.from} – ${t.to}`);
  const name = (t: (typeof trains)[number]) => (t.commuter && t.line ? `${t.line}` : `${t.type} ${t.num}`);
</script>

<div class="tr">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="marks" width={size.w} height={size.h}>
      {#each dots as t (t.num)}
        <circle cx={t.xy[0]} cy={t.xy[1]} r={t.commuter ? 4.5 : 6.5} style:fill={delayColor(t.delay)} />
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    <p class="lead">
      <b>{trains.length}</b> {L === 'fi' ? 'matkustajajunaa liikenteessä' : 'passenger trains running'} ·
      <b>{onTime} %</b> {L === 'fi' ? 'ajallaan' : 'on time'}
    </p>
    <p class="sub">
      {L === 'fi' ? `Yli 5 min myöhässä: ${late.length}` : `More than 5 min late: ${late.length}`}
    </p>
    {#if longLate.length}
      <h3>{L === 'fi' ? 'Myöhässä olevat kaukojunat' : 'Late long-distance trains'}</h3>
      <table>
        <tbody>
          {#each longLate as t (t.num)}
            <tr>
              <td class="id">{name(t)}</td>
              <td class="route">{route(t)}</td>
              <td class="n" style:color={delayColor(t.delay)}>+{t.delay}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {:else}
      <p class="ok">{L === 'fi' ? 'Kaukojunat kulkevat aikataulussa.' : 'Long-distance trains are running on time.'}</p>
    {/if}
    {#if commLate.length}
      <h3>{L === 'fi' ? 'Myöhässä olevat lähijunat' : 'Late commuter trains'}</h3>
      <table>
        <tbody>
          {#each commLate as t (t.num)}
            <tr>
              <td class="id">{name(t)}</td>
              <td class="route">{route(t)}</td>
              <td class="n" style:color={delayColor(t.delay)}>+{t.delay}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    {/if}
    <ul class="legend">
      <li><i style:background={delayColor(0)}></i>{L === 'fi' ? 'ajallaan' : 'on time'}</li>
      <li><i style:background={delayColor(5)}></i>4–10 min</li>
      <li><i style:background={delayColor(20)}></i>11–30 min</li>
      <li><i style:background={delayColor(31)}></i>&gt;30 min</li>
    </ul>
    <p class="note">
      {L === 'fi' ? 'Myöhästyminen viimeisellä ohitetulla liikennepaikalla, min · pienet pisteet: lähijunat · Fintraffic' : 'Delay at the last station passed, min · small dots: commuter trains · Fintraffic'}
    </p>
  </div>
</div>

<style>
  .tr {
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
    stroke-width: 1.2;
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
    font-size: 24px;
    color: var(--c-label);
  }
  .lead b {
    color: var(--c-value);
  }
  .sub {
    margin: 0;
    font-size: 19px;
    color: var(--c-label);
  }
  h3 {
    margin: 6px 0 0;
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
    padding: 2px 6px;
    white-space: nowrap;
  }
  .id {
    color: var(--c-value);
    font-weight: 600;
  }
  .route {
    color: var(--c-value);
    max-width: 330px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .n {
    text-align: right;
    font-variant-numeric: tabular-nums;
    font-weight: 700;
  }
  .ok {
    margin: 4px 0 0;
    font-size: 21px;
    color: var(--c-value);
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
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 1.5px solid #000;
    margin-right: 6px;
  }
  .note {
    margin: 0;
    font-size: 15px;
    color: var(--c-label);
  }
</style>

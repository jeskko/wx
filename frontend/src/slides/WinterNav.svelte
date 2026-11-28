<script lang="ts" module>
  import type { Basemap } from '../map/basemap';
  import type { WinterNavFile } from '../lib/types';
  export interface WinterNavData {
    base: Basemap;
    file: WinterNavFile;
  }
  /** Ice class of the restriction's first alternative, e.g. "IAS 2000 / IA 4000" -> "IAS". */
  export function iceClass(r: string | null): string {
    return (r ?? '').trim().split(/\s+/)[0] ?? '';
  }
  export const CLASS_COLOR: Record<string, string> = {
    I: '#a9d6ff',
    II: '#62b2ff',
    IC: '#ffe14a',
    IB: '#ffa53a',
    IA: '#ff5a3a',
    IAS: '#c8187e',
  };
</script>

<script lang="ts">
  // Winter navigation (Fintraffic): ports where icebreaker assistance is restricted to ships of a
  // given ice class and size, port closures, the state icebreakers and what they're doing.
  import MapView from '../map/MapView.svelte';
  import { mapSize } from '../map/basemap';
  import { pixel } from '../map/proj';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<WinterNavData> = $props();
  const L = $derived(ctx.lang);
  const size = $derived(mapSize(data.base));
  const px = $derived(pixel(data.base.extent, size.w, size.h));

  const ports = $derived(data.file.ports.map((p) => ({ ...p, xy: px.fromLatLon(p.lat, p.lon), cls: iceClass(p.restriction) })));
  // label a ship only if its name doesn't run into one already drawn (moored ones sit together)
  const ships = $derived.by(() => {
    const boxes: [number, number, number, number][] = [];
    return data.file.icebreakers.map((s) => {
      const xy = px.fromLatLon(s.lat, s.lon);
      const box: [number, number, number, number] = [xy[0] + 8, xy[1] - 10, xy[0] + 12 + s.name.length * 8, xy[1] + 8];
      const free = !boxes.some((b) => box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1]);
      if (free) boxes.push(box);
      return { ...s, xy, label: free };
    });
  });
  const lines = $derived(
    data.file.dirways.map((d) => d.line.map(([lo, la], i) => `${i ? 'L' : 'M'}${px.fromLatLon(la, lo).join(',')}`).join('')),
  );
  // Finnish ports grouped by restriction text, strictest first
  const ORDER = ['IAS', 'IA', 'IB', 'IC', 'II', 'I'];
  const groups = $derived.by(() => {
    const m = new Map<string, string[]>();
    for (const p of data.file.ports) if (p.nat === 'FI' && p.restriction) m.set(p.restriction, [...(m.get(p.restriction) ?? []), p.name]);
    return [...m.entries()].sort((a, b) => ORDER.indexOf(iceClass(a[0])) - ORDER.indexOf(iceClass(b[0])));
  });
  const otherCount = $derived(data.file.ports.filter((p) => p.nat !== 'FI' && p.restriction).length);
  const closed = $derived(data.file.ports.filter((p) => p.closed || p.suspension));
  const ACT: Record<string, { fi: string; en: string }> = {
    LED: { fi: 'avustaa', en: 'escorting' },
    TOW: { fi: 'hinaa', en: 'towing' },
    LOC: { fi: 'paikallinen jäänmurto', en: 'local icebreaking' },
    MOVE: { fi: 'siirtymässä', en: 'moving' },
    TRANS: { fi: 'siirtymässä', en: 'transferring' },
    STOP: { fi: 'odottaa', en: 'waiting' },
    WAIT: { fi: 'odottaa', en: 'waiting' },
    OUT: { fi: 'ei toiminnassa', en: 'out of operation' },
    CREWA: { fi: 'miehistönvaihto', en: 'crew change' },
    CREWP: { fi: 'miehistönvaihto', en: 'crew change' },
  };
  const activity = (s: (typeof data.file.icebreakers)[number]) => {
    const a = s.activity;
    if (!a?.type) return s.sog != null && s.sog >= 1 ? (L === 'fi' ? 'liikkeellä' : 'under way') : L === 'fi' ? 'paikallaan' : 'stationary';
    const w = ACT[a.type]?.[L] ?? a.type;
    return a.assisted ? `${w}: ${a.assisted}` : w;
  };
  const why = (s: string | null) =>
    s === 'CLOSED_DUE_BAD_WEATHER' ? (L === 'fi' ? 'sää' : 'weather') : s === 'CLOSED_DUE_CREW_CHANGE' ? (L === 'fi' ? 'miehistönvaihto' : 'crew change') : '';
</script>

<div class="wn">
  <MapView base={data.base} w={size.w} h={size.h}>
    <svg class="marks" width={size.w} height={size.h}>
      {#each lines as d, i (i)}<path {d} class="dirway" />{/each}
      {#each ports as p (p.name + p.lat)}
        {#if p.cls}<circle cx={p.xy[0]} cy={p.xy[1]} r="6" style:fill={CLASS_COLOR[p.cls] ?? '#ccc'} />{/if}
        {#if p.closed}<path class="x" d={`M${p.xy[0] - 6},${p.xy[1] - 6} l12,12 m0,-12 l-12,12`} />{/if}
      {/each}
      {#each ships as s (s.mmsi)}
        <g transform={`translate(${s.xy[0]} ${s.xy[1]})`}>
          <path class="ship" d="M0,-9 L7,7 L0,3 L-7,7 Z" />
          {#if s.label}<text class="ship-t" x="10" y="5">{s.name}</text>{/if}
        </g>
      {/each}
    </svg>
  </MapView>
  <div class="panel side">
    <h3>
      {L === 'fi' ? 'Avustusrajoitukset' : 'Assistance restrictions'}
      {#if otherCount}<small>{L === 'fi' ? `+ ${otherCount} satamaa Ruotsissa` : `+ ${otherCount} ports in Sweden`}</small>{/if}
    </h3>
    <div class="groups">
      {#each groups as [r, names] (r)}
        <div class="g">
          <b style:color={CLASS_COLOR[iceClass(r)]}>{r}</b>
          <span>{names.slice(0, 6).join(', ')}{names.length > 6 ? ` +${names.length - 6}` : ''}</span>
        </div>
      {/each}
    </div>
    {#if closed.length}
      <div class="closed">
        {L === 'fi' ? 'Suljettu' : 'Closed'}: {closed
          .slice(0, 4)
          .map((p) => `${p.name}${why(p.suspension) ? ` (${why(p.suspension)})` : ''}`)
          .join(', ')}
      </div>
    {/if}
    {#if ships.length}
      <h3>{L === 'fi' ? 'Jäänmurtajat' : 'Icebreakers'}</h3>
      <ul class="ships">
        {#each ships.filter((s) => s.nat === 'FI') as s (s.mmsi)}
          <li><b>{s.name}</b> <span>{activity(s)}</span></li>
        {/each}
      </ul>
    {/if}
    <p class="note">
      {L === 'fi'
        ? 'Jäänmurtaja-avustus vain aluksille, joilla on vähintään mainittu jääluokka ja kantavuus (t) · Fintraffic'
        : 'Icebreaker assistance only for ships of at least the given ice class and deadweight (t) · Fintraffic'}
    </p>
  </div>
</div>

<style>
  .wn {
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
  .x {
    stroke: #fff;
    stroke-width: 2.5;
  }
  .dirway {
    fill: none;
    stroke: #fff;
    stroke-width: 2;
    stroke-dasharray: 5 4;
  }
  .ship {
    fill: #ffd400;
    stroke: #000;
    stroke-width: 1.3;
  }
  .ship-t {
    font-size: 15px;
    font-weight: 700;
    fill: #fff;
    paint-order: stroke;
    stroke: #000;
    stroke-width: 3px;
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
  .groups {
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 19px;
    flex: 0 1 auto;
    min-height: 0;
    overflow: hidden;
  }
  .g b {
    display: block;
    font-size: 19px;
  }
  .g span {
    color: var(--c-value);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  h3 small {
    font-size: 16px;
    font-weight: 400;
    color: var(--c-label);
    margin-left: 8px;
  }
  .closed {
    font-size: 17px;
    color: var(--c-label);
  }
  .ships {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1px 12px;
    font-size: 17px;
  }
  .ships span {
    color: var(--c-label);
  }
  .note {
    margin: auto 0 0;
    font-size: 15px;
    color: var(--c-label);
  }
</style>

<script lang="ts" module>
  import type { Sounding } from '../lib/types';
  export interface SoundingData {
    soundings: Sounding[];
  }
</script>

<script lang="ts">
  // Radiosonde soundings (FMI, Jokioinen and Sodankylä) as skew-T diagrams from the surface to 300 hPa:
  // temperature and dew point, the 0 °C isotherm, moist (cloudy) layers and inversions.
  import { num, time } from '../lib/format';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<SoundingData> = $props();
  const L = $derived(ctx.lang);
  const TZ = 'Europe/Helsinki';

  const W = 520,
    H = 360,
    PTOP = 300,
    PBOT = 1050,
    SKEW = 0.9; // °C per pixel of height, gives isotherms at ~45°
  // log-pressure axis: 1050 hPa at the bottom, 300 hPa at the top
  const yOf = (p: number) => H - ((Math.log(PBOT) - Math.log(p)) / (Math.log(PBOT) - Math.log(PTOP))) * H;
  const SHORT: Record<string, string> = { 'Jokioinen Ilmala': 'Jokioinen', 'Sodankylä Tähtelä': 'Sodankylä' };

  function diagram(s: Sounding, idx: number) {
    const lv = s.levels.filter((r) => r[0] >= PTOP - 1);
    const ts = lv[0][2];
    // a 60 °C wide window at the surface, centred a little warm of the surface temperature
    const t0 = Math.floor((ts - 38) / 10) * 10;
    const span = 60;
    const xOf = (t: number, p: number) => ((t - t0 + (H - yOf(p)) * (SKEW * (span / W))) / span) * W;
    const line = (k: 2 | 3) =>
      lv
        .filter((r) => r[k] != null)
        .map((r, i) => `${i ? 'L' : 'M'}${xOf(r[k]!, r[0]).toFixed(1)},${yOf(r[0]).toFixed(1)}`)
        .join('');
    const pAt = (z: number) => {
      for (let i = 1; i < lv.length; i++) if (lv[i][1] >= z) return lv[i - 1][0] + ((lv[i][0] - lv[i - 1][0]) * (z - lv[i - 1][1])) / (lv[i][1] - lv[i - 1][1]);
      return null;
    };
    const isotherms = [];
    for (let t = t0 - 60; t <= t0 + span + 10; t += 10) {
      const x1 = xOf(t, PBOT),
        x2 = xOf(t, PTOP);
      isotherms.push({ t, x: x1, d: `M${x1.toFixed(1)},${H} L${x2.toFixed(1)},0` });
    }
    const band = (b: { base: number; top: number }) => {
      const pb = pAt(b.base),
        pt = pAt(b.top);
      return pb && pt ? { y1: yOf(pt), y2: yOf(pb) } : null;
    };
    const kms = [1, 2, 3, 5, 7, 9].map((km) => ({ km, p: pAt(km * 1000) })).filter((k) => k.p && k.p >= PTOP) as { km: number; p: number }[];
    return {
      T: line(2),
      Td: line(3),
      isotherms,
      clip: `snd-clip-${idx}`,
      moist: s.moist.map(band).filter(Boolean) as { y1: number; y2: number }[],
      inv: s.inversions.map(band).filter(Boolean) as { y1: number; y2: number }[],
      kms,
    };
  }
  const km = (m: number) => `${num(L, m / 1000, 1)} km`;
  const sgn = (v: number | null) => (v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${num(L, Math.abs(v), 1)}°`);
  function freezing(s: Sounding): string {
    if (s.zero.length) return km(s.zero[0]) + (s.zero.length > 1 ? (L === 'fi' ? ' (lämmin kerros yllä)' : ' (warm layer above)') : '');
    return s.levels[0][2] < 0 ? (L === 'fi' ? 'pakkasta maasta asti' : 'below 0 °C from the ground up') : '–';
  }
</script>

<div class="snd">
  {#each data.soundings as s, idx (s.name)}
    {@const d = diagram(s, idx)}
    <div class="panel one">
      <div class="title">
        <b>{SHORT[s.name] ?? s.name}</b>
        <span>{L === 'fi' ? 'luotaus' : 'sounding'} {time(L, s.time, TZ)}</span>
      </div>
      <svg viewBox={`-6 -4 ${W + 70} ${H + 26}`}>
        <defs><clipPath id={d.clip}><rect x="0" y="0" width={W} height={H} /></clipPath></defs>
        <g clip-path={`url(#${d.clip})`}>
          {#each d.moist as b, i (i)}<rect class="moist" x="0" y={b.y1} width={W} height={b.y2 - b.y1} />{/each}
          {#each d.inv as b, i (i)}<rect class="inv" x="0" y={b.y1} width={W} height={Math.max(2, b.y2 - b.y1)} />{/each}
          {#each d.isotherms as it (it.t)}<path d={it.d} class="iso" class:zero={it.t === 0} />{/each}
          {#each [1000, 850, 700, 500, 400, 300] as p (p)}<line x1="0" x2={W} y1={yOf(p)} y2={yOf(p)} class="bar" />{/each}
          <path d={d.Td} class="td" />
          <path d={d.T} class="t" />
        </g>
        <rect x="0" y="0" width={W} height={H} class="frame" />
        {#each [1000, 850, 700, 500, 300] as p (p)}<text x={W + 6} y={yOf(p) + 5} class="lbl">{p}</text>{/each}
        {#each d.kms as k (k.km)}<text x={W + 44} y={yOf(k.p) + 5} class="lbl km">{k.km}</text>{/each}
        {#each d.isotherms.filter((it) => it.x > 8 && it.x < W - 8) as it (it.t)}
          <text x={it.x} y={H + 18} class="lbl" text-anchor="middle">{it.t > 0 ? `+${it.t}` : it.t < 0 ? `−${-it.t}` : '0'}</text>
        {/each}
        <text x={W + 6} y={H + 20} class="lbl">hPa</text>
        <text x={W + 44} y={H + 20} class="lbl km">km</text>
      </svg>
      <div class="facts">
        <div><span>T850</span> {sgn(s.t850)} <span class="g">T500</span> {sgn(s.t500)}</div>
        <div><span>{L === 'fi' ? 'Nollaraja' : 'Freezing level'}</span> {freezing(s)}</div>
        {#if s.inversions.length}
          <div><span>{L === 'fi' ? 'Inversio' : 'Inversion'}</span> {num(L, s.inversions[0].base / 1000, 1)}–{km(s.inversions[0].top)}, +{num(L, s.inversions[0].dt, 1)}°</div>
        {/if}
        {#if s.moist.length}
          <div><span>{L === 'fi' ? 'Kostea kerros' : 'Moist layer'}</span> {s.moist.slice(0, 2).map((m) => `${num(L, m.base / 1000, 1)}–${km(m.top)}`).join(', ')}</div>
        {/if}
      </div>
    </div>
  {/each}
</div>
<p class="note">
  {L === 'fi'
    ? 'Punainen: lämpötila, vihreä: kastepiste, sininen: 0 °C · harmaa: kostea kerros (todennäköisesti pilveä) · oranssi: inversio · Ilmatieteen laitos'
    : 'Red: temperature, green: dew point, blue: 0 °C · grey: moist layer (likely cloud) · orange: inversion · FMI'}
</p>

<style>
  .snd {
    display: flex;
    gap: 20px;
    height: calc(100% - 26px);
  }
  .one {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
    padding: 10px 16px;
  }
  .title {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    font-size: 24px;
  }
  .title b {
    color: var(--c-accent);
    font-weight: 600;
  }
  .title span {
    font-size: 18px;
    color: var(--c-label);
  }
  svg {
    flex: 1;
    min-height: 0;
    width: 100%;
  }
  .frame {
    fill: none;
    stroke: rgba(255, 255, 255, 0.35);
  }
  .iso {
    fill: none;
    stroke: rgba(255, 255, 255, 0.14);
  }
  .iso.zero {
    stroke: #6fb6ff;
    stroke-width: 2;
  }
  .bar {
    stroke: rgba(255, 255, 255, 0.2);
  }
  .moist {
    fill: rgba(200, 210, 220, 0.22);
  }
  .inv {
    fill: rgba(255, 150, 40, 0.35);
  }
  .t,
  .td {
    fill: none;
    stroke-width: 3;
    stroke-linejoin: round;
  }
  .t {
    stroke: #ff4f4f;
  }
  .td {
    stroke: #3fd17a;
  }
  .lbl {
    font-size: 15px;
    fill: var(--c-label);
  }
  .lbl.km {
    fill: var(--c-value);
    opacity: 0.7;
  }
  .facts {
    font-size: 19px;
    color: var(--c-value);
    display: flex;
    flex-direction: column;
    gap: 1px;
  }
  .facts span {
    color: var(--c-label);
    font-size: 16px;
    margin-right: 6px;
  }
  .facts .g {
    margin-left: 18px;
  }
  .note {
    margin: 6px 0 0;
    font-size: 15px;
    color: var(--c-label);
  }
</style>

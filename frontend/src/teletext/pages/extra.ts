// Pages for the newer data: sea (403), yesterday (406), snow (407), lakes and rivers (408),
// soundings (410, numbers only: a skew-T doesn't fit Level 1.5 mosaics honestly), winter
// navigation (411), air pressure (412, a mosaic isobar map) and trains (426). Text tables in
// Yle's style.

import type { SeaData } from '../../slides/Sea.svelte';
import type { YesterdayData } from '../../slides/Yesterday.svelte';
import type { SnowData } from '../../slides/Snow.svelte';
import type { LakesData } from '../../slides/Lakes.svelte';
import type { SoundingData } from '../../slides/Sounding.svelte';
import { iceClass, type WinterNavData } from '../../slides/WinterNav.svelte';
import type { TrainsData } from '../../slides/Trains.svelte';
import { ISOBAR_STEP, type PressureData } from '../../slides/PressureMap.svelte';
import { loadBasemap } from '../../map/basemap';
import { forward } from '../../map/proj';
import { C } from '../codes';
import { dec, dir, dm, hm, pad, rpad, tt, wd, wrap } from '../fmt';
import { rasterize, toBitmap } from '../maps';
import type { Layout } from '../page';
import { footer, frame, type Env, type PageDef } from '../service';

const fi = (e: Env) => e.lang === 'fi';
const TZ = 'Europe/Helsinki';
const WEATHER: (e: Env) => [string, number] = (e) => [fi(e) ? 'Sää' : 'Weather', 400];
/** "+5,3" / "-21,9": one decimal with a sign, for observed extremes */
const t1 = (e: Env, v: number | null) => (v == null ? '-' : `${v > 0 ? '+' : v < 0 ? '-' : ''}${dec(e.lang, Math.abs(v), 1)}`);
/** cm with a sign, for sea levels */
const cm = (v: number | null | undefined) => (v == null ? '-' : v > 0 ? `+${v}` : String(v));
const day = (e: Env, iso: string) => `${wd(e.lang, `${iso}T12:00:00Z`, 'UTC')} ${dm(e.lang, `${iso}T12:00:00Z`, 'UTC')}`;

const sea: PageDef = {
  num: 403,
  slide: 'sea',
  section: 400,
  title: { fi: 'Merisää', en: 'Sea' },
  async build(e) {
    const d = await e.prep<SeaData>('sea');
    if (!d) return null;
    const pages: Layout[] = [];
    const n = (d.sea.waves.length ? 1 : 0) + (d.sea.levels.length ? 1 : 0);
    if (d.sea.waves.length) {
      const L = frame({ title: fi(e) ? 'Merisää' : 'Sea', count: [pages.length + 1, n] });
      L.text(3, 1, fi(e) ? 'Aallokko' : 'Waves', C.White);
      L.text(5, 22, fi(e) ? 'Kork' : 'Hgt', C.Cyan);
      L.text(5, 28, fi(e) ? 'Suunta' : 'Dir', C.Cyan);
      L.text(5, 35, fi(e) ? 'Vesi' : 'Wat', C.Cyan);
      d.sea.waves.slice(0, 8).forEach((b, i) => {
        const row = 6 + i;
        L.text(row, 1, pad(b.name.replace(/ aaltopoiju$/, ''), 18), C.White);
        L.right(row, 25, b.hs == null ? '-' : `${dec(e.lang, b.hs, 1)}m`, C.Yellow);
        L.text(row, 29, pad(dir(e.lang, b.dir), 2), C.Cyan);
        L.right(row, 38, tt(b.tw), C.White);
      });
      const top = [...d.winds].sort((a, b) => b.ws - a.ws).slice(0, 5);
      if (top.length) {
        L.text(15, 1, fi(e) ? 'Kovimmat tuulet m/s' : 'Strongest winds m/s', C.Cyan);
        top.forEach((w, i) => {
          L.text(16 + i, 1, pad(w.name, 24), C.White);
          L.text(16 + i, 26, pad(dir(e.lang, w.wd, w.ws), 2), C.Cyan);
          L.right(16 + i, 31, String(Math.round(w.ws)), C.Yellow);
          if (w.wg != null) L.right(16 + i, 37, `(${Math.round(w.wg)})`, C.White);
        });
      }
      footer(L, fi(e) ? 'Ilmatieteen laitos' : 'FMI', WEATHER(e));
      pages.push(L);
    }
    if (d.sea.levels.length) {
      const L = frame({ title: fi(e) ? 'Vedenkorkeus' : 'Sea level', count: [pages.length + 1, n] });
      L.text(3, 1, fi(e) ? 'cm teoreettisesta keskivedestä' : 'cm from the theoretical mean', C.White);
      L.text(5, 17, fi(e) ? 'Nyt' : 'Now', C.Cyan);
      L.text(5, 23, fi(e) ? 'Max 48 h' : 'Max 48 h', C.Cyan);
      L.text(5, 35, fi(e) ? 'Vesi' : 'Wat', C.Cyan);
      d.sea.levels.slice(0, 15).forEach((s, i) => {
        const row = 6 + i;
        L.text(row, 1, pad(s.name.split(' ')[0], 13), C.White);
        L.right(row, 19, cm(s.level), s.level >= 60 ? C.Red : s.level >= 30 ? C.Yellow : C.Green);
        if (s.fc) {
          L.right(row, 25, cm(s.fc.max.cm), s.fc.max.cm >= 60 ? C.Red : s.fc.max.cm >= 30 ? C.Yellow : C.Green);
          L.text(row, 27, wd(e.lang, s.fc.max.time, TZ), C.White);
        }
        L.right(row, 38, tt(s.tw), C.White);
      });
      footer(L, fi(e) ? 'Ilmatieteen laitos' : 'FMI', WEATHER(e));
      pages.push(L);
    }
    return pages.length ? pages : null;
  },
};

const yesterday: PageDef = {
  num: 406,
  slide: 'yesterday',
  section: 400,
  title: { fi: 'Eilisen sää', en: 'Yesterday' },
  short: { fi: 'Eilen', en: 'Yesterday' },
  async build(e) {
    const d = await e.prep<YesterdayData>('yesterday');
    if (!d) return null;
    const L = frame({ title: fi(e) ? 'Eilisen sää' : "Yesterday's weather" });
    L.text(3, 1, day(e, d.date), C.White);
    const pick = (k: 'tmax' | 'tmin' | 'rr', hi: boolean) => {
      const xs = d.stations.filter((s) => s[k] != null);
      return xs.length ? xs.reduce((a, b) => ((hi ? b[k]! > a[k]! : b[k]! < a[k]!) ? b : a)) : null;
    };
    const ext: [string, string, string | undefined, C][] = [];
    const w = pick('tmax', true),
      c = pick('tmin', false),
      r = pick('rr', true);
    if (w) ext.push([fi(e) ? 'Lämpimin' : 'Warmest', t1(e, w.tmax), w.name, C.Yellow]);
    if (c) ext.push([fi(e) ? 'Kylmin' : 'Coldest', t1(e, c.tmin), c.name, C.Cyan]);
    if (r && r.rr! > 0) ext.push([fi(e) ? 'Sateisin' : 'Wettest', `${dec(e.lang, r.rr, 1)}mm`, r.name, C.Green]);
    ext.forEach(([label, v, name, col], i) => {
      L.text(5 + i, 1, pad(label, 9), C.Cyan);
      L.right(5 + i, 17, v, col);
      L.text(5 + i, 19, pad(name ?? '', 20), C.White);
    });
    const r0 = 6 + ext.length;
    L.text(r0, 17, fi(e) ? 'Alin' : 'Low', C.Cyan);
    L.text(r0, 24, fi(e) ? 'Ylin' : 'High', C.Cyan);
    L.text(r0, 31, fi(e) ? 'Sade mm' : 'Rain mm', C.Cyan);
    d.rows.slice(0, 22 - r0).forEach((x, i) => {
      const row = r0 + 1 + i;
      const s = x.station;
      L.text(row, 1, pad(x.name, 14), C.White);
      L.right(row, 21, t1(e, s.tmin), C.Cyan);
      L.right(row, 28, t1(e, s.tmax), C.Yellow);
      // FMI: -1 = no precipitation, 0 = a trace
      L.right(row, 37, s.rr == null || s.rr < 0 ? '-' : s.rr === 0 ? (fi(e) ? 'hiven' : 'trace') : dec(e.lang, s.rr, 1), C.Green);
    });
    footer(L, fi(e) ? 'Ilmatieteen laitos' : 'FMI', WEATHER(e));
    return [L];
  },
};

const snow: PageDef = {
  num: 407,
  slide: 'snow',
  section: 400,
  title: { fi: 'Lumitilanne', en: 'Snow depth' },
  short: { fi: 'Lumi', en: 'Snow' },
  async build(e) {
    const d = await e.prep<SnowData>('snow');
    if (!d) return null;
    const L = frame({ title: fi(e) ? 'Lumitilanne' : 'Snow depth' });
    L.text(3, 1, `${fi(e) ? 'Lumensyvyys aamulla' : 'Snow depth in the morning'} ${dm(e.lang, `${d.date}T12:00:00Z`, 'UTC')}`, C.White);
    const word = (cm: number) => (cm < 0 ? (fi(e) ? 'ei lunta' : 'no snow') : cm === 0 ? (fi(e) ? 'laikuittain' : 'patchy') : `${cm} cm`);
    d.rows.slice(0, 8).forEach((r, i) => {
      L.text(5 + i, 1, pad(r.name, 18), C.White);
      L.right(5 + i, 39, word(r.snow), r.snow > 0 ? C.Yellow : C.Cyan);
    });
    const measured = d.stations.filter((s) => s.snow != null);
    const withSnow = measured.filter((s) => s.snow! >= 1);
    const deep = [...withSnow].sort((a, b) => b.snow! - a.snow!).slice(0, 5);
    let row = 6 + Math.min(8, d.rows.length);
    L.text(row++, 1, fi(e) ? `Lunta ${withSnow.length}/${measured.length} asemalla` : `Snow at ${withSnow.length}/${measured.length} stations`, C.Cyan);
    if (deep.length) {
      row++;
      L.text(row++, 1, fi(e) ? 'Eniten lunta' : 'Deepest snow', C.Cyan);
      for (const s of deep) {
        if (row > 22) break;
        L.text(row, 1, pad(s.name, 30), C.White);
        L.right(row++, 39, `${s.snow} cm`, C.Yellow);
      }
    }
    footer(L, fi(e) ? 'Ilmatieteen laitos' : 'FMI', WEATHER(e));
    return [L];
  },
};

const lakes: PageDef = {
  num: 408,
  slide: 'lakes',
  section: 400,
  title: { fi: 'Järvet', en: 'Lakes' },
  short: { fi: 'Järvet', en: 'Lakes' },
  async build(e) {
    const d = await e.prep<LakesData>('lakes');
    if (!d) return null;
    const name = (s: string) => s.replace(/\s+/g, ' ').trim();
    const ddm = (iso: string) => dm(e.lang, `${iso}T12:00:00Z`, 'UTC');
    const pages: ((L: Layout) => void)[] = [];
    if (d.lakes.temps.length)
      pages.push((L) => {
        L.text(3, 1, fi(e) ? 'Pintaveden lämpötila' : 'Surface water temperature', C.White);
        d.lakes.temps.slice(0, 17).forEach((s, i) => {
          L.text(5 + i, 1, pad(name(s.name), 25), C.White);
          L.right(5 + i, 31, t1(e, s.t), C.Yellow);
          L.right(5 + i, 39, ddm(s.date), C.Cyan);
        });
      });
    if (d.lakes.ice.length)
      pages.push((L) => {
        L.text(3, 1, fi(e) ? 'Jäänpaksuus cm' : 'Ice thickness cm', C.White);
        d.lakes.ice.slice(0, 17).forEach((s, i) => {
          L.text(5 + i, 1, pad(name(s.name), 25), C.White);
          L.right(5 + i, 31, s.weak ? (fi(e) ? 'heikko' : 'weak') : String(s.ice), C.Yellow);
          L.right(5 + i, 39, ddm(s.date), C.Cyan);
        });
      });
    if (!pages.length) return null;
    return pages.map((fill, i) => {
      const L = frame({ title: fi(e) ? 'Järvet ja joet' : 'Lakes and rivers', count: [i + 1, pages.length] });
      fill(L);
      footer(L, fi(e) ? 'Suomen ympäristökeskus' : 'Finnish Environment Inst.', WEATHER(e));
      return L;
    });
  },
};

const soundings: PageDef = {
  num: 410,
  slide: 'sounding',
  section: 400,
  title: { fi: 'Luotaukset', en: 'Soundings' },
  short: { fi: 'Luotaus', en: 'Sounding' },
  async build(e) {
    const d = await e.prep<SoundingData>('sounding');
    if (!d) return null;
    const L = frame({ title: fi(e) ? 'Luotaukset' : 'Soundings' });
    const km = (m: number) => `${dec(e.lang, m / 1000, 1)} km`;
    let row = 3;
    for (const s of d.soundings) {
      if (row > 19) break;
      // double height spends an attribute cell: start one column in
      L.text(row, 2, s.name.split(' ')[0], C.Yellow, { dh: true });
      L.right(row, 39, `${fi(e) ? 'klo' : 'at'} ${hm(e.lang, s.time, TZ)}`, C.White);
      row += 2;
      const line = (label: string, v: string) => {
        L.text(row, 1, pad(label, 15), C.Cyan);
        L.text(row++, 17, v.slice(0, 22), C.White);
      };
      line('T850 / T500', `${t1(e, s.t850)} / ${t1(e, s.t500)}`);
      const zero = s.zero.length ? km(s.zero[0]) : s.levels[0][2] < 0 ? (fi(e) ? 'pakkasta maasta' : 'below 0 at ground') : '-';
      line(fi(e) ? 'Nollaraja' : 'Freezing level', zero);
      if (s.inversions.length) {
        const v = s.inversions[0];
        line(fi(e) ? 'Inversio' : 'Inversion', `${dec(e.lang, v.base / 1000, 1)}-${km(v.top)} +${dec(e.lang, v.dt, 1)}`);
      }
      if (s.moist.length) line(fi(e) ? 'Kostea kerros' : 'Moist layer', s.moist.slice(0, 2).map((m) => `${dec(e.lang, m.base / 1000, 1)}-${dec(e.lang, m.top / 1000, 1)}`).join(', ') + ' km');
      row++;
    }
    footer(L, fi(e) ? 'Ilmatieteen laitos' : 'FMI', WEATHER(e));
    return [L];
  },
};

const winterNav: PageDef = {
  num: 411,
  slide: 'winternav',
  section: 400,
  title: { fi: 'Talvimerenk.', en: 'Winter nav.' },
  short: { fi: 'Merenk.', en: 'Ice nav' },
  async build(e) {
    const d = await e.prep<WinterNavData>('winternav');
    if (!d) return null;
    const ORDER = ['IAS', 'IA', 'IB', 'IC', 'II', 'I'];
    const groups = new Map<string, string[]>();
    for (const p of d.file.ports) if (p.nat === 'FI' && p.restriction) groups.set(p.restriction, [...(groups.get(p.restriction) ?? []), p.name]);
    const sorted = [...groups.entries()].sort((a, b) => ORDER.indexOf(iceClass(a[0])) - ORDER.indexOf(iceClass(b[0])));
    const lines: { s: string; c: C }[] = [];
    for (const [r, names] of sorted) {
      lines.push({ s: r, c: C.Yellow });
      for (const l of wrap(names.join(', '), 36)) lines.push({ s: `  ${l}`, c: C.White });
    }
    const closed = d.file.ports.filter((p) => p.closed);
    if (closed.length) {
      lines.push({ s: fi(e) ? 'Suljettu' : 'Closed', c: C.Red });
      for (const l of wrap(closed.map((p) => p.name).join(', '), 36)) lines.push({ s: `  ${l}`, c: C.White });
    }
    // icebreakers on their own subpage
    const ACT: Record<string, [string, string]> = {
      LED: ['avustaa', 'escorting'], TOW: ['hinaa', 'towing'], LOC: ['jäänmurto', 'icebreaking'], MOVE: ['siirtyy', 'moving'],
      TRANS: ['siirtyy', 'moving'], STOP: ['odottaa', 'waiting'], WAIT: ['odottaa', 'waiting'], OUT: ['ei toim.', 'out'],
    };
    const ships = d.file.icebreakers.filter((s) => s.nat === 'FI');
    const per = 17;
    const chunks: { s: string; c: C }[][] = [];
    for (let i = 0; i < lines.length; i += per) chunks.push(lines.slice(i, i + per));
    const n = chunks.slice(0, 3).length + (ships.length ? 1 : 0);
    const out: Layout[] = chunks.slice(0, 3).map((ch, i) => {
      const L = frame({ title: fi(e) ? 'Talvimerenkulku' : 'Winter navigation', count: [i + 1, n] });
      L.text(3, 1, fi(e) ? 'Avustusrajoitukset: jääluokka, dwt' : 'Assistance: ice class, dwt', C.Cyan);
      ch.forEach((l, k) => L.text(5 + k, 1, l.s.slice(0, 38), l.c));
      footer(L, 'Fintraffic', WEATHER(e));
      return L;
    });
    if (ships.length) {
      const L = frame({ title: fi(e) ? 'Jäänmurtajat' : 'Icebreakers', count: [n, n] });
      ships.slice(0, 16).forEach((s, i) => {
        L.text(4 + i, 1, pad(s.name, 16), C.Yellow);
        const a = s.activity?.type ? (ACT[s.activity.type]?.[fi(e) ? 0 : 1] ?? s.activity.type) : s.sog != null && s.sog >= 1 ? (fi(e) ? 'liikkeellä' : 'under way') : fi(e) ? 'paikallaan' : 'stationary';
        L.text(4 + i, 18, `${a}${s.activity?.assisted ? ` ${s.activity.assisted}` : ''}`.slice(0, 21), C.White);
      });
      footer(L, 'Fintraffic', WEATHER(e));
      out.push(L);
    }
    return out.length ? out : null;
  },
};

const trains: PageDef = {
  num: 426,
  slide: 'trains',
  section: 400,
  title: { fi: 'Junat', en: 'Trains' },
  async build(e) {
    const d = await e.prep<TrainsData>('trains');
    if (!d) return null;
    const ts = d.file.trains;
    const L = frame({ title: fi(e) ? 'Junaliikenne' : 'Trains' });
    const late = ts.filter((t) => (t.delay ?? 0) > 5);
    const onTime = Math.round((100 * (ts.length - late.length)) / ts.length);
    L.text(3, 1, fi(e) ? `${ts.length} junaa liikenteessä, ${onTime} % ajallaan` : `${ts.length} trains running, ${onTime}% on time`, C.White);
    L.text(5, 1, fi(e) ? 'Myöhässä' : 'Late', C.Cyan);
    L.text(5, 35, 'min', C.Cyan);
    const route = (t: (typeof ts)[number]) => (t.from && t.from === t.to ? (fi(e) ? 'Kehärata' : 'Ring line') : `${t.from ?? ''}-${t.to ?? ''}`);
    const list = ts.filter((t) => (t.delay ?? 0) > 3).slice(0, 16);
    if (!list.length) L.text(6, 1, fi(e) ? 'Junat kulkevat aikataulussa.' : 'Trains are running on time.', C.Green);
    list.forEach((t, i) => {
      const row = 6 + i;
      L.text(row, 1, pad(t.commuter && t.line ? t.line : `${t.type} ${t.num}`, 8), C.Yellow);
      L.text(row, 10, pad(route(t), 23), C.White);
      L.right(row, 38, `+${t.delay}`, (t.delay ?? 0) > 30 ? C.Red : (t.delay ?? 0) > 10 ? C.Yellow : C.Green);
    });
    footer(L, 'Fintraffic', WEATHER(e));
    return [L];
  },
};

// Air pressure: isobars every 8 hPa (4 hPa is a solid block around a deep low at ~40 km per
// pixel), white over the sea and cut out of the solid green land, M/K centres as text; subpages now,
// +12, +24, +36 h. The 3-hour tendency is in the table only: a second colour field under the
// isobars would cost an attribute cell at every crossing.
const STEP = 2 * ISOBAR_STEP;

const pressure: PageDef = {
  num: 412,
  slide: 'pressure',
  section: 400,
  title: { fi: 'Ilmanpaine', en: 'Pressure' },
  async build(e) {
    const d = await e.prep<PressureData>('pressure');
    if (!d) return null;
    const base = await loadBasemap('nordic-wide');
    const g = d.grid;
    // the slide's whole map, columns 1-27 (column 0 holds each row's first attribute), rows 3-20
    const m = rasterize(base, { extent: base.extent, maxW: 54, maxH: 54 });
    const top = 3;
    const left = 1;
    const end = g.times[g.times.length - 1];
    const offsets = [0, 12, 24, 36].filter((h) => e.now.getTime() + h * 3600_000 <= end);
    const letter = fi(e) ? { H: 'K', L: 'M' } : { H: 'H', L: 'L' };
    return offsets.map((h, si) => {
      const tm = e.now.getTime() + h * 3600_000;
      const tf = g.timeIndex(tm);
      const L = frame({ title: fi(e) ? 'Ilmanpaine' : 'Air pressure', count: [si + 1, offsets.length] });
      const p = new Float32Array(m.w * m.h);
      for (let y = 0; y < m.h; y++)
        for (let x = 0; x < m.w; x++) {
          const [ex, ny] = m.toMap(x, y);
          p[y * m.w + x] = g.sample('p', tf, ex, ny);
        }
      // a pixel is on an isobar when a multiple of 4 hPa lies between it and its right or lower neighbour
      const band = (v: number) => Math.floor(v / STEP);
      const iso = (x: number, y: number) => {
        const v = p[y * m.w + x];
        if (Number.isNaN(v)) return false;
        for (const [dx, dy] of [[1, 0], [0, 1]]) {
          if (x + dx >= m.w || y + dy >= m.h) continue;
          const u = p[(y + dy) * m.w + x + dx];
          if (!Number.isNaN(u) && band(u) !== band(v)) return true;
        }
        return false;
      };
      // land solid green with the isobars cut out of it, isobars white over the sea; hold
      // mosaics keep the colour changes at the coast from opening gaps
      const bm = toBitmap(m, (k, x, y) => (k ? (iso(x, y) ? 0 : C.Green) : iso(x, y) ? C.White : 0));
      L.blit(bm, top, left);
      for (let r = top; r < top + Math.ceil(m.h / 3); r++) L.hold.add(r);
      // centres on the map as text: "M961"
      const i0 = Math.round(tf);
      for (const c of d.centres[i0] ?? []) {
        const [x, y] = m.fromMap(c.x, c.y);
        if (x < 0 || y < 0 || x >= m.w || y >= m.h) continue;
        const s = `${letter[c.kind]}${Math.round(c.hpa)}`;
        const col = Math.max(2, Math.min(27 - s.length, left + Math.round(x / 2) - 1));
        const r = top + Math.floor(y / 3);
        for (let k = col - 1; k <= col + s.length && k <= 27; k++) L.rows[r][k] = { ...L.rows[r][k], code: 0x20, mosaic: false };
        L.text(r, col, s, c.kind === 'L' ? C.Red : C.Cyan);
      }
      // time and the places on the right
      // (not double height: that would hide the map row below)
      L.text(4, 29, h === 0 ? (fi(e) ? 'NYT' : 'NOW') : `+${h} h`, C.Yellow);
      L.text(5, 29, `${wd(e.lang, tm, TZ)} ${hm(e.lang, Math.round(tm / 3600_000) * 3600_000, TZ)}`, C.White);
      d.points.slice(0, 6).forEach((pt, k) => {
        const [ex, ny] = forward(pt.lat, pt.lon);
        const v = g.sample('p', tf, ex, ny);
        const dp = v - g.sample('p', tf - 3, ex, ny);
        const r = 8 + k * 2;
        L.text(r, 29, pad(pt.name, 11), C.Cyan);
        if (Number.isNaN(v)) return;
        L.text(r + 1, 29, rpad(String(Math.round(v)), 4), C.White);
        if (!Number.isNaN(dp)) {
          const sgn = dp >= 0.05 ? '+' : dp <= -0.05 ? '-' : ' ';
          L.text(r + 1, 34, `${sgn}${dec(e.lang, Math.abs(dp), 1)}`, dp < -0.7 ? C.Red : dp > 0.7 ? C.Cyan : C.White);
        }
      });
      L.text(20, 29, fi(e) ? 'hPa, muutos' : 'hPa, change', C.White);
      L.text(21, 29, fi(e) ? '3 tunnissa' : 'in 3 hours', C.White);
      L.text(22, 2, `${letter.L} ${fi(e) ? 'matala' : 'low'}`, C.Red);
      L.text(22, 12, `${letter.H} ${fi(e) ? 'korkea' : 'high'}`, C.Cyan);
      L.text(22, 22, fi(e) ? 'väli 8 hPa' : '8 hPa step', C.White);
      footer(L, `HARMONIE ${dm(e.lang, d.origin, TZ)} ${hm(e.lang, d.origin, TZ)}`, WEATHER(e));
      return L;
    });
  },
};

export const EXTRA_PAGES: PageDef[] = [sea, yesterday, snow, lakes, soundings, winterNav, pressure, trains];

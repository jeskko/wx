<script lang="ts">
  import { t } from '../i18n';
  import { autoscroll } from '../lib/autoscroll';
  import type { Track } from '../engine/audio';
  import type { SlideProps } from '../engine/types';

  let { ctx, data }: SlideProps<{ tracks: Track[] }> = $props();
  const L = $derived(ctx.lang);

  // group tracks by artist + license: "Artist — “A”, “B” (CC BY 4.0)"
  const byArtist = $derived.by(() => {
    const m = new Map<string, { artist: string; license: string; titles: string[] }>();
    for (const tr of data.tracks) {
      const k = `${tr.artist}|${tr.license}`;
      if (!m.has(k)) m.set(k, { artist: tr.artist, license: tr.license, titles: [] });
      m.get(k)!.titles.push(tr.title);
    }
    return [...m.values()];
  });

  const SOURCES = $derived([
    { name: 'Natural Earth', what: { fi: 'karttapohjat', en: 'base maps' }, lic: 'public domain' },
    { name: 'Wikidata', what: { fi: 'tulevat vaalipäivät (liputuspäivät)', en: 'upcoming election days (flag days)' }, lic: 'CC0' },
    { name: 'GeoNames', what: { fi: 'paikkahaku', en: 'place search' }, lic: 'CC BY 4.0' },
    { name: 'Ilmatieteen laitos / Finnish Meteorological Institute', what: { fi: 'havainnot, lumensyvyys, luotaukset, ennusteet, tutka, salamat, merisää, ilmanlaatu, UV-indeksi, varoitukset, magnetometrit, VHF/UHF-radiokeli (mallista laskettu)', en: 'observations, snow depth, soundings, forecasts, radar, lightning, sea, air quality, UV index, warnings, magnetometers, VHF/UHF propagation (computed from the model)' }, lic: 'CC BY 4.0' },
    { name: 'Säteilyturvakeskus / STUK', what: { fi: 'ulkoisen säteilyn annosnopeus (Ilmatieteen laitoksen avoimen datan kautta)', en: 'external dose rate (via FMI open data)' }, lic: 'CC BY 4.0' },
    { name: 'Suomen ympäristökeskus (Syke) / Finnish Environment Institute', what: { fi: 'järvien ja jokien veden lämpötila ja jäänpaksuus', en: 'lake and river water temperature and ice thickness' }, lic: 'CC BY 4.0' },
    { name: 'SMHI', what: { fi: 'havainnot Ruotsista', en: 'observations in Sweden' }, lic: 'CC BY 4.0' },
    { name: 'DMI', what: { fi: 'havainnot Tanskasta ja Färsaarilta', en: 'observations in Denmark and the Faroe Islands' }, lic: 'CC BY 4.0' },
    { name: 'Keskkonnaagentuur / Estonian Environment Agency', what: { fi: 'havainnot Virosta', en: 'observations in Estonia' }, lic: L === 'fi' ? 'avoin data' : 'open data' },
    { name: 'Veðurstofa Íslands / Icelandic Met Office', what: { fi: 'havainnot Islannista', en: 'observations in Iceland' }, lic: L === 'fi' ? 'avoin data' : 'open data' },
    { name: 'Fintraffic / Digitraffic', what: { fi: 'ajokeli, tiesääasemat, kelikamerat, liikennetiedotteet, talvimerenkulku ja junaliikenne', en: 'road conditions, road weather stations, weather cameras, traffic announcements, winter navigation and trains' }, lic: 'CC BY 4.0' },
    { name: 'ECMWF', what: { fi: 'maailmankartat (Ilmatieteen laitoksen avoimen datan kautta)', en: 'world maps (via FMI open data)' }, lic: 'CC BY 4.0' },
    { name: 'MET Norway', what: { fi: 'sadetutkan lyhyt ennuste, UV-indeksin ennuste, ennusteet Suomen ulkopuolelle ja haetuille paikoille', en: 'precipitation nowcast, UV index forecast, forecasts outside Finland and for searched places' }, lic: 'CC BY 4.0' },
    { name: 'CelesTrak', what: { fi: 'avaruusasemien ratatiedot (ylilennot lasketaan SGP4-mallilla)', en: 'space station orbital elements (passes computed with SGP4)' }, lic: L === 'fi' ? 'avoin data' : 'open data' },
    { name: 'NOAA Aviation Weather Center', what: { fi: 'METAR, TAF', en: 'METAR, TAF' }, lic: 'public domain' },
    { name: 'NOAA Space Weather Prediction Center', what: { fi: 'Kp-indeksi, revontuliovaali, aurinkotuuli, auringonpilkut ja -sykli, purkaukset, röntgen- ja protonivuo, avaruussääasteikot, HF-vaimennus (D-RAP), ionosfäärin elektronitiheys (GloTEC)', en: 'Kp index, auroral oval, solar wind, sunspots and the solar cycle, flares, X-ray and proton flux, space weather scales, HF absorption (D-RAP), ionospheric electron density (GloTEC)' }, lic: 'public domain' },
    { name: 'NMDB · Oulun yliopisto / University of Oulu, SGO', what: { fi: 'Oulun neutronimonitorin kosmisen säteilyn mittaukset (cosmicrays.oulu.fi). We acknowledge the NMDB database www.nmdb.eu, founded under the European Union\'s FP7 programme (contract no. 213007) for providing data.', en: 'Oulu neutron monitor cosmic ray counts (cosmicrays.oulu.fi). We acknowledge the NMDB database www.nmdb.eu, founded under the European Union\'s FP7 programme (contract no. 213007) for providing data.' }, lic: L === 'fi' ? 'ei-kaupalliseen käyttöön' : 'non-commercial use' },
    { name: 'NASA / SDO (AIA, HMI)', what: { fi: 'kuvat Auringosta', en: 'images of the Sun' }, lic: L === 'fi' ? 'vapaa käyttö, lähde mainittava' : 'free to use with credit' },
    { name: 'VOACAP · DVOACAP (VE3NEA) · DVOACAP-Python', what: { fi: 'HF-radiokelin ennustemalli', en: 'HF propagation model' }, lic: 'public domain · MIT' },
  ]);
</script>

<div class="panel credits" use:autoscroll={{ total: ctx.duration * 1000 }}>
  <p class="lead">{t(L, 'credits')}</p>
  <ul>
    {#each SOURCES as s (s.name)}
      <li><b>{s.name}</b> — {s.what[L]} <span class="lic">({s.lic})</span></li>
    {/each}
  </ul>
  {#if data.tracks.length}
    <h3>{t(L, 'music')}</h3>
    <ul class="music">
      {#each byArtist as g (g.artist + g.license)}
        <li><b>{g.artist}</b> — {g.titles.map((x) => `“${x}”`).join(', ')} <span class="lic">({g.license})</span></li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .credits {
    height: 100%;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    gap: 8px;
    font-size: 25px;
  }
  .lead {
    font-size: 36px;
    color: var(--c-accent);
    margin: 0 0 6px;
  }
  ul {
    margin: 0;
    padding-left: 1.1em;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .music {
    font-size: 21px;
    line-height: 1.25;
  }
  h3 {
    margin: 12px 0 0;
    font-size: 28px;
    color: var(--c-accent);
  }
  .lic {
    color: var(--c-label);
  }
  .credits > :global(*) {
    flex: none;
  }
</style>

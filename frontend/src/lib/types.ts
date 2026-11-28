// Shapes of the JSON files written by the backend baker (backend/wx/jobs.py).

export type Lang = 'fi' | 'en';
export type Localized = Record<Lang, string>;

export interface Place {
  id: string;
  name: Localized;
  lat: number;
  lon: number;
  country: string;
  region: string;
  icao: string | null;
  /** IANA time zone (custom places from the place search); else derived from country */
  tz?: string;
}

export interface PlacesFile {
  updated: string;
  places: Place[];
  airports: string[];
}

export interface Station {
  id: string | null;
  /** service for non-FMI stations: smhi, dmi, ee, is, frost */
  src?: string;
  name: string | null;
  region: string | null;
  lat: number;
  lon: number;
  time: string;
  t: number | null;
  ws: number | null;
  wg: number | null;
  wd: number | null;
  rh: number | null;
  td: number | null;
  r1h: number | null;
  ri: number | null;
  snow: number | null;
  p: number | null;
  ptend: number | null;
  vis: number | null;
  n: number | null;
  wawa: number | null;
}

export interface ObsFile {
  source: string;
  updated: string;
  stations: Station[];
}

/** Normalized weather symbol: kind or kind-intensity, see backend/wx/symbols.py */
export type Sym = string;

export interface Step {
  time: string;
  h: number;
  t: number | null;
  feels: number | null;
  ws: number | null;
  wg: number | null;
  wd: number | null;
  rh: number | null;
  pr: number | null;
  pop: number | null;
  cloud: number | null;
  p: number | null;
  sym: Sym | null;
}

export interface Day {
  date: string;
  partial: boolean;
  tmin: number;
  tmax: number;
  pr: number;
  wsmax: number | null;
  wgmax: number | null;
  wd: number | null;
  pop: number | null;
  sym: Sym | null;
}

export interface ForecastFile {
  place: string;
  source: 'fmi' | 'metno';
  updated: string;
  tz: string;
  hourly: Step[];
  daily: Day[];
}

export interface Metar {
  icao: string;
  name: string;
  lat: number;
  lon: number;
  time: string | null;
  raw: string;
  t: number | null;
  td: number | null;
  wd: number | null;
  wdvrb: boolean;
  wskt: number | null;
  wgkt: number | null;
  vis: number | null;
  qnh: number | null;
  wx: string | null;
  clouds: { cover: string; base: number | null }[];
  cat: 'VFR' | 'MVFR' | 'IFR' | 'LIFR' | null;
}

export interface Taf {
  icao: string;
  issued: string | null;
  from: string | null;
  to: string | null;
  raw: string;
}

export interface AviationFile {
  updated: string;
  metar: Record<string, Metar>;
  taf: Record<string, Taf>;
}

export interface WarningText {
  event: string | null;
  headline: string | null;
  description: string | null;
  instruction: string | null;
}

export interface Warning {
  id: string;
  sent: string | null;
  code: string | null;
  severity: 'Minor' | 'Moderate' | 'Severe' | 'Extreme' | null;
  urgency: string | null;
  certainty: string | null;
  onset: string | null;
  expires: string | null;
  color: 'green' | 'yellow' | 'orange' | 'red';
  text: Partial<Record<'fi' | 'sv' | 'en', WarningText>>;
  areas: { name: Partial<Record<'fi' | 'sv' | 'en', string>>; polygons: [number, number][][] }[];
}

export interface WarningsFile {
  updated: string;
  source: string;
  warnings: Warning[];
}

export interface KpRow {
  time: string;
  kp: number;
  kind: string;
}

export interface MagStation {
  code: string | null;
  name: string;
  lat: number;
  lon: number;
  range: number;
  dxmax: number;
  time: string;
  n: number;
}

export interface Ovation {
  observed: string;
  forecast: string;
  lat0: number;
  lon0: number;
  step: number;
  grid: number[][];
}

export interface AuroraFile {
  updated: string;
  kp: { observed: KpRow[]; forecast: KpRow[] } | null;
  ovation: Ovation | null;
  /** both polar caps as a PNG (aurora/ovation.png) */
  ovationGlobal?: { file: string; observed: string; forecast: string };
  solarwind: { time: string; bz: number | null; bt: number | null; speed: number | null } | null;
  mag: MagStation[] | null;
}

export interface HealthFile {
  updated: string;
  jobs: Record<string, { last_ok: string | null; age_s: number | null; interval_s: number; stale: boolean; errors: number; last_error: string | null }>;
}

/** sky/passes.json: visible space station passes per site (backend wx/sources/satellites.py) */
export interface SatPass {
  id: number;
  name: Localized;
  start: string;
  end: string;
  startAz: number;
  startAlt: number;
  endAz: number;
  endAlt: number;
  max: string;
  maxAlt: number;
  maxAz: number;
  mag: number;
  /** ends by entering Earth's shadow (fades out mid-sky) */
  fades: boolean;
  /** [alt, az] along the visible part */
  track: [number, number][];
}
export interface PassesFile {
  updated: string;
  days: number;
  minAlt: number;
  sites: Record<string, SatPass[]>;
}

export interface SeaFile {
  updated: string;
  waves: { name: string; lat: number; lon: number; time: string; hs: number | null; dir: number | null; period: number | null; tw: number | null }[];
  levels: {
    id?: string | null;
    name: string;
    lat: number;
    lon: number;
    time: string;
    level: number;
    trend: number | null;
    tw: number | null;
    /** FMI sea level forecast, hourly cm vs. the theoretical mean */
    fc?: { start: string; cm: number[]; max: { cm: number; time: string }; min: { cm: number; time: string } };
  }[];
}

/** strikes: [lat, lon, epoch seconds, cloud flash (1) / ground stroke (0), peak kA] */
export interface LightningFile {
  updated: string;
  minutes: number;
  strikes: [number, number, number, 0 | 1, number | null][];
}

export interface AirQualityStation {
  name: string;
  lat: number;
  lon: number;
  time: string;
  aqi: number;
  pm25: number | null;
  pm10: number | null;
  no2: number | null;
  o3: number | null;
}

export interface AirQualityFile {
  updated: string;
  stations: AirQualityStation[];
}

export interface RadiationStation {
  name: string;
  /** municipality, when it differs from the station name */
  mun?: string;
  lat: number;
  lon: number;
  time: string;
  /** dose rate, 10-min mean, µSv/h */
  dr: number;
  /** the station's own 24 h median and max (hourly values) */
  med: number | null;
  max: number;
}

export interface RadiationFile {
  updated: string;
  time: string | null;
  stations: RadiationStation[];
  /** network median per hour: [iso, µSv/h] */
  series: [string, number][];
}

/** FMI daily observation; rr / snow use FMI's convention: −1 = none, 0 = trace / patchy snow */
export interface DailyStation {
  name: string;
  lat: number;
  lon: number;
  tday: number | null;
  tmin: number | null;
  tmax: number | null;
  rr: number | null;
  snow: number | null;
}

export interface DailyFile {
  updated: string;
  /** the day of tday/tmin/tmax/rr (yesterday) */
  date: string | null;
  /** the morning of the snow depths */
  snowDate: string | null;
  stations: DailyStation[];
}

export interface TrainsFile {
  updated: string;
  /** passenger trains running now, most delayed first */
  trains: {
    num: number;
    type: string | null;
    line: string | null;
    commuter: boolean;
    lat: number | null;
    lon: number | null;
    speed: number | null;
    from: string | null;
    to: string | null;
    toTime: string | null;
    /** minutes at the last station passed */
    delay: number | null;
    at: string | null;
    cause: string | null;
  }[];
}

export interface WinterNavFile {
  updated: string;
  /** ports with an assistance restriction or suspension in force now */
  ports: { name: string; nat: string | null; lat: number; lon: number; restriction: string | null; since: string | null; closed: boolean; suspension: string | null }[];
  icebreakers: {
    mmsi: number;
    name: string;
    nat: string;
    lat: number;
    lon: number;
    sog: number | null;
    time: string;
    activity: { type: string | null; assisted: string | null; comment: string | null } | null;
  }[];
  dirways: { name: string | null; line: [number, number][] }[];
}

export interface Sounding {
  name: string;
  lat: number;
  lon: number;
  /** nominal launch time (00/06/12/18 UTC) */
  time: string;
  /** [p hPa, z m, t °C, td °C, ws m/s, wd °], surface first, then every 10 hPa */
  levels: [number, number, number, number | null, number | null, number | null][];
  t850: number | null;
  t700: number | null;
  t500: number | null;
  /** heights (m) where the temperature crosses 0 °C, lowest first */
  zero: number[];
  inversions: { base: number; top: number; dt: number }[];
  moist: { base: number; top: number }[];
  top: { p: number; z: number };
}

export interface SoundingFile {
  updated: string;
  soundings: Sounding[];
}

export interface LakeSite {
  id: number;
  name: string;
  lake: string | null;
  mun: string | null;
  lat: number;
  lon: number;
  date: string;
}

export interface LakesFile {
  updated: string;
  temps: (LakeSite & { t: number })[];
  /** total / clear ice and snow on the ice, cm; weak = ice too weak to measure */
  ice: (LakeSite & { ice: number | null; clear: number | null; snow: number | null; weak: boolean })[];
}

export interface UvObsStation {
  id: string;
  name: string;
  lat: number;
  lon: number;
  /** latest value if recent, else null */
  now: number | null;
  time: string;
  max: number;
  maxTime: string;
  /** today's values in `step`-minute slots from local midnight */
  values: (number | null)[];
}

export interface UvObsFile {
  updated: string;
  /** local midnight (UTC ISO) */
  start: string;
  step: number;
  stations: UvObsStation[];
}

/** MET Norway clear-sky UV index, hourly from `start`; keys are place ids and st-<fmisid> */
export interface UvFcFile {
  updated: string;
  points: Record<string, { start: string | null; uv: number[] }>;
}

export interface CapitalsFile {
  updated: string;
  capitals: Record<string, { metar: Metar | null; daily: Day[]; now: Step | null }>;
}

export interface CamInfo {
  station: string;
  preset: string;
  name: string;
  road: string | null;
  lat: number;
  lon: number;
  time: string;
  file: string;
}

export interface CamsFile {
  updated: string;
  places: Record<string, CamInfo[]>;
}

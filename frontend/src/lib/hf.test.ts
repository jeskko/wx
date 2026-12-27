import { describe, expect, it } from 'vitest';
import { liveMuf, type HfNowFile } from './hf';

const file: HfNowFile = {
  updated: '2026-12-27T02:05:00Z',
  time: '2026-12-27T01:35:00Z',
  regions: [
    { id: 'nordic', muf: 3.9, median_muf: 4.8, observed: true },
    { id: 'jp', muf: 9.1, median_muf: 9.6, observed: false },
    { id: 'eu-c', muf: null, median_muf: null, observed: false },
  ],
};

describe('liveMuf', () => {
  it('keeps only paths with observations', () => {
    expect(liveMuf(file, new Date('2026-12-27T02:10:00Z'))).toEqual({ time: file.time, muf: { nordic: 3.9 } });
  });
  it('drops an old map, a missing file and a map without any observed path', () => {
    expect(liveMuf(file, new Date('2026-12-27T03:40:00Z'))).toBeNull();
    expect(liveMuf(null, new Date())).toBeNull();
    expect(liveMuf({ ...file, regions: file.regions.slice(1) }, new Date('2026-12-27T02:10:00Z'))).toBeNull();
  });
});

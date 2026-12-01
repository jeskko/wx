import { describe, expect, it } from 'vitest';
import { contours } from './contour';

function field(nx: number, ny: number, fn: (i: number, j: number) => number): Float32Array {
  const a = new Float32Array(nx * ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) a[j * nx + i] = fn(i, j);
  return a;
}

describe('contours', () => {
  it('draws a closed ring around a minimum', () => {
    const f = field(11, 11, (i, j) => Math.hypot(i - 5, j - 5));
    const lines = contours(f, 11, 11, 3);
    expect(lines).toHaveLength(1);
    expect(lines[0].closed).toBe(true);
    for (const [x, y] of lines[0].pts) expect(Math.hypot(x - 5, y - 5)).toBeCloseTo(3, 0);
  });

  it('draws one open line across a gradient, edge to edge', () => {
    const f = field(8, 5, (i) => i);
    const lines = contours(f, 8, 5, 3.5);
    expect(lines).toHaveLength(1);
    expect(lines[0].closed).toBe(false);
    expect(lines[0].pts).toHaveLength(5);
    for (const [x] of lines[0].pts) expect(x).toBeCloseTo(3.5);
    const ys = lines[0].pts.map(([, y]) => y).sort((a, b) => a - b);
    expect(ys).toEqual([0, 1, 2, 3, 4]);
  });

  it('stops at data gaps', () => {
    const f = field(8, 5, (i, j) => (j === 2 ? NaN : i));
    const lines = contours(f, 8, 5, 3.5);
    expect(lines).toHaveLength(2);
    expect(lines.every((l) => !l.closed && l.pts.length === 2)).toBe(true);
  });
});

// Marching squares: iso-lines of a gridded field, joined into continuous polylines.

/** A contour line in grid coordinates (x = column, y = row, south row = 0). */
export interface Contour {
  pts: [number, number][];
  closed: boolean;
}

/**
 * Iso-lines at `level` of a field stored row-major with the south row first (like Grid).
 * Cells with a NaN corner are skipped, so lines end at data gaps and the grid edge.
 * Saddles are resolved with the cell's mean value.
 */
export function contours(f: ArrayLike<number>, nx: number, ny: number, level: number): Contour[] {
  // an edge crossing is identified by its edge: horizontal edge from node (i,j) to (i+1,j) = 2k,
  // vertical edge from (i,j) to (i,j+1) = 2k+1, where k = j*nx + i
  const segA: number[] = [];
  const segB: number[] = [];
  const add = (a: number, b: number) => {
    segA.push(a);
    segB.push(b);
  };
  for (let j = 0; j < ny - 1; j++) {
    for (let i = 0; i < nx - 1; i++) {
      const k = j * nx + i;
      const v0 = f[k]; // bottom-left
      const v1 = f[k + 1]; // bottom-right
      const v2 = f[k + nx + 1]; // top-right
      const v3 = f[k + nx]; // top-left
      if (Number.isNaN(v0) || Number.isNaN(v1) || Number.isNaN(v2) || Number.isNaN(v3)) continue;
      const c = (v0 > level ? 1 : 0) | (v1 > level ? 2 : 0) | (v2 > level ? 4 : 0) | (v3 > level ? 8 : 0);
      if (c === 0 || c === 15) continue;
      const bottom = 2 * k;
      const top = 2 * (k + nx);
      const left = 2 * k + 1;
      const right = 2 * (k + 1) + 1;
      switch (c) {
        case 1: case 14: add(left, bottom); break;
        case 2: case 13: add(bottom, right); break;
        case 3: case 12: add(left, right); break;
        case 4: case 11: add(right, top); break;
        case 6: case 9: add(bottom, top); break;
        case 7: case 8: add(left, top); break;
        case 5: case 10: {
          // saddle: corners 0 and 2 on one side, 1 and 3 on the other
          const high = (v0 + v1 + v2 + v3) / 4 > level;
          if ((c === 5) === high) {
            add(left, top);
            add(bottom, right);
          } else {
            add(left, bottom);
            add(right, top);
          }
          break;
        }
      }
    }
  }

  const byEdge = new Map<number, number[]>();
  for (let s = 0; s < segA.length; s++) {
    for (const e of [segA[s], segB[s]]) {
      const l = byEdge.get(e);
      if (l) l.push(s);
      else byEdge.set(e, [s]);
    }
  }
  const used = new Uint8Array(segA.length);
  const point = (e: number): [number, number] => {
    const k = e >> 1;
    const i = k % nx;
    const j = (k - i) / nx;
    const a = f[k];
    const b = e & 1 ? f[k + nx] : f[k + 1];
    const t = b === a ? 0.5 : (level - a) / (b - a);
    return e & 1 ? [i, j + t] : [i + t, j];
  };
  // follow unused segments from edge `e`, appending edges to `out`
  const walk = (e: number, out: number[]) => {
    for (;;) {
      const next = byEdge.get(e)?.find((s) => !used[s]);
      if (next === undefined) return;
      used[next] = 1;
      e = segA[next] === e ? segB[next] : segA[next];
      out.push(e);
    }
  };

  const lines: Contour[] = [];
  for (let s = 0; s < segA.length; s++) {
    if (used[s]) continue;
    used[s] = 1;
    const fwd = [segA[s], segB[s]];
    walk(segB[s], fwd);
    const closed = fwd.length > 2 && fwd[fwd.length - 1] === fwd[0];
    const back: number[] = [];
    if (!closed) walk(segA[s], back);
    const edges = [...back.reverse(), ...fwd];
    lines.push({ pts: edges.map(point), closed });
  }
  return lines;
}

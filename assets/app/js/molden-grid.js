(function (global) {
  'use strict';

  // One ten-thousandth of the smallest selectable isovalue (1e-4).
  const SCREENING_TAU = 1e-8;
  // At exact equality the product of three axis exponentials may round
  // above the single radial exponential used for screening.
  const BOUND_MARGIN = 1 + 1e-9;

  function buildAxisTables(count, originBohr, stepBohr, centerBohr) {
    const coord = new Float64Array(count);
    const sq = new Float64Array(count);
    for (let i = 0; i < count; i++) {
      const delta = originBohr + stepBohr * i - centerBohr;
      coord[i] = delta;
      sq[i] = delta * delta;
    }
    return { coord, sq };
  }

  function countShellFunctions(label, angularFlags) {
    const shell = String(label || '').trim().toLowerCase();
    if (shell === 's') return 1;
    if (shell === 'p') return 3;
    if (shell === 'sp') return 4;
    if (shell === 'd') return angularFlags && angularFlags.d === 'spherical' ? 5 : 6;
    if (shell === 'f') return angularFlags && angularFlags.f === 'spherical' ? 7 : 10;
    if (shell === 'g') return angularFlags && angularFlags.g === 'spherical' ? 9 : 15;
    throw new Error(`Unsupported Molden shell label "${label}".`);
  }

  // Bound the normalized radial sum and the weighted angular polynomial
  // independently. SP uses s normalization for coeff0 and p for coeff1.
  function shellEnvelope(primitives, coeffs, degree) {
    let amplitude = 0, weight = 0, alpha = Infinity;
    for (const p of primitives) {
      amplitude += Math.abs(p.coeff0) + Math.abs(p.coeff1);
      alpha = Math.min(alpha, p.exponent);
    }
    for (const c of coeffs) weight += Math.abs(c);
    const scale = amplitude * weight * [1, 1, 2, 4, 8][degree] * BOUND_MARGIN;
    const valueAt = r => scale * Math.max(1, r ** degree) * Math.exp(-alpha * r * r);
    return { alpha, valueAt };
  }

  function screeningRadius(primitives, coeffs, degree, tau) {
    if (tau === 0) return Infinity;
    const { alpha, valueAt } = shellEnvelope(primitives, coeffs, degree);
    if (valueAt(0) < tau) return -1;

    // The angular envelope can rise again above r=1. Bracket its
    // outermost crossing starting at the peak of r^l exp(-alpha r^2).
    let lo = 0, hi = Math.max(1, Math.sqrt(degree / (2 * alpha)));
    while (valueAt(hi) >= tau) {
      lo = hi;
      hi *= 2;
    }
    for (let n = 0; n < 60; n++) {
      const mid = (lo + hi) / 2;
      if (valueAt(mid) >= tau) lo = mid;
      else hi = mid;
    }
    return hi;
  }

  function axisRange(axis, radius) {
    const { coord } = axis;
    let start = 0, end = coord.length;
    while (start < end && coord[start] < -radius) start++;
    while (end > start && coord[end - 1] > radius) end--;
    return [start, end];
  }

  function prepareShell(shell, moCoefficients, angularFlags, axes, tau) {
    const shellLabel = String(shell && shell.label || '').trim().toLowerCase();
    const angularMomentum = ['s', 'p', 'd', 'f', 'g'].indexOf(shellLabel === 'sp' ? 's' : shellLabel);
    if (angularMomentum < 0) throw new Error(`Unsupported Molden shell label "${shellLabel}".`);
    const axialMoment = [1, 1, 3, 15, 105][angularMomentum]; // (2L - 1)!!
    const sphericalD = angularFlags?.d === 'spherical';
    const sphericalF = angularFlags?.f === 'spherical';
    const sphericalG = angularFlags?.g === 'spherical';
    // Radial factors normalize the axial Cartesian primitive. Apply the
    // remaining angular factors to the MO weights once per shell.
    let angularFactors;
    if (shellLabel === 'd') {
      const sqrt3 = Math.sqrt(3);
      angularFactors = sphericalD
        ? [0.5, sqrt3, sqrt3, sqrt3 / 2, sqrt3]
        : [1, 1, 1, sqrt3, sqrt3, sqrt3];
    } else if (shellLabel === 'f') {
      const sqrt15 = Math.sqrt(15);
      const sqrt5 = Math.sqrt(5);
      const f1 = Math.sqrt(6) / 4;
      const f3 = Math.sqrt(10) / 4;
      angularFactors = sphericalF
        ? [0.5, f1, f1, sqrt15 / 2, sqrt15, f3, f3]
        : [1, 1, 1, sqrt5, sqrt5, sqrt5, sqrt5, sqrt5, sqrt5, sqrt15];
    } else if (shellLabel === 'g') {
      const sqrt5 = Math.sqrt(5);
      const sqrt7 = Math.sqrt(7);
      const sqrt35 = Math.sqrt(35);
      const g1 = Math.sqrt(5 / 8);
      const g3 = Math.sqrt(35 / 8);
      const pairs = Math.sqrt(105) / 3;
      angularFactors = sphericalG
        ? [1 / 8, g1, g1, sqrt5 / 4, sqrt5 / 2, g3, g3, sqrt35 / 8, sqrt35 / 2]
        : [1, 1, 1, sqrt7, sqrt7, sqrt7, sqrt7, sqrt7, sqrt7, pairs, pairs, pairs, sqrt35, sqrt35, sqrt35];
    }
    const coeffs = angularFactors
      ? Float64Array.from(moCoefficients, (value, index) => value * angularFactors[index])
      : moCoefficients;
    const primitiveMeta = [];
    const primitives = Array.isArray(shell && shell.primitives) ? shell.primitives : [];
    for (const primitive of primitives) {
      const exponent = Number(primitive && primitive.exponent);
      if (!(Number.isFinite(exponent) && exponent > 0)) continue;
      const sNorm = Math.pow(2 * exponent / Math.PI, 0.75);
      const axialNorm = sNorm * Math.sqrt(Math.pow(4 * exponent, angularMomentum) / axialMoment);
      primitiveMeta.push({
        exponent,
        coeff0: axialNorm * (Number(primitive.coefficients?.[0]) || 0),
        coeff1: shellLabel === 'sp' ? sNorm * Math.sqrt(4 * exponent) * (Number(primitive.coefficients?.[1]) || 0) : 0,
      });
    }
    if (!primitiveMeta.length) return null;
    const degree = shellLabel === 'sp' ? 1 : angularMomentum;
    const radius = screeningRadius(primitiveMeta, coeffs, degree, tau);
    if (radius < 0) return null;
    const ranges = axes.map(axis => axisRange(axis, radius));
    if (ranges.some(([start, end]) => start === end)) return null;
    return { shellLabel, sphericalD, sphericalF, sphericalG, coeffs, primitiveMeta, degree, ranges };
  }

  // Primitive-major, with only the retained interval present on each axis.
  function axisFactors(axis, [start, end], primitives) {
    const length = end - start;
    const factors = new Float64Array(length * primitives.length);
    for (let p = 0; p < primitives.length; p++) {
      const exponent = primitives[p].exponent;
      for (let i = 0; i < length; i++) {
        factors[p * length + i] = Math.exp(-exponent * axis.sq[start + i]);
      }
    }
    return factors;
  }

  // Choose the angular polynomial once per shell. Each row computes the
  // coefficients of increasing powers of z in the original Molden order.
  function rowPolynomial({ shellLabel, sphericalD, sphericalF, sphericalG, coeffs: c }) {
    switch (shellLabel) {
      case 's':
        return (x, y, q) => { q[0] = c[0]; };
      case 'p':
        return (x, y, q) => {
          q[0] = c[0] * x + c[1] * y;
          q[1] = c[2];
        };
      case 'sp':
        return (x, y, q) => {
          q[0] = c[0];
          q[1] = c[1] * x + c[2] * y;
          q[2] = c[3];
        };
      case 'd':
        if (sphericalD) return (x, y, q) => {
          const xx = x * x, yy = y * y;
          q[0] = -c[0] * (xx + yy) + c[3] * (xx - yy) + c[4] * (x * y);
          q[1] = c[1] * x + c[2] * y;
          q[2] = 2 * c[0];
        };
        return (x, y, q) => {
          q[0] = c[0] * (x * x) + c[1] * (y * y) + c[3] * (x * y);
          q[1] = c[4] * x + c[5] * y;
          q[2] = c[2];
        };
      case 'f':
        if (sphericalF) return (x, y, q) => {
          const xx = x * x, yy = y * y, t = xx + yy;
          q[0] = -c[1] * x * t - c[2] * y * t + c[5] * x * (xx - 3 * yy) + c[6] * y * (3 * xx - yy);
          q[1] = -3 * c[0] * t + c[3] * (xx - yy) + c[4] * (x * y);
          q[2] = 4 * c[1] * x + 4 * c[2] * y;
          q[3] = 2 * c[0];
        };
        return (x, y, q) => {
          const xx = x * x, yy = y * y;
          q[0] = c[0] * xx * x + c[1] * yy * y + c[3] * x * yy + c[4] * xx * y;
          q[1] = c[5] * xx + c[8] * yy + c[9] * (x * y);
          q[2] = c[6] * x + c[7] * y;
          q[3] = c[2];
        };
      case 'g':
        if (sphericalG) return (x, y, q) => {
          const xx = x * x, yy = y * y, xy = x * y, t = xx + yy;
          q[0] = 3 * c[0] * t * t - c[3] * (xx - yy) * t - c[4] * xy * t
            + c[7] * (xx * xx - 6 * xx * yy + yy * yy) + c[8] * xy * (xx - yy);
          q[1] = -3 * c[1] * x * t - 3 * c[2] * y * t + c[5] * x * (xx - 3 * yy) + c[6] * y * (3 * xx - yy);
          q[2] = -24 * c[0] * t + 6 * c[3] * (xx - yy) + 6 * c[4] * xy;
          q[3] = 4 * c[1] * x + 4 * c[2] * y;
          q[4] = 8 * c[0];
        };
        return (x, y, q) => {
          const xx = x * x, yy = y * y, xy = x * y;
          q[0] = c[0] * xx * xx + c[1] * yy * yy + c[3] * xx * xy + c[5] * yy * xy + c[9] * xx * yy;
          q[1] = c[4] * xx * x + c[6] * yy * y + c[12] * xx * y + c[13] * x * yy;
          q[2] = c[10] * xx + c[11] * yy + c[14] * xy;
          q[3] = c[7] * x + c[8] * y;
          q[4] = c[2];
        };
    }
  }

  // Accumulate one contiguous row in primitive order, retaining double
  // precision until the completed shell contribution reaches the grid.
  function radialRow(row, amplitudes, ez) {
    const length = row.length;
    row.fill(0);
    for (let p = 0; p < amplitudes.length; p++) {
      const amplitude = amplitudes[p];
      const start = p * length;
      for (let k = 0; k < length; k++) row[k] += amplitude * ez[start + k];
    }
  }

  function rowWriter(data, z, q, r, sp, degree) {
    const n = r.length;
    if (sp) return start => {
      for (let k = 0; k < n; k++) data[start + k] += q[0] * r[k] + sp[k] * (q[1] + q[2] * z[k]);
    };
    switch (degree) {
      case 0: return start => {
        for (let k = 0; k < n; k++) data[start + k] += r[k] * q[0];
      };
      case 1: return start => {
        for (let k = 0; k < n; k++) data[start + k] += r[k] * (q[0] + z[k] * q[1]);
      };
      case 2: return start => {
        for (let k = 0; k < n; k++) data[start + k] += r[k] * (q[0] + z[k] * (q[1] + z[k] * q[2]));
      };
      case 3: return start => {
        for (let k = 0; k < n; k++) data[start + k] += r[k] * (q[0] + z[k] * (q[1] + z[k] * (q[2] + z[k] * q[3])));
      };
      case 4: return start => {
        for (let k = 0; k < n; k++) {
          const v = z[k];
          data[start + k] += r[k] * (q[0] + v * (q[1] + v * (q[2] + v * (q[3] + v * q[4]))));
        }
      };
    }
  }

  function accumulateBox(data, nxyz, axes, prepared) {
    const { primitiveMeta, ranges, degree } = prepared;
    const [[i0, i1], [j0, j1], [k0, k1]] = ranges;
    const [, ny, nz] = nxyz;
    const [ex, ey, ez] = axes.map((axis, i) => axisFactors(axis, ranges[i], primitiveMeta));
    const [x, y, z] = axes.map(axis => axis.coord);
    const np = primitiveMeta.length;
    const a0 = new Float64Array(np), r0 = new Float64Array(k1 - k0);
    const sp = prepared.shellLabel === 'sp';
    const a1 = sp ? new Float64Array(np) : null;
    const r1 = sp ? new Float64Array(k1 - k0) : null;
    const q = new Float64Array(5);
    const polynomial = rowPolynomial(prepared);
    const write = rowWriter(data, z.slice(k0, k1), q, r0, r1, degree);
    for (let i = i0; i < i1; i++) {
      for (let j = j0; j < j1; j++) {
        for (let p = 0; p < np; p++) {
          const xy = ex[p * (i1 - i0) + i - i0] * ey[p * (j1 - j0) + j - j0];
          a0[p] = primitiveMeta[p].coeff0 * xy;
          if (sp) a1[p] = primitiveMeta[p].coeff1 * xy;
        }
        polynomial(x[i], y[j], q);
        radialRow(r0, a0, ez);
        if (sp) radialRow(r1, a1, ez);
        write((i * ny + j) * nz + k0);
      }
    }
  }

  // The legacy single-shell entry point also evaluates individual samples
  // in Float64. Its default is the complete, unscreened shell.
  function accumulateShell(data, nxyz, xAxis, yAxis, zAxis, shell, coefficients, angularFlags) {
    const axes = [xAxis, yAxis, zAxis];
    const prepared = prepareShell(shell, coefficients, angularFlags, axes, 0);
    if (prepared) accumulateBox(data, nxyz, axes, prepared);
  }

  function visitShells(inputs, data) {
    const { centers, atomBlocks, angularFlags = {}, coefficients, origin, stepBohr, nxyz,
      tau = SCREENING_TAU, moIndex = 0 } = inputs;
    let offset = 0, pairs = 0;
    for (const block of atomBlocks) {
      const atomIndex = Number(block?.atomIndex);
      const center = centers[atomIndex];
      if (!center) throw new Error(`Molden MO rendering failed: basis atom index ${atomIndex + 1} is out of range.`);
      const axes = nxyz.map((n, i) => buildAxisTables(n, origin[i], stepBohr, center[i]));
      const shells = Array.isArray(block?.shells) ? block.shells : [];
      for (const shell of shells) {
        const flags = shell?.angularRepresentation
          ? { ...angularFlags, [shell.label]: shell.angularRepresentation }
          : angularFlags;
        const end = offset + countShellFunctions(shell?.label, flags);
        if (end > coefficients.length) {
          throw new Error(`Molden MO rendering failed: MO ${moIndex + 1} is missing coefficients for shell "${shell?.label}" on atom ${atomIndex + 1}.`);
        }
        const prepared = prepareShell(shell, coefficients.subarray(offset, end), flags, axes, tau);
        offset = end;
        if (!prepared) continue;
        if (data) accumulateBox(data, nxyz, axes, prepared);
        else pairs += prepared.ranges.reduce((size, [start, stop]) => size * (stop - start), 1);
      }
    }
    return pairs;
  }

  function estimateWork(inputs) {
    return visitShells(inputs, null);
  }

  function evaluate(inputs) {
    const [nx, ny, nz] = inputs.nxyz;
    const data = new Float32Array(nx * ny * nz);
    visitShells(inputs, data);
    return data;
  }

  global.VibeMolMoldenGrid = Object.freeze({
    buildAxisTables, countShellFunctions, accumulateShell, estimateWork, evaluate,
  });
})(typeof window !== 'undefined' ? window : globalThis);

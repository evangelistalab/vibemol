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

  function accumulateBox(data, nxyz, axes, prepared) {
    const [xAxis, yAxis, zAxis] = axes;
    const { shellLabel, sphericalD, sphericalF, sphericalG, coeffs, primitiveMeta, ranges } = prepared;
    const [[i0, i1], [j0, j1], [k0, k1]] = ranges;
    const [nx, ny, nz] = nxyz;
    const exByPrimitiveX = [];
    const exByPrimitiveY = [];
    const exByPrimitiveZ = [];
    for (const { exponent } of primitiveMeta) {
      const exX = new Float64Array(nx);
      const exY = new Float64Array(ny);
      const exZ = new Float64Array(nz);
      for (let i = 0; i < nx; i++) exX[i] = Math.exp(-exponent * xAxis.sq[i]);
      for (let j = 0; j < ny; j++) exY[j] = Math.exp(-exponent * yAxis.sq[j]);
      for (let k = 0; k < nz; k++) exZ[k] = Math.exp(-exponent * zAxis.sq[k]);
      exByPrimitiveX.push(exX);
      exByPrimitiveY.push(exY);
      exByPrimitiveZ.push(exZ);
    }
    const idx = (i, j, k) => (i * ny + j) * nz + k;

    for (let i = i0; i < i1; i++) {
      const x = xAxis.coord[i];
      const xx = x * x;
      for (let j = j0; j < j1; j++) {
        const y = yAxis.coord[j];
        const yy = y * y;
        const xy = x * y;
        for (let k = k0; k < k1; k++) {
          const z = zAxis.coord[k];
          const zz = z * z;
          const xz = x * z;
          const yz = y * z;
          const xyz = xy * z;
          let radial0 = 0;
          let radial1 = 0;
          for (let p = 0; p < primitiveMeta.length; p++) {
            const base = exByPrimitiveX[p][i] * exByPrimitiveY[p][j] * exByPrimitiveZ[p][k];
            radial0 += primitiveMeta[p].coeff0 * base;
            radial1 += primitiveMeta[p].coeff1 * base;
          }
          let value = 0;
          if (shellLabel === 's') {
            value = coeffs[0] * radial0;
          } else if (shellLabel === 'p') {
            value = radial0 * (coeffs[0] * x + coeffs[1] * y + coeffs[2] * z);
          } else if (shellLabel === 'sp') {
            value = coeffs[0] * radial0 + radial1 * (coeffs[1] * x + coeffs[2] * y + coeffs[3] * z);
          } else if (shellLabel === 'd') {
            if (sphericalD) {
              value = radial0 * (
                coeffs[0] * (2 * zz - xx - yy) +
                coeffs[1] * xz +
                coeffs[2] * yz +
                coeffs[3] * (xx - yy) +
                coeffs[4] * xy
              );
            } else {
              value = radial0 * (
                coeffs[0] * xx +
                coeffs[1] * yy +
                coeffs[2] * zz +
                coeffs[3] * xy +
                coeffs[4] * xz +
                coeffs[5] * yz
              );
            }
          } else if (shellLabel === 'f') {
            if (sphericalF) {
              value = radial0 * (
                coeffs[0] * (z * (2 * zz - 3 * xx - 3 * yy)) +
                coeffs[1] * (x * (4 * zz - xx - yy)) +
                coeffs[2] * (y * (4 * zz - xx - yy)) +
                coeffs[3] * (z * (xx - yy)) +
                coeffs[4] * xyz +
                coeffs[5] * (x * (xx - 3 * yy)) +
                coeffs[6] * (y * (3 * xx - yy))
              );
            } else {
              value = radial0 * (
                coeffs[0] * (xx * x) +
                coeffs[1] * (yy * y) +
                coeffs[2] * (zz * z) +
                coeffs[3] * (x * yy) +
                coeffs[4] * (xx * y) +
                coeffs[5] * (xx * z) +
                coeffs[6] * (x * zz) +
                coeffs[7] * (y * zz) +
                coeffs[8] * (yy * z) +
                coeffs[9] * xyz
              );
            }
          } else if (shellLabel === 'g') {
            if (sphericalG) {
              const transverseSq = xx + yy;
              const g2 = 6 * zz - transverseSq;
              value = radial0 * (
                coeffs[0] * (8 * zz * zz - 24 * zz * transverseSq + 3 * transverseSq * transverseSq) +
                coeffs[1] * (xz * (4 * zz - 3 * transverseSq)) +
                coeffs[2] * (yz * (4 * zz - 3 * transverseSq)) +
                coeffs[3] * ((xx - yy) * g2) +
                coeffs[4] * (xy * g2) +
                coeffs[5] * (xz * (xx - 3 * yy)) +
                coeffs[6] * (yz * (3 * xx - yy)) +
                coeffs[7] * (xx * xx - 6 * xx * yy + yy * yy) +
                coeffs[8] * (xy * (xx - yy))
              );
            } else {
              value = radial0 * (
                coeffs[0] * (xx * xx) +
                coeffs[1] * (yy * yy) +
                coeffs[2] * (zz * zz) +
                coeffs[3] * (xx * xy) +
                coeffs[4] * (xx * xz) +
                coeffs[5] * (yy * xy) +
                coeffs[6] * (yy * yz) +
                coeffs[7] * (zz * xz) +
                coeffs[8] * (zz * yz) +
                coeffs[9] * (xx * yy) +
                coeffs[10] * (xx * zz) +
                coeffs[11] * (yy * zz) +
                coeffs[12] * (x * xyz) +
                coeffs[13] * (y * xyz) +
                coeffs[14] * (z * xyz)
              );
            }
          }
          data[idx(i, j, k)] += value;
        }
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

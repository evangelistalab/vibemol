(function (global) {
  'use strict';

  // Error-free partials and final half-even rounding follow CPython math.fsum.
  function fsum(values) {
    const partials = [];
    let special = 0;
    let infinities = 0;
    for (const value of values) {
      if (!Number.isFinite(value)) {
        if (Math.abs(value) === Infinity) infinities += value;
        special += value;
        partials.length = 0;
        continue;
      }
      let high = value;
      let retained = 0;
      for (let i = 0; i < partials.length; i++) {
        let low = partials[i];
        if (Math.abs(high) < Math.abs(low)) [high, low] = [low, high];
        const sum = high + low;
        if (!Number.isFinite(sum)) throw new RangeError('Intermediate overflow in fsum.');
        const remainder = low - (sum - high);
        if (remainder !== 0) partials[retained++] = remainder;
        high = sum;
      }
      partials.length = retained;
      if (high !== 0) partials.push(high);
    }
    if (Number.isNaN(infinities)) throw new RangeError('Both infinity signs in fsum.');
    if (special !== 0) return special;

    let high = partials.pop() ?? 0;
    while (partials.length) {
      const low = partials.pop();
      const sum = high + low;
      const remainder = low - (sum - high);
      high = sum;
      if (remainder === 0) continue;
      // A further partial of the same sign breaks a half-even tie.
      if (partials.length && Math.sign(remainder) === Math.sign(partials.at(-1))) {
        const doubled = 2 * remainder;
        const rounded = high + doubled;
        if (rounded - high === doubled) high = rounded;
      }
      break;
    }
    return high;
  }

  /*
   * Coefficients from fdlibm s_erf.c (https://netlib.org/fdlibm/s_erf.c).
   * Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.
   *
   * Developed at SunSoft, a Sun Microsystems, Inc. business.
   * Permission to use, copy, modify, and distribute this
   * software is freely granted, provided that this notice
   * is preserved.
   */
  const erfSmall = [
    [0.12837916709551256, -0.3250421072470015, -0.02848174957559851, -0.005770270296489442, -0.000023763016656650163],
    [1, 0.39791722395915535, 0.0650222499887673, 0.005081306281875766, 0.00013249473800432164, -0.000003960228278775368],
  ];
  const erfNearOne = [
    [-0.0023621185607526594, 0.41485611868374833, -0.3722078760357013, 0.31834661990116175,
      -0.11089469428239668, 0.035478304325618236, -0.002166375594868791],
    [1, 0.10642088040084423, 0.540397917702171, 0.07182865441419627, 0.12617121980876164,
      0.01363708391202905, 0.011984499846799107],
  ];
  const erfTail = [
    [
      [-0.009864944034847148, -0.6938585727071818, -10.558626225323291, -62.375332450326006,
        -162.39666946257347, -184.60509290671104, -81.2874355063066, -9.814329344169145],
      [1, 19.651271667439257, 137.65775414351904, 434.56587747522923, 645.3872717332679,
        429.00814002756783, 108.63500554177944, 6.570249770319282, -0.0604244152148581],
    ],
    [
      [-0.0098649429247001, -0.799283237680523, -17.75795491775475, -160.63638485582192,
        -637.5664433683896, -1025.0951316110772, -483.5191916086514],
      [1, 30.33806074348246, 325.7925129965739, 1536.729586084437, 3199.8582195085955,
        2553.0504064331644, 474.52854120695537, -22.44095244658582],
    ],
  ];

  function polynomial(coefficients, x) {
    return coefficients.reduceRight((sum, coefficient) => coefficient + x * sum, 0);
  }

  function rational([numerator, denominator], x) {
    return polynomial(numerator, x) / polynomial(denominator, x);
  }

  function erf(value) {
    if (Number.isNaN(value)) return NaN;
    const x = Math.abs(value);
    if (x < 2 ** -1015) return (8 * value + 1.0270333367641007 * value) / 8;
    if (x < 0.84375) return value + value * rational(erfSmall, x * x);
    if (x < 1.25) return Math.sign(value) * (0.8450629115104675 + rational(erfNearOne, x - 1));
    if (x >= 6) return Math.sign(value);
    const correction = rational(erfTail[x < 1 / 0.35 ? 0 : 1], 1 / (x * x));
    const coarse = Math.fround(x);
    const tail = Math.exp(-coarse * coarse - 0.5625)
      * Math.exp((coarse - x) * (coarse + x) + correction) / x;
    return Math.sign(value) * (1 - tail);
  }

  function dot(left, right) {
    let sum = 0;
    for (let i = 0; i < left.length; i++) sum += left[i] * right[i];
    return sum;
  }

  function cross(left, right) {
    return [
      left[1] * right[2] - left[2] * right[1],
      left[2] * right[0] - left[0] * right[2],
      left[0] * right[1] - left[1] * right[0],
    ];
  }

  function rotateColumns(left, right, tolerance) {
    const a = dot(left, left);
    const b = dot(right, right);
    const overlap = dot(left, right);
    if (Math.abs(overlap) <= tolerance * Math.sqrt(a) * Math.sqrt(b)) return false;
    const order = (b - a) / (2 * overlap);
    const tangent = (order < 0 ? -1 : 1) / (Math.abs(order) + Math.hypot(1, order));
    const cosine = 1 / Math.hypot(1, tangent);
    const sine = tangent * cosine;
    for (let i = 0; i < left.length; i++) {
      const x = left[i];
      const y = right[i];
      left[i] = cosine * x - sine * y;
      right[i] = sine * x + cosine * y;
    }
    return true;
  }

  // One-sided Jacobi computes the left singular vectors directly. Forming the
  // Gram matrix first would square the small singular values at the rank cut.
  function rigidMotionBasis(positions, masses) {
    const largestPosition = positions.reduce((largest, point) => Math.max(largest, ...point.map(Math.abs)), 0);
    const largestMass = masses.reduce((largest, mass) => Math.max(largest, mass), 0);
    // Use a common scale for all six columns so the rank cutoff is unchanged.
    const scale = Math.max(largestPosition, largestMass) > 2 ** 250;
    const positionScale = scale ? Math.max(1, largestPosition) : 1;
    const geometry = scale ? positions.map(point => point.map(value => value / positionScale)) : positions;
    const centerMasses = scale ? masses.map(mass => mass / largestMass) : masses;
    const totalMass = fsum(centerMasses);
    const center = [0, 1, 2].map(axis => fsum(geometry.map((point, i) => point[axis] * centerMasses[i])) / totalMass);
    const centered = geometry.map(point => point.map((coordinate, axis) => coordinate - center[axis]));
    const axes = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
    const massScale = scale ? Math.sqrt(largestMass) : 1;
    const weights = masses.map(mass => Math.sqrt(mass) / massScale);
    const columns = [
      ...axes.map(axis => weights.flatMap(weight => axis.map(component => component * weight / positionScale))),
      ...axes.map(axis => centered.flatMap((point, i) => cross(axis, point).map(component => component * weights[i]))),
    ];
    const cut = Number.EPSILON * 4;
    for (let sweep = 0; sweep < 40; sweep++) {
      let changed = false;
      for (let i = 0; i < columns.length - 1; i++) {
        for (let j = i + 1; j < columns.length; j++) {
          changed = rotateColumns(columns[i], columns[j], cut) || changed;
        }
      }
      if (!changed) break;
    }
    const singular = columns.map(column => Math.sqrt(dot(column, column)));
    if (!singular.every(Number.isFinite)) return undefined;
    const threshold = Math.max(...singular) * 1e-8;
    const basis = [];
    for (let i = 0; i < columns.length; i++) {
      if (singular[i] > threshold) basis.push(columns[i].map(value => value / singular[i]));
    }
    return basis;
  }

  function decodeBase64(data) {
    if (data.length % 4 !== 0 || /[^A-Za-z0-9+/=]/.test(data) || !/^[^=]*={0,2}$/.test(data)) {
      throw new RangeError('Expected base64 data.');
    }
    const raw = global.atob(data);
    return Uint8Array.from(raw, character => character.charCodeAt(0));
  }

  function fnv1a(bytes) {
    let value = 2166136261;
    for (const byte of bytes) value = Math.imul(value ^ byte, 16777619);
    return (value >>> 0).toString(16).padStart(8, '0');
  }

  function readFloat64(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const values = [];
    for (let offset = 0; offset < bytes.byteLength; offset += 8) {
      values.push(view.getFloat64(offset, true));
    }
    return values;
  }

  global.VibeMolResultsNumerics = Object.freeze({
    fsum, erf, dot, cross, rigidMotionBasis, decodeBase64, fnv1a, readFloat64,
  });
})(typeof window !== 'undefined' ? window : globalThis);

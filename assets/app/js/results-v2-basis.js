(function (global) {
  'use strict';

  function shellWidth(l, pure) {
    return pure ? 2 * l + 1 : ((l + 1) * (l + 2)) / 2;
  }

  const powersByMomentum = new Map();

  function cartesianPowers(l) {
    if (!powersByMomentum.has(l)) {
      const powers = [];
      for (let a = l; a >= 0; a--) {
        for (let b = l - a; b >= 0; b--) powers.push([a, b, l - a - b]);
      }
      powersByMomentum.set(l, powers);
    }
    return powersByMomentum.get(l);
  }

  function labels(l, pure) {
    if (!pure) {
      return cartesianPowers(l).map(([a, b, c]) => 'x'.repeat(a) + 'y'.repeat(b) + 'z'.repeat(c) || '1');
    }
    return [
      ...Array.from({ length: l }, (_, i) => 's' + (l - i)),
      ...Array.from({ length: l + 1 }, (_, i) => 'c' + i),
    ];
  }

  function validateOrders(orders, path, report, pure) {
    if (orders === null || typeof orders !== 'object' || Array.isArray(orders)) {
      report.emit('invalid-type', path, 'Expected an object.');
      return;
    }
    for (const [key, signed] of Object.entries(orders)) {
      const at = path.concat(key);
      if (!/^(0|[1-9][0-9]*)$/.test(key)) {
        report.emit('invalid-conventions', at, 'Expected an angular momentum key.');
        continue;
      }
      const l = Number(key);
      if (!Array.isArray(signed) || signed.length !== shellWidth(l, pure)) {
        report.emit('invalid-conventions', at, 'Label list does not match the angular momentum.');
        continue;
      }
      const available = new Set(labels(l, pure));
      if (signed.some(name => typeof name !== 'string' || !available.delete(name.replace(/^-/, '')))) {
        report.emit('invalid-conventions', at, 'Expected a signed permutation of the canonical labels.');
      }
    }
  }

  function oddFactorial(n) {
    let value = 1;
    for (let k = 1; k < 2 * n; k += 2) value *= k;
    return value;
  }

  function denominator(powers) {
    return powers.reduce((value, power) => value * oddFactorial(power), 1);
  }

  class AOConvention {
    constructor(shells, conventions = {}) {
      this.indices = [];
      this.factors = [];
      for (const { l, pure } of shells) {
        const canonical = labels(l, pure);
        const indexByLabel = new Map(canonical.map((label, index) => [label, index]));
        const orderKey = pure ? 'pureOrder' : 'cartesianOrder';
        const order = conventions[orderKey]?.[String(l)] ?? canonical;
        const scales = !pure && conventions.cartesianNormalization === 'axial'
          ? cartesianPowers(l).map(powers => Math.sqrt(denominator(powers) / oddFactorial(l)))
          : canonical.map(() => 1);
        const offset = this.indices.length;
        for (const signed of order) {
          const index = indexByLabel.get(signed.replace(/^-/, ''));
          this.indices.push(offset + index);
          this.factors.push(signed.startsWith('-') ? -scales[index] : scales[index]);
        }
      }
    }

    coefficients(rows) {
      const size = this.indices.length;
      return rows.map(row => {
        const canonical = row.slice();
        if (size === 0) return canonical;
        for (let block = 0; block < row.length; block += size) {
          for (let i = 0; i < size; i++) {
            canonical[block + this.indices[i]] = row[block + i] * this.factors[i];
          }
        }
        return canonical;
      });
    }
  }

  function normalizedContraction(l, exponents, coefficients) {
    let scale = 0;
    for (const coefficient of coefficients) scale = Math.max(scale, Math.abs(coefficient));
    if (scale === 0) throw new RangeError('A contracted shell must have nonzero norm.');

    const scaled = coefficients.map(value => value / scale);
    const terms = [];
    for (let i = 0; i < exponents.length; i++) {
      const alpha = exponents[i];
      terms.push(scaled[i] * scaled[i]);
      for (let j = 0; j < i; j++) {
        const beta = exponents[j];
        const fraction = Math.min(alpha, beta) / Math.max(alpha, beta);
        const decay = ((2 * Math.sqrt(fraction)) / (1 + fraction)) ** (l + 1.5);
        terms.push(2 * scaled[i] * scaled[j] * decay);
      }
    }
    const normSquared = global.VibeMolResultsNumerics.fsum(terms);
    if (normSquared <= 0) throw new RangeError('A contracted shell must have nonzero norm.');
    const norm = Math.sqrt(normSquared);
    if (Math.abs(scale * norm - 1) <= 1e-10) return coefficients.slice();
    return scaled.map(value => value / norm);
  }

  function prepareShell(record, positions) {
    const { l, pure, exponents } = record;
    const coefficients = normalizedContraction(l, exponents, record.coefficients);
    const radialWeights = coefficients.map((coefficient, i) => {
      const alpha = exponents[i];
      return coefficient * ((2 * alpha) / Math.PI) ** 0.75 * (4 * alpha) ** (l / 2);
    });
    return { center: positions[record.atom], l, pure, exponents, coefficients, radialWeights };
  }

  function factorial(n) {
    let result = 1;
    for (let i = 2; i <= n; i++) result *= i;
    return result;
  }

  function choose(n, k) {
    return factorial(n) / (factorial(k) * factorial(n - k));
  }

  function solidPolynomial(l, m, sine, indexByPower) {
    // The derivative of P_l is homogenized by r^(2j). Combining it with the
    // real or imaginary part of (x + iy)^m cancels the Condon–Shortley phase.
    const terms = new Map();
    for (let j = 0; j <= Math.floor((l - m) / 2); j++) {
      const n = l - 2 * j;
      const legendre = (-1) ** j * choose(l, j) * choose(2 * l - 2 * j, l);
      const derivative = legendre * (factorial(n) / factorial(n - m));
      for (const [a, b, c] of cartesianPowers(j)) {
        const radial = choose(j, a) * choose(j - a, b);
        for (let k = Number(sine); k <= m; k += 2) {
          const phase = (-1) ** Math.floor(k / 2);
          const powers = [2 * a + m - k, 2 * b + k, 2 * c + n - m];
          const index = indexByPower.get(powers.join(','));
          const coefficient = derivative * radial * choose(m, k) * phase;
          terms.set(index, (terms.get(index) ?? 0) + coefficient);
        }
      }
    }
    const scale = Math.sqrt(((m === 0 ? 1 : 2) * factorial(l - m)) / factorial(l + m))
      / (2 ** l * Math.sqrt(oddFactorial(l)));
    return Array.from(terms, ([index, coefficient]) => [index, coefficient * scale]);
  }

  const angularByMomentum = new Map();

  function angularPolynomials(l, pure) {
    const key = 2 * l + Number(pure);
    if (!angularByMomentum.has(key)) {
      const powers = cartesianPowers(l);
      const indices = new Map(powers.map((triple, index) => [triple.join(','), index]));
      const polynomials = pure
        ? [
          ...Array.from({ length: l }, (_, i) => solidPolynomial(l, l - i, true, indices)),
          ...Array.from({ length: l + 1 }, (_, i) => solidPolynomial(l, i, false, indices)),
        ]
        : powers.map((triple, i) => [[i, 1 / Math.sqrt(denominator(triple))]]);
      angularByMomentum.set(key, polynomials);
    }
    return angularByMomentum.get(key);
  }

  function evaluateShell(shell, point) {
    const [x, y, z] = point.map((value, i) => value - shell.center[i]);
    const squaredRadius = x * x + y * y + z * z;
    const radial = shell.radialWeights.reduce((sum, weight, i) => sum
      + weight * Math.exp(-squaredRadius * shell.exponents[i]), 0);
    const angular = angularPolynomials(shell.l, shell.pure);
    if (radial === 0) return Array(angular.length).fill(0);
    const monomials = cartesianPowers(shell.l).map(([a, b, c]) => x ** a * y ** b * z ** c);
    return angular.map(polynomial => radial
      * polynomial.reduce((sum, [index, coefficient]) => sum + coefficient * monomials[index], 0));
  }

  function evaluateBasis(shells, points) {
    return points.map(point => shells.flatMap(shell => evaluateShell(shell, point)));
  }

  global.VibeMolResultsBasis = Object.freeze({ shellWidth, validateOrders, AOConvention, prepareShell, evaluateBasis });
})(typeof window !== 'undefined' ? window : globalThis);

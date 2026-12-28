(function (global) {
  'use strict';
  const clone = value => JSON.parse(JSON.stringify(value));
  const object = value => value && typeof value === 'object' && !Array.isArray(value);
  const finite = (value, min, max) => typeof value === 'number' && Number.isFinite(value) && value >= min && value <= max;
  const hex = value => typeof value === 'string' && /^#[\da-f]{6}$/i.test(value);
  const MATERIAL_LIMITS = Object.freeze({ roughness: [0, 1], metalness: [0, 1], clearcoat: [0, 1],
    clearcoatRoughness: [0, 1], reflectivity: [0, 1], specularIntensity: [0, 2], shininess: [0, 250],
    emissiveIntensity: [0, 2], emissiveScale: [0, 1], emissiveMix: [0, 1], envMapIntensity: [0, 2], iridescence: [0, 1] });
  const MATERIAL_DEFAULT = Object.freeze({ model: 'physical', roughness: 0.45, metalness: 0, clearcoat: 0,
    clearcoatRoughness: 0.1, reflectivity: 0.5, specularIntensity: 1, shininess: 30,
    specularColor: '#ffffff', tint: '#ffffff', emissiveColor: '#ffffff', emissiveUsesColor: true,
    emissiveIntensity: 0, emissiveScale: 1, emissiveMix: 0, envMapIntensity: 0, iridescence: 0,
    vertexEmissiveColor: null, vertexEmissiveIntensity: null,
    toonSteps: [12, 64, 142, 255], iridescenceThicknessRange: [180, 420], byElement: {} });
  // Glass is an extra part of a physical material. Other materials keep their exact
  // saved form, and an older VibeMol that ignores it draws the physical one.
  const GLASS_LIMITS = Object.freeze({ softness: [0.05, 2], strength: [0, 2], gloss: [0, 2], ring: [-1, 1], depthFade: [0, 1] });
  const GLASS_DEFAULT = Object.freeze({ softness: 0.26, strength: 0.52, gloss: 0.4, ring: -0.5, depthFade: 0 });
  const material = patch => ({ ...clone(MATERIAL_DEFAULT), ...clone(patch || {}) });
  function validateGlass(value) {
    if (!object(value)) throw new Error('Invalid Glass settings.');
    const out = { ...GLASS_DEFAULT, ...value };
    for (const [key, [min, max]] of Object.entries(GLASS_LIMITS)) if (!finite(out[key], min, max)) throw new Error(`Invalid Glass ${key}.`);
    return Object.fromEntries(Object.keys(GLASS_DEFAULT).map(key => [key, out[key]]));
  }
  function validateMaterial(value) {
    if (!object(value) || !['physical', 'phong', 'toon'].includes(value.model)) throw new Error('Invalid material model.');
    const out = material(value);
    for (const [key, [min, max]] of Object.entries(MATERIAL_LIMITS)) if (!finite(out[key], min, max)) throw new Error(`Invalid material ${key}.`);
    for (const key of ['specularColor', 'tint', 'emissiveColor']) if (!hex(out[key])) throw new Error(`Invalid material ${key}.`);
    if (out.vertexEmissiveColor !== null && !hex(out.vertexEmissiveColor)) throw new Error('Invalid vertex emission color.');
    if (out.vertexEmissiveIntensity !== null && !finite(out.vertexEmissiveIntensity, 0, 2)) throw new Error('Invalid vertex emission intensity.');
    if (typeof out.emissiveUsesColor !== 'boolean' || !Array.isArray(out.toonSteps) || out.toonSteps.length < 2 || out.toonSteps.length > 8
      || !out.toonSteps.every(v => Number.isInteger(v) && v >= 0 && v <= 255)) throw new Error('Invalid material shading.');
    if (!Array.isArray(out.iridescenceThicknessRange) || out.iridescenceThicknessRange.length !== 2
      || !out.iridescenceThicknessRange.every(v => finite(v, 0, 1000)) || out.iridescenceThicknessRange[0] > out.iridescenceThicknessRange[1]) throw new Error('Invalid pearlescence thickness.');
    if (!object(out.byElement) || Object.keys(out.byElement).length > 119) throw new Error('Invalid material element overrides.');
    for (const [z, patch] of Object.entries(out.byElement)) {
      if (!/^(0|[1-9]\d{0,2})$/.test(z) || +z > 118 || !object(patch) || 'byElement' in patch) throw new Error('Invalid material element override.');
      validateMaterial({ ...out, ...patch, byElement: {} });
    }
    out.byElement = {};
    const valid = Object.fromEntries(Object.keys(MATERIAL_DEFAULT).map(key => [key, clone(out[key])]));
    return out.glass == null ? valid : { ...valid, glass: validateGlass(out.glass) };
  }
  const SURFACE_PRESETS = Object.freeze({
    emissive: { roughness: 1, clearcoat: 1, emissiveIntensity: 0.8 },
    // Retained for saved-look compatibility; the shared Material menu offers Gel.
    glossy: { roughness: 0.045, metalness: 0.03, clearcoat: 1, clearcoatRoughness: 0.015, reflectivity: 0.85 },
    matte: { roughness: 0.85, reflectivity: 0.3, envMapIntensity: 0.4 },
    satin: { roughness: 0.45, envMapIntensity: 0.8 },
    enamel: { roughness: 0.28, clearcoat: 0.45, clearcoatRoughness: 0.12, emissiveIntensity: 0.12 },
    lacquer: { roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.05, reflectivity: 0.6, envMapIntensity: 1.2 },
    metal: { roughness: 0.2, metalness: 1, reflectivity: 0.8, envMapIntensity: 1.2 },
    gel: { roughness: 0.15, clearcoat: 1, clearcoatRoughness: 0.02, emissiveIntensity: 0.15, envMapIntensity: 1.5 },
    ceramic: { roughness: 0.35, clearcoat: 0.8, emissiveIntensity: 0.2, envMapIntensity: 0.65 },
  });
  const surfacePreset = key => material({ ...(SURFACE_PRESETS[key] || SURFACE_PRESETS.emissive), vertexEmissiveColor: '#000000' });
  const BASIC_GEOMETRY = Object.freeze({ connector: 'cylinder', atomScaleMain: 1, atomScaleTransitionMetal: 1,
    sphereWidthSegments: 36, sphereHeightSegments: 24, bondRadius: 0.099, bondRadialSegments: 16,
    bondHeightSegments: 2, kitCollarRadius: 0.114, curvedMultipleBonds: false, atomRadii: {} });
  const BASIC_LIGHTING = Object.freeze({ hemiColor: '#ffffff', hemiGroundColor: '#081018', hemiIntensity: 2,
    dirColor: '#ffffff', dirIntensity: 1, dirPos: [1, 1, 1], ambColor: '#999999', ambIntensity: 0.65,
    rimColor: '#9fb8ff', rimIntensity: 0, rimPos: [-1.4, 1, -0.8], exposure: 1, toneMapping: 'linear', followTheme: true });
  function legacy(name = 'basic') {
    const state = { version: 3, geometry: clone(BASIC_GEOMETRY), lighting: clone(BASIC_LIGHTING),
      coloring: { palette: 'basic', elementBonds: true, bondColor: '#eaecf0' },
      effects: { outlineWidth: 0, atomOutlineFraction: 0, bondOutlineFraction: 0, highlights: false },
      // The approved Luminous recipe is shared by atoms, bonds, and surfaces.
      material: material({ roughness: 0.72, metalness: 0.04, clearcoat: 1, clearcoatRoughness: 0.1,
        reflectivity: 0.62, emissiveIntensity: 0.36 }),
      surfaceMaterial: null };
    if (name === 'toon' || name === 'fancy') {
      Object.assign(state.geometry, { atomScaleMain: 1.16, atomScaleTransitionMetal: 1.22, bondRadius: 0.095, bondRadialSegments: 20, bondHeightSegments: 1 });
      Object.assign(state.lighting, { hemiColor: '#f8fbff', hemiGroundColor: '#0f1826', hemiIntensity: 1.28,
        dirIntensity: 2.25, dirPos: [1.25, 1.2, 1.1], ambColor: '#9aa6ba', ambIntensity: 0.16, rimIntensity: 1.18 });
      state.coloring = { palette: 'toon', elementBonds: true, bondColor: '#d9e2ee' };
      state.effects = { outlineWidth: 0, atomOutlineFraction: 0.08, bondOutlineFraction: 0.18, highlights: true };
      state.material = material({ model: 'toon', emissiveScale: 0.26, emissiveMix: 0.06, emissiveIntensity: 0.56 });
      state.surfaceMaterial = null;
    } else if (name === 'kit' || name === 'studio') {
      Object.assign(state.geometry, { connector: 'kit', atomScaleMain: 1.08, atomScaleTransitionMetal: 1.14,
        bondRadius: 0.068, bondRadialSegments: 20, bondHeightSegments: 1, curvedMultipleBonds: true });
      Object.assign(state.lighting, { hemiColor: '#fafcff', hemiGroundColor: '#515965', hemiIntensity: 1.35,
        dirIntensity: 2.1, dirPos: [1.35, 1.28, 1.18], ambColor: '#9ea7b2', ambIntensity: 0.18, rimColor: '#dfe7f2', rimIntensity: 0.75 });
      state.coloring = { palette: 'kit', elementBonds: false, bondColor: '#e7ebf2' };
      state.material = material({ model: 'phong', shininess: 145, emissiveScale: 0.02, emissiveIntensity: 0.06 });
      state.surfaceMaterial = null;
    }
    return state;
  }
  function normalize(value) {
    if (!object(value) || ![2, 3].includes(value.version)) throw new Error('Unsupported appearance version.');
    const out = clone(value), g = out.geometry, l = out.lighting, e = out.effects, c = out.coloring;
    if (out.version === 2) {
      if (!object(out.materials) || typeof out.materials.bondsLinked !== 'boolean') throw new Error('Invalid material slots.');
      for (const target of ['atoms', 'bonds', 'surfaces']) validateMaterial(out.materials[target]);
      out.material = out.materials.atoms; delete out.materials; out.version = 3;
      out.surfaceMaterial = null;
    }
    if (!object(g) || !['cylinder', 'kit'].includes(g.connector) || typeof g.curvedMultipleBonds !== 'boolean') throw new Error('Invalid display geometry.');
    for (const key of ['atomScaleMain', 'atomScaleTransitionMetal']) if (!finite(g[key], 0.1, 3)) throw new Error('Invalid atom scale.');
    for (const key of ['bondRadius', 'kitCollarRadius']) if (!finite(g[key], 0.01, 0.4)) throw new Error('Invalid bond radius.');
    for (const key of ['sphereWidthSegments', 'sphereHeightSegments', 'bondRadialSegments', 'bondHeightSegments']) if (!Number.isInteger(g[key]) || !finite(g[key], 1, 128)) throw new Error('Invalid geometry resolution.');
    g.atomRadii ??= {};
    if (!object(g.atomRadii) || !Object.entries(g.atomRadii).every(([z, radius]) => /^(0|[1-9]\d{0,2})$/.test(z) && +z <= 118 && finite(radius, 0.05, 2))) throw new Error('Invalid atom display radii.');
    if (!object(l) || !Array.isArray(l.dirPos) || l.dirPos.length !== 3 || !l.dirPos.every(v => finite(v, -10, 10))
      || Math.hypot(...l.dirPos) < 0.01 || typeof l.followTheme !== 'boolean') throw new Error('Invalid lighting direction.');
    for (const key of ['hemiColor', 'hemiGroundColor', 'dirColor', 'ambColor', 'rimColor']) if (!hex(l[key])) throw new Error('Invalid light color.');
    for (const key of ['hemiIntensity', 'dirIntensity', 'ambIntensity', 'rimIntensity']) if (!finite(l[key], 0, 6)) throw new Error('Invalid light intensity.');
    if (!finite(l.exposure, 0.4, 2)) throw new Error('Invalid exposure.');
    l.rimPos ??= clone(BASIC_LIGHTING.rimPos); l.toneMapping ??= 'linear';
    if (!['linear','aces','none'].includes(l.toneMapping)) throw new Error('Invalid tone mapping.');
    if (!Array.isArray(l.rimPos) || l.rimPos.length !== 3 || !l.rimPos.every(v => finite(v, -10, 10)) || Math.hypot(...l.rimPos) < 0.01) throw new Error('Invalid rim light direction.');
    if (!object(e) || !finite(e.outlineWidth, 0, 0.04) || !finite(e.atomOutlineFraction, 0, 0.2)
      || !finite(e.bondOutlineFraction, 0, 0.3) || typeof e.highlights !== 'boolean') throw new Error('Invalid contour settings.');
    if (!object(c) || !['basic', 'toon', 'kit'].includes(c.palette) || typeof c.elementBonds !== 'boolean' || !hex(c.bondColor)) throw new Error('Invalid coloring settings.');
    out.material = validateMaterial(out.material);
    // Preserve explicit surface finishes in older saved looks. New presets use
    // a shared material, but loading a saved descriptor never replaces its values.
    out.surfaceMaterial = out.surfaceMaterial == null ? null : validateMaterial(out.surfaceMaterial);
    return out;
  }
  function fromLegacy(settings) {
    const out = legacy(settings['molecule.style']);
    const finish = settings['molecule.material.finish'];
    if (finish && finish !== 'inherit') {
      const polish = settings['molecule.material.polish'] ?? 0.5;
      const recipe = material({ model: finish, shininess: 2 + polish * 35, specularColor: '#777777', roughness: 0.92 - polish * 0.85,
        metalness: settings['molecule.material.metalness'] ?? 0, clearcoat: settings['molecule.material.clearcoat'] ?? 0.3,
        clearcoatRoughness: 0.15, envMapIntensity: settings['molecule.material.environment'] ?? 0,
        iridescence: settings['molecule.material.iridescence'] ?? 0 });
      out.material = recipe;
      out.surfaceMaterial = null;
      out.coloring.elementBonds = settings['molecule.material.elementBonds'] !== false;
      out.coloring.bondColor = out.coloring.elementBonds ? '#ffffff' : settings['molecule.material.bondColor'] || '#9b9b9b';
    }
    if (settings['molecule.material.outline'] > 0) Object.assign(out.effects, { outlineWidth: settings['molecule.material.outline'], atomOutlineFraction: 0, bondOutlineFraction: 0 });
    if (settings['lighting.custom']) Object.assign(out.lighting, { hemiColor: '#ffffff', hemiGroundColor: '#383e47',
      dirColor: '#ffffff', ambColor: '#ffffff', rimColor: '#ffffff', followTheme: false,
      hemiIntensity: settings['lighting.fill'] ?? 2, dirIntensity: settings['lighting.key'] ?? 1,
      ambIntensity: settings['lighting.ambient'] ?? 0.65, rimIntensity: settings['lighting.rim'] ?? 0 });
    if ('surface.materialPreset' in settings && (!finish || finish === 'inherit')) {
      out.material = surfacePreset(settings['surface.materialPreset']);
      out.surfaceMaterial = null;
    }
    return normalize(out);
  }
  const resolvedMaterial = (state, target) => target === 'surfaces' && state.surfaceMaterial ? state.surfaceMaterial : state.material;
  function patchMaterial(value, patch) {
    // Another model replaces Glass. A partial Glass patch keeps its other settings.
    const glass = patch.glass ? { ...value.glass, ...patch.glass } : 'model' in patch ? null : value.glass;
    const next = validateMaterial({ ...value, ...patch, glass });
    if (['emissiveIntensity','emissiveColor','emissiveUsesColor','emissiveScale','emissiveMix'].some(key => key in patch)) {
      next.vertexEmissiveColor = null; next.vertexEmissiveIntensity = null;
    }
    return next;
  }
  // The editor and factory share the shader's parameter contract. Optional
  // channels keep their strength editable at zero; dependent controls only
  // appear after that channel is enabled.
  const physicalParameters = Object.freeze(['roughness', 'metalness', 'clearcoat', 'clearcoatRoughness',
    'reflectivity', 'specularIntensity', 'specularColor', 'envMapIntensity', 'iridescence', 'iridescenceThicknessRange']);
  function materialParameters(value) {
    const d = validateMaterial(value);
    // Glass ignores the light rig, so only its own settings and the tint apply.
    if (d.glass) return Object.freeze({ supported: ['tint', 'glass'], active: ['tint', 'glass'] });
    const supported = new Set(['tint', 'emissiveIntensity', 'emissiveUsesColor', 'emissiveColor', 'emissiveScale', 'emissiveMix']);
    if (d.model === 'physical') for (const key of physicalParameters) supported.add(key);
    // Phong has no environment map in this renderer; envMapIntensity is a
    // Physical shader parameter. Retain old values only for round-tripping.
    if (d.model === 'phong') for (const key of ['shininess', 'specularColor']) supported.add(key);
    if (d.model === 'toon') supported.add('toonSteps');
    const active = new Set(supported);
    if (!d.clearcoat) active.delete('clearcoatRoughness');
    if (!d.iridescence) active.delete('iridescenceThicknessRange');
    if (!d.emissiveIntensity) for (const key of ['emissiveUsesColor', 'emissiveColor', 'emissiveScale', 'emissiveMix']) active.delete(key);
    if (!d.emissiveUsesColor) { active.delete('emissiveScale'); active.delete('emissiveMix'); }
    if (d.emissiveMix === 1) active.delete('emissiveScale');
    if (d.emissiveUsesColor && !d.emissiveMix) active.delete('emissiveColor');
    if (d.model === 'physical' && d.metalness === 1) for (const key of ['reflectivity', 'specularIntensity', 'specularColor']) active.delete(key);
    return Object.freeze({ supported: [...supported], active: [...active] });
  }
  function materialEqual(left, right) {
    if (left == null || right == null) return left == null && right == null;
    const a = validateMaterial(left), b = validateMaterial(right);
    if (a.model !== b.model || !a.glass !== !b.glass) return false;
    const same = (x, y) => typeof x === 'number' ? typeof y === 'number' && Math.abs(x - y) < 1e-8
      : Array.isArray(x) ? Array.isArray(y) && x.length === y.length && x.every((v, i) => same(v, y[i]))
      : typeof x === 'string' ? typeof y === 'string' && x.toLowerCase() === y.toLowerCase() : x === y;
    if (a.glass) return same(a.tint, b.tint) && Object.keys(GLASS_DEFAULT).every(key => same(a.glass[key], b.glass[key]));
    const keys = new Set([...materialParameters(a).active, ...materialParameters(b).active]);
    for (const key of keys) if (!key.startsWith('emissive') && !same(a[key], b[key])) return false;
    // Compare fill separately for uniform and vertex-colored geometry. Legacy
    // overrides can still affect surfaces/bonds and must not match a shared
    // recipe accidentally. Dormant fill settings do not change a recipe.
    const fill = (d, vertex) => {
      const intensity = vertex ? d.vertexEmissiveIntensity ?? d.emissiveIntensity : d.emissiveIntensity;
      if (!intensity) return [];
      const fixed = vertex && d.vertexEmissiveColor != null ? d.vertexEmissiveColor
        : !d.emissiveUsesColor || d.emissiveMix === 1 ? d.emissiveColor : null;
      if (fixed != null) return fixed.toLowerCase() === '#000000' ? [] : [intensity, fixed];
      if (!d.emissiveScale && !d.emissiveMix) return [];
      return [intensity, d.emissiveScale, d.emissiveMix, d.emissiveMix ? d.emissiveColor : null];
    };
    return same(fill(a, false), fill(b, false)) && same(fill(a, true), fill(b, true));
  }
  // Glass has its own light, so its colours look the same under every light rig.
  // Three lights stay with the camera: x to the right, y up, z to the viewer.
  const GLASS_LIGHTS = [[1, [1, 1, 1.414]], [0.6, [-1.732, -1, 3.464]], [0.5, [1.732, -1, 3.464]]];
  const glassNumber = value => Number(value).toFixed(6);
  const GLASS_LIGHT_CODE = GLASS_LIGHTS.map(([weight, direction]) => {
    const length = Math.hypot(...direction);
    return `c = max(dot(n, vec3(${direction.map(v => glassNumber(v / length)).join(', ')})), 0.0);
      light.x += ${glassNumber(weight)} * pow(c, vmGlass.x);
      light.y += ${glassNumber(weight)} * (vmGlass.w * pow(c, 16.0) + 1.2 * pow(c, 64.0));`;
  }).join('\n      ');

  /**
   * A thin coloured sheet: soft even light, a highlight with a darker ring, and
   * more cover where the sheet is seen at an angle. All of it in display colours, so
   * the exposure and tone mapping of the view do not apply.
   * options.lobe marks an orbital surface; the molecule has half its gloss.
   * options.glassScene holds the uniforms that every Glass material shares: the
   * scene centre with its fade length, and the colour far away.
   */
  function createGlassMaterial(THREE, d, color, options) {
    const mat = new THREE.MeshPhongMaterial({ color, vertexColors: !!options.vertexColors, toneMapped: false });
    const uniforms = { vmGlass: { value: new THREE.Vector4(d.softness, d.strength, d.gloss * (options.lobe ? 1 : 0.5), d.ring) },
      vmGlassDepthFade: { value: d.depthFade },
      vmGlassCentre: { value: new THREE.Vector4() }, vmGlassFar: { value: new THREE.Color(0xffffff) }, ...options.glassScene };
    mat.userData.vmGlass = true;
    mat.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, uniforms);
      shader.fragmentShader = `#define VM_GLASS_COVER
        uniform vec4 vmGlass, vmGlassCentre;
        uniform vec3 vmGlassFar;
        uniform float vmGlassDepthFade;
        vec2 vmGlassLight(vec3 n) {
          vec2 light = vec2(0.0);
          float c;
          ${GLASS_LIGHT_CODE}
          return light;
        }
        vec3 vmToDisplay(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        vec3 vmToLinear(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
      ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
        vec3 vmToViewer = isOrthographic ? vec3(0.0, 0.0, 1.0) : normalize(vViewPosition);
        vec3 vmOutward = dot(normal, vmToViewer) < 0.0 ? -normal : normal;
        vec2 vmLit = vmGlassLight(vmOutward);
        float vmSoft = vmGlass.y * vmLit.x;
        vec3 vmShown = clamp(vmToDisplay(diffuseColor.rgb) * vmSoft + vmGlass.z * vmLit.y, 0.0, 1.0);
        float vmBehind = vViewPosition.z + (viewMatrix * vec4(vmGlassCentre.xyz, 1.0)).z - 0.5;
        vmShown = mix(vmShown, vmToDisplay(vmGlassFar), vmGlassDepthFade * (vmGlassCentre.w > 0.0 ? clamp(vmBehind / vmGlassCentre.w, 0.0, 1.0) : 0.0));
        float vmGlassCover = vmSoft / clamp(dot(vmOutward, vmToViewer), 0.1, 1.0);
        // The transparent passes use the cover themselves. This is for a system without them.
        #ifndef OPAQUE
          diffuseColor.a = clamp(diffuseColor.a * vmGlassCover, 0.0, 1.0);
        #endif
        outgoingLight = vmToLinear(vmShown);
        #include <opaque_fragment>`);
    };
    mat.customProgramCacheKey = () => 'vm-glass-v1';
    return mat;
  }
  function createMaterial(THREE, value, color, gradient, options = {}) {
    const d = value, col = color.clone().multiply(new THREE.Color(d.tint));
    if (d.glass) return createGlassMaterial(THREE, d.glass, col, options);
    const emissive = d.emissiveUsesColor ? col.clone().multiplyScalar(d.emissiveScale) : new THREE.Color(d.emissiveColor);
    if (d.emissiveUsesColor && d.emissiveMix) emissive.lerp(new THREE.Color(d.emissiveColor), d.emissiveMix);
    const common = { color: col, emissive, emissiveIntensity: d.emissiveIntensity, vertexColors: !!options.vertexColors };
    if (options.vertexColors) {
      if (d.vertexEmissiveColor != null) emissive.set(d.vertexEmissiveColor);
      if (d.vertexEmissiveIntensity != null) common.emissiveIntensity = d.vertexEmissiveIntensity;
    }
    let mat;
    if (d.model === 'phong') mat = new THREE.MeshPhongMaterial({ ...common, specular: d.specularColor, shininess: d.shininess });
    else if (d.model === 'toon') mat = new THREE.MeshToonMaterial({ ...common, gradientMap: gradient });
    else mat = new THREE.MeshPhysicalMaterial({ ...common,
      ...Object.fromEntries(physicalParameters.map(key => [key, d[key]])), iridescenceIOR: 1.3 });
    mat.envMapIntensity = d.envMapIntensity;
    if (d.emissiveUsesColor && !(options.vertexColors && d.vertexEmissiveColor != null)) {
      // Three multiplies diffuse light by vertex/instance colors, but not emission.
      // Only the color-derived part of our fill should follow those colors; the
      // fixed-color mix stays fixed. Channel fractions also respect later changes
      // to emissiveIntensity without a per-frame uniform update.
      const derived = col.clone().multiplyScalar(d.emissiveScale * (1 - d.emissiveMix));
      const weight = new THREE.Color().setRGB(...['r','g','b'].map(key =>
        emissive[key] > 0 ? derived[key] / emissive[key] : 0));
      mat.onBeforeCompile = shader => {
        shader.uniforms.vmColorFillWeight = { value: weight };
        shader.fragmentShader = 'uniform vec3 vmColorFillWeight;\n' + shader.fragmentShader;
        shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>',
          `#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
            totalEmissiveRadiance *= mix(vec3(1.0), vColor.rgb, vmColorFillWeight);
          #endif
          #include <emissivemap_fragment>`);
      };
      mat.customProgramCacheKey = () => 'vm-color-fill-v1';
    }
    return mat;
  }
  function cloneMaterial(source) {
    const material = source.clone();
    // Three's Material.copy does not preserve compilation hooks. Transparent
    // WBOIT passes and edit previews need the same color-fill calculation.
    material.onBeforeCompile = source.onBeforeCompile;
    material.customProgramCacheKey = source.customProgramCacheKey;
    return material;
  }
  global.VibeMolAppearanceModel = Object.freeze({ clone, material, validateMaterial, normalize, legacy, fromLegacy,
    surfacePreset, surfacePresets: SURFACE_PRESETS, resolvedMaterial, patchMaterial, createMaterial, cloneMaterial, materialParameters, materialEqual, materialLimits: MATERIAL_LIMITS });
})(window);

(function (global) {
  'use strict';

  // Enough for two overlapping orbitals: each lobe adds a front and a back face.
  // Anything deeper is hidden almost completely by the layers before it.
  const LAYER_COUNT = 8;
  // The two halves of a split view, and the scene before and after a change.
  const MAX_LIVE_VIEWS = 4;

  /**
   * Draw transparent surfaces in true front-to-back order. Each pass keeps, per
   * pixel, the nearest surface behind the previous pass, and blends it under
   * everything in front. Two layer buffers alternate, whatever the layer count.
   * @param {{THREE:*, renderer:*, camera:*}} deps The camera draws full-screen passes.
   */
  function createDepthPeeling({ THREE, renderer, camera }) {
    let layers = null;
    // Shared by every surface material of the peeling passes.
    const layerUniforms = { tPeelOpaque: { value: null }, tPeelPrevious: { value: null }, uPeelFirst: { value: true }, uPeelDepth: { value: true } };
    // uStep: 0 a layer, 1 a premultiplied picture, 2 a picture back to linear colour.
    const quadUniforms = { tLayer: { value: null }, uStep: { value: 0 }, uDisplay: { value: false } };
    const quadMaterial = new THREE.ShaderMaterial({
      uniforms: quadUniforms,
      transparent: true, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
      // Every target has the size of the drawing buffer, so pixels match one to one.
      fragmentShader: `
        uniform sampler2D tLayer;
        uniform int uStep;
        uniform bool uDisplay;
        vec3 toDisplay(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        vec3 toLinear(vec3 c) { return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }
        void main() {
          vec4 layer = texelFetch(tLayer, ivec2(gl_FragCoord.xy), 0);
          vec3 color = uStep == 0 ? layer.rgb : layer.rgb / max(layer.a, 1e-5);
          if (uDisplay) color = uStep == 2 ? toLinear(color) : toDisplay(color);
          gl_FragColor = vec4(color * layer.a, layer.a);
        }
      `,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    });
    const quadScene = new THREE.Scene();
    quadScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMaterial));

    // A live view draws the layers that its last picture filled, and looks for one
    // more. When it finds one, the next picture draws all. A new view expects two
    // faces per surface. The answer of the graphics card comes a frame or two late, so
    // an exported picture never relies on it.
    const gl = renderer.getContext();
    const liveViews = new Map();

    function disposeLiveViews() {
      for (const view of liveViews.values()) view.queries.forEach(query => gl.deleteQuery(query));
      liveViews.clear();
    }

    function readLiveView({ key, surfaceCount }) {
      if (!liveViews.has(key)) {
        if (liveViews.size >= MAX_LIVE_VIEWS) disposeLiveViews();
        liveViews.set(key, { filled: Math.min(LAYER_COUNT, 2 * surfaceCount), queries: [], asked: 0 });
      }
      const view = liveViews.get(key);
      if (view.asked && gl.getQueryParameter(view.queries[view.asked - 1], gl.QUERY_RESULT_AVAILABLE)) {
        const filled = view.queries.slice(0, view.asked).filter(query => gl.getQueryParameter(query, gl.QUERY_RESULT)).length;
        view.filled = filled < view.asked ? filled : LAYER_COUNT;
        view.asked = 0;
      }
      return view;
    }

    function drawCounted(view, index, draw) {
      const query = view.queries[index] ||= gl.createQuery();
      gl.beginQuery(gl.ANY_SAMPLES_PASSED, query);
      draw();
      gl.endQuery(gl.ANY_SAMPLES_PASSED);
    }

    function createLayer(width, height) {
      const target = new THREE.WebGLRenderTarget(width, height, {
        type: THREE.HalfFloatType, format: THREE.RGBAFormat,
        minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
      });
      target.texture.colorSpace = THREE.LinearSRGBColorSpace;
      // Floats keep the exact depth, so a surface never peels itself twice.
      target.depthTexture = new THREE.DepthTexture(width, height, THREE.FloatType);
      target.depthTexture.minFilter = target.depthTexture.magFilter = THREE.NearestFilter;
      return target;
    }

    function dispose() {
      for (const layer of layers || []) { layer.depthTexture.dispose(); layer.dispose(); }
      layers = null;
    }

    function ensureLayers({ width, height }) {
      if (layers && layers[0].width === width && layers[0].height === height) return;
      dispose();
      layers = [createLayer(width, height), createLayer(width, height)];
    }

    // Blend one premultiplied image under or over what the bound target holds.
    function blend(texture, step, { under, displayColors = false }) {
      quadUniforms.tLayer.value = texture;
      quadUniforms.uStep.value = step;
      quadUniforms.uDisplay.value = displayColors;
      quadMaterial.blendSrc = quadMaterial.blendSrcAlpha = under ? THREE.OneMinusDstAlphaFactor : THREE.OneFactor;
      quadMaterial.blendDst = quadMaterial.blendDstAlpha = under ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor;
      renderer.render(quadScene, camera);
    }

    /**
     * @param {{target:*, accumulator:*, displayColors:boolean, liveView:{key:string, surfaceCount:number}|null=, bind:(target:*, clear:boolean)=>void, bindArea:(target:*, clear:boolean)=>void, drawSurfaces:(depthOnly:boolean)=>void}} frame
     *   target holds the opaque scene and its depth. bind selects one viewport of a
     *   target, and clears it to transparent black at the far plane. bindArea does the
     *   same for the part that the surfaces can cover. displayColors
     *   blends in the colours of the screen instead of linear light, as Glass needs.
     *   liveView names a view that redraws all the time, with the surfaces in it.
     *   drawSurfaces either finds the nearest depth or lights the faces at that depth.
     */
    function render({ target, accumulator, displayColors, liveView, bind, bindArea, drawSurfaces }) {
      ensureLayers(target);
      for (const layer of layers) layer.isXRRenderTarget = !!target.isXRRenderTarget;
      layerUniforms.tPeelOpaque.value = target.depthTexture;
      bind(accumulator, true);
      const view = liveView ? readLiveView(liveView) : null;
      const count = view ? view.filled : LAYER_COUNT;
      const ask = !!view && !view.asked;
      // Find the nearest faces behind the previous layer.
      const findLayer = (i) => {
        layerUniforms.uPeelFirst.value = i === 0;
        layerUniforms.tPeelPrevious.value = layers[(i + 1) % 2].depthTexture;
        layerUniforms.uPeelDepth.value = true;
        bindArea(layers[i % 2], true);
        if (ask) drawCounted(view, i, () => drawSurfaces(true));
        else drawSurfaces(true);
      };
      for (let i = 0; i < count; i++) {
        findLayer(i);
        // Light only those.
        layerUniforms.uPeelDepth.value = false;
        drawSurfaces(false);
        bindArea(accumulator, false);
        blend(layers[i % 2].texture, 0, { under: true, displayColors });
      }
      if (ask) {
        if (count < LAYER_COUNT) findLayer(count);
        view.asked = Math.min(LAYER_COUNT, count + 1);
      }
      if (displayColors) {
        // The opaque scene is the last layer. Its target then takes the whole picture.
        bind(accumulator, false);
        blend(target.texture, 1, { under: true, displayColors });
        bind(target, true);
        blend(accumulator.texture, 2, { under: false, displayColors });
        return;
      }
      bind(target, false);
      blend(accumulator.texture, 1, { under: false });
    }

    function disposeAll() {
      dispose();
      disposeLiveViews();
      quadMaterial.dispose();
      quadScene.children[0].geometry.dispose();
    }

    return Object.freeze({ render, layerUniforms, dispose, disposeAll });
  }

  // Added to a surface shader: the depth step keeps the nearest fragment behind the
  // previous layer. Both steps share one program, so their depths are equal.
  // Graphics cards can store a depth one step away from gl_FragCoord.z. The margin of
  // four steps keeps a face from being drawn again behind itself.
  const FRAGMENT_HEADER = `uniform sampler2D tPeelOpaque;
uniform sampler2D tPeelPrevious;
uniform bool uPeelFirst;
uniform bool uPeelDepth;
`;
  const FRAGMENT_TEST = `
  if (uPeelDepth) {
    ivec2 vmPeelPixel = ivec2(gl_FragCoord.xy);
    if (gl_FragCoord.z >= texelFetch(tPeelOpaque, vmPeelPixel, 0).r) discard;
    if (!uPeelFirst && gl_FragCoord.z <= texelFetch(tPeelPrevious, vmPeelPixel, 0).r + 2.4e-7) discard;
    gl_FragColor = vec4(0.0);
    return;
  }
`;

  global.VibeMolDepthPeeling = Object.freeze({ createDepthPeeling, FRAGMENT_HEADER, FRAGMENT_TEST });
})(typeof window !== 'undefined' ? window : globalThis);

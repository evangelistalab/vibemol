(function (global) {
  'use strict';

  // Enough for two overlapping orbitals: each lobe adds a front and a back face.
  // Anything deeper is hidden almost completely by the layers before it.
  const LAYER_COUNT = 8;

  /**
   * Draw transparent surfaces in true front-to-back order. Each pass keeps, per
   * pixel, the nearest surface behind the previous pass, and blends it under
   * everything in front. Two layer buffers alternate, whatever the layer count.
   * @param {{THREE:*, renderer:*, camera:*}} deps The camera draws full-screen passes.
   */
  function createDepthPeeling({ THREE, renderer, camera }) {
    let layers = null;
    // Shared by every surface material of the peeling passes.
    const layerUniforms = { tPeelOpaque: { value: null }, tPeelPrevious: { value: null }, uPeelFirst: { value: true } };
    const quadUniforms = { tLayer: { value: null }, uPremultiply: { value: 1 } };
    const quadMaterial = new THREE.ShaderMaterial({
      uniforms: quadUniforms,
      transparent: true, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }',
      // Every target has the size of the drawing buffer, so pixels match one to one.
      fragmentShader: `
        uniform sampler2D tLayer;
        uniform float uPremultiply;
        void main() {
          vec4 layer = texelFetch(tLayer, ivec2(gl_FragCoord.xy), 0);
          gl_FragColor = vec4(layer.rgb * mix(1.0, layer.a, uPremultiply), layer.a);
        }
      `,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    });
    const quadScene = new THREE.Scene();
    quadScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMaterial));

    function createLayer(width, height) {
      const target = new THREE.WebGLRenderTarget(width, height, {
        type: THREE.HalfFloatType, format: THREE.RGBAFormat,
        minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter,
      });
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
    function blend(texture, { under }) {
      quadUniforms.tLayer.value = texture;
      quadUniforms.uPremultiply.value = under ? 1 : 0;
      quadMaterial.blendSrc = quadMaterial.blendSrcAlpha = under ? THREE.OneMinusDstAlphaFactor : THREE.OneFactor;
      quadMaterial.blendDst = quadMaterial.blendDstAlpha = under ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor;
      renderer.render(quadScene, camera);
    }

    /**
     * @param {{target:*, accumulator:*, bind:(target:*, clear:boolean)=>void, drawSurfaces:()=>void}} frame
     *   target holds the opaque scene and its depth. bind selects one viewport of a
     *   target, and clears it to transparent black at the far plane.
     */
    function render({ target, accumulator, bind, drawSurfaces }) {
      ensureLayers(target);
      layerUniforms.tPeelOpaque.value = target.depthTexture;
      bind(accumulator, true);
      for (let i = 0; i < LAYER_COUNT; i++) {
        layerUniforms.uPeelFirst.value = i === 0;
        layerUniforms.tPeelPrevious.value = layers[(i + 1) % 2].depthTexture;
        bind(layers[i % 2], true);
        drawSurfaces();
        bind(accumulator, false);
        blend(layers[i % 2].texture, { under: true });
      }
      bind(target, false);
      blend(accumulator.texture, { under: false });
    }

    function disposeAll() {
      dispose();
      quadMaterial.dispose();
      quadScene.children[0].geometry.dispose();
    }

    return Object.freeze({ render, layerUniforms, dispose, disposeAll });
  }

  // Added to a surface shader: keep the nearest fragment behind the previous layer.
  const FRAGMENT_HEADER = `uniform sampler2D tPeelOpaque;
uniform sampler2D tPeelPrevious;
uniform bool uPeelFirst;
`;
  const FRAGMENT_TEST = `
  ivec2 vmPeelPixel = ivec2(gl_FragCoord.xy);
  if (gl_FragCoord.z >= texelFetch(tPeelOpaque, vmPeelPixel, 0).r) discard;
  if (!uPeelFirst && gl_FragCoord.z <= texelFetch(tPeelPrevious, vmPeelPixel, 0).r) discard;
`;

  global.VibeMolDepthPeeling = Object.freeze({ createDepthPeeling, FRAGMENT_HEADER, FRAGMENT_TEST });
})(typeof window !== 'undefined' ? window : globalThis);

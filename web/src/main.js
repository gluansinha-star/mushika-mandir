import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { CHAPTERS, HOTSPOTS, LOOKS, SKY_CONST, INTRO } from './data.js';

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------
const $ = (sel, root = document) => root.querySelector(sel);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const easeInOutCubic = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const isCoarse = window.matchMedia('(pointer: coarse)').matches;

// Portrait screens see a much narrower slice of the scene, so each chapter has
// a pulled-back, wider-angle framing for phones.
const PORTRAIT_VIEWS = {
  arrival: { pos: [-34, 56, 170], target: [0, 22, 16], fov: 59 },
  causeway: { pos: [-27, 31, 136], target: [0, 14, 24], fov: 58 },
  darshan: { pos: [-3.0, 13.0, 29.5], target: [-1.2, 13.4, -10], fov: 44 },
  rose: { pos: [2.8, 26.0, 44], target: [0, 29.6, 1.6], fov: 34 },
  court: { pos: [-7.4, 9.8, 35], target: [0.6, 9.0, 8.8], fov: 46 },
  aerial: { pos: [-68, 86, 145], target: [0, 24.5, 4], fov: 55 },
};

function getChapterView(ch) {
  const aspect = window.innerWidth / Math.max(1, window.innerHeight);
  if (aspect < 0.82 && PORTRAIT_VIEWS[ch.id]) {
    const v = PORTRAIT_VIEWS[ch.id];
    return { ...ch, pos: v.pos, target: v.target, fov: v.fov };
  }
  return ch;
}

const CHAPTER_TITLES = {
  arrival: 'Arrival at the <em>tank</em>',
  causeway: 'The <em>Processional</em> Way',
  darshan: 'Darshan of the <em>Mouse</em> God',
  rose: 'The <em>Rose</em> Window',
  court: "The <em>Pilgrims'</em> Court",
  aerial: 'The <em>Skyline</em>',
};

const TITLE_ART = {
  arrival: '.c6',
  causeway: '.c2',
  darshan: '.c3',
  rose: '.c4',
  court: '.c5',
  aerial: '.c1',
};

const BODY = document.body;
const LOADER = $('#loader');
const LOADER_BAR = $('#loaderBar');
const LOADER_PCT = $('#loaderPct');
const LOADER_STATUS = $('#loaderStatus');
const INTRO_EL = $('#intro');
const EYEBROW_EL = $('#introEyebrow');
const TITLE_EL = $('#introTitle');
const COPY_EL = $('#introCopy');
const META_EL = $('#introMeta');
const CHAPTERS_EL = $('#chapterTrack');
const HOTSPOTS_EL = $('#hotspots');
const DETAIL_EL = $('#detail');
const DETAIL_KICKER = $('#detailKicker');
const DETAIL_TITLE = $('#detailTitle');
const DETAIL_TEXT = $('#detailText');
const DETAIL_CLOSE = $('#detailClose');
const DRAWER = $('#drawer');
const DRAWER_SCRIM = $('#drawerScrim');
const OPEN_MAKING = $('#openMaking');
const CLOSE_MAKING = $('#closeMaking');
const MODE_GOLDEN = $('#modeGolden');
const MODE_MOON = $('#modeMoon');
const FULLSCREEN_BTN = $('#fullscreenBtn');
const HINT = $('#hint');

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
const state = {
  mode: 'golden',
  lightT: 0, // 0 = golden hour, 1 = moonlit
  chapter: 'arrival',
  exploring: false,
  detailOpen: false,
  drawerOpen: false,
  ready: false,
  tween: null,
  activeHotspot: null,
  panelOpen: false,
  portrait: window.innerWidth / Math.max(1, window.innerHeight) < 0.82,
};

// ---------------------------------------------------------------------------
// Renderer / scene / camera
// ---------------------------------------------------------------------------
const canvas = $('#world');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: false,
    powerPreference: 'high-performance',
    stencil: false,
  });
} catch (err) {
  failWebGL();
  throw err;
}

const mobile = Math.min(window.innerWidth, window.innerHeight) < 720 || isCoarse;
const maxDpr = mobile ? 1.4 : 1.75;
let dpr = Math.min(window.devicePixelRatio || 1, maxDpr);

renderer.setPixelRatio(dpr);
renderer.setSize(window.innerWidth, window.innerHeight, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = LOOKS.golden.exposure;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = true;

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(LOOKS.golden.fog.color, LOOKS.golden.fog.near, LOOKS.golden.fog.far);

const camera = new THREE.PerspectiveCamera(37, window.innerWidth / window.innerHeight, 0.35, 2400);
camera.position.set(-55, 62, 178);

const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.rotateSpeed = 0.52;
controls.zoomSpeed = 0.85;
controls.panSpeed = 0.7;
controls.screenSpacePanning = true;
controls.zoomToCursor = true;
controls.minDistance = 11;
controls.maxDistance = 430;
controls.minPolarAngle = 0.18;
controls.maxPolarAngle = Math.PI * 0.497;
controls.target.set(0, 24, 18);
controls.update();

// Post-processing (MSAA HDR target + selective bloom + tone-mapping output)
const samples = mobile ? 2 : 4;
const renderTarget = new THREE.WebGLRenderTarget(1, 1, {
  type: THREE.HalfFloatType,
  samples,
});
const composer = new EffectComposer(renderer, renderTarget);
composer.setPixelRatio(dpr);
composer.setSize(window.innerWidth, window.innerHeight);
const renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  LOOKS.golden.bloom.strength,
  LOOKS.golden.bloom.radius,
  LOOKS.golden.bloom.threshold
);
composer.addPass(bloomPass);

// Final grade: ACES filmic tone mapping (the same curve Three uses for direct
// rendering), gentle saturation lift, vignette and sRGB encoding.
const FinalShader = {
  uniforms: {
    tDiffuse: { value: null },
    uExposure: { value: 1.0 },
    uSaturation: { value: 1.06 },
    uVignette: { value: 0.24 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uExposure;
    uniform float uSaturation;
    uniform float uVignette;
    varying vec2 vUv;

    vec3 rrtOdtFit(vec3 v) {
      vec3 a = v * (v + 0.0245786) - 0.000090537;
      vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
      return a / b;
    }
    vec3 acesFilmic(vec3 color) {
      const mat3 inMat = mat3(
        vec3(0.59719, 0.07600, 0.02840),
        vec3(0.35458, 0.90834, 0.13383),
        vec3(0.04823, 0.01566, 0.83777)
      );
      const mat3 outMat = mat3(
        vec3( 1.60475, -0.10208, -0.00327),
        vec3(-0.53108,  1.10813, -0.07276),
        vec3(-0.07367, -0.00605,  1.07602)
      );
      color *= uExposure / 0.6;
      color = inMat * color;
      color = rrtOdtFit(color);
      color = outMat * color;
      return clamp(color, 0.0, 1.0);
    }
    vec3 srgbEncode(vec3 c) {
      vec3 lo = c * 12.92;
      vec3 hi = 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
      return mix(hi, lo, vec3(lessThanEqual(c, vec3(0.0031308))));
    }
    void main() {
      vec3 hdr = texture2D(tDiffuse, vUv).rgb;
      vec3 col = acesFilmic(hdr);
      float luma = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(vec3(luma), col, uSaturation);
      vec2 q = vUv - 0.5;
      q.x *= 1.0;
      q.y *= 1.12;
      float vig = smoothstep(0.82, 0.26, length(q));
      col *= mix(1.0 - uVignette, 1.0, vig);
      col = srgbEncode(clamp(col, 0.0, 1.0));
      // tiny dither
      float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
      col += (n - 0.5) / 255.0;
      gl_FragColor = vec4(col, 1.0);
    }
  `,
};
const finalPass = new ShaderPass(FinalShader);
composer.addPass(finalPass);

// Image-based reflections
let envTexture = null;
try {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new RoomEnvironment();
  envTexture = pmrem.fromScene(envScene, 0.035).texture;
  scene.environment = envTexture;
  scene.environmentIntensity = LOOKS.golden.envIntensity;
  pmrem.dispose();
} catch (err) {
  console.warn('Environment map unavailable', err);
}

// ---------------------------------------------------------------------------
// Sky dome
// ---------------------------------------------------------------------------
const skyUniforms = {
  uTop: { value: new THREE.Color(LOOKS.golden.sky.top) },
  uMid: { value: new THREE.Color(LOOKS.golden.sky.mid) },
  uHorizon: { value: new THREE.Color(LOOKS.golden.sky.horizon) },
  uGlow: { value: new THREE.Color(LOOKS.golden.sky.glow) },
  uFog: { value: new THREE.Color(LOOKS.golden.fog.color) },
  uStarColor: { value: new THREE.Color(SKY_CONST.moonColor) },
  uSunDir: { value: new THREE.Vector3(...SKY_CONST.sunDir).normalize() },
  uMoonDir: { value: new THREE.Vector3(...SKY_CONST.moonDir).normalize() },
  uNight: { value: 0 },
  uStars: { value: 0 },
  uTime: { value: 0 },
  uExposure: { value: 1.0 },
};
const skyMaterial = new THREE.ShaderMaterial({
  uniforms: skyUniforms,
  side: THREE.BackSide,
  depthWrite: false,
  depthTest: false,
  fog: false,
  vertexShader: /* glsl */ `
    varying vec3 vDir;
    void main() {
      vDir = normalize(position);
      vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_Position = projectionMatrix * mv;
    }
  `,
  fragmentShader: /* glsl */ `
    uniform vec3 uTop;
    uniform vec3 uMid;
    uniform vec3 uHorizon;
    uniform vec3 uGlow;
    uniform vec3 uFog;
    uniform vec3 uStarColor;
    uniform vec3 uSunDir;
    uniform vec3 uMoonDir;
    uniform float uNight;
    uniform float uStars;
    uniform float uTime;
    uniform float uExposure;
    varying vec3 vDir;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }
    float hash13(vec3 p3) {
      p3 = fract(p3 * 0.1031);
      p3 += dot(p3, p3.zyx + 31.32);
      return fract((p3.x + p3.y) * p3.z);
    }

    // Inverse of the ACES filmic curve used by the final grade pass.
    // This lets the sky be art-directed in ordinary display colours while the
    // rest of the scene is lit and tone-mapped physically.
    vec3 inverseACES(vec3 displayCol) {
      const mat3 invOutMat = mat3(
        vec3(0.643038, 0.059269, 0.005962),
        vec3(0.311187, 0.931436, 0.063929),
        vec3(0.045775, 0.009295, 0.930118)
      );
      const mat3 invInMat = mat3(
        vec3(1.764741, -0.147028, -0.036337),
        vec3(-0.675778, 1.160252, -0.162436),
        vec3(-0.088963, -0.013224, 1.198773)
      );
      vec3 y = clamp(invOutMat * displayCol, vec3(0.0), vec3(0.992));
      vec3 A = y * 0.983729 - 1.0;
      vec3 B = y * 0.4329510 - 0.0245786;
      vec3 C = y * 0.238081 + 0.000090537;
      vec3 disc = max(B * B - 4.0 * A * C, vec3(0.0));
      vec3 v = (-B - sqrt(disc)) / (2.0 * A);
      vec3 x = invInMat * v;
      return max(x, vec3(0.0)) * (0.6 / max(uExposure, 0.01));
    }

    void main() {
      vec3 d = normalize(vDir);
      float h = d.y;
      float h01 = clamp(h, 0.0, 1.0);

      // Everything here is display-linear colour.
      vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.24, h01));
      col = mix(col, uTop, smoothstep(0.12, 0.78, h01));

      // Warm band hugging the horizon
      float band = exp(-max(h, 0.0) * 9.0);
      col = mix(col, uGlow, band * 0.20 * (1.0 - uNight * 0.86));

      // Sun (golden hour)
      float sunAmt = 1.0 - uNight;
      float sd = max(dot(d, normalize(uSunDir)), 0.0);
      float sunGlow = pow(sd, 16.0) * 0.34 + pow(sd, 85.0) * 0.58;
      col = mix(col, vec3(1.0, 0.88, 0.68), clamp(sunGlow, 0.0, 1.0) * sunAmt);

      // Moon halo (moonlit)
      float md = max(dot(d, normalize(uMoonDir)), 0.0);
      col = mix(col, uStarColor, pow(md, 70.0) * 0.20 * uNight);

      // Stars — only above the horizon, only in moon mode
      float star = 0.0;
      float bright = 0.0;
      float twinkle = 1.0;
      float density = smoothstep(0.02, 0.18, h);
      if (uNight > 0.015) {
        vec3 p = d * 230.0;
        vec3 ip = floor(p);
        vec3 fp = fract(p) - 0.5;
        float rnd = hash13(ip);
        star = step(0.972, rnd) * smoothstep(0.14, 0.0, length(fp));
        twinkle = 0.62 + 0.38 * sin(uTime * (1.1 + rnd * 2.8) + rnd * 61.0);
        bright = step(0.9965, rnd) * smoothstep(0.24, 0.0, length(fp));
        col += vec3(0.82, 0.89, 1.0) * star * twinkle * density * uNight * uStars * 0.72;
        col += vec3(0.94, 0.96, 1.0) * bright * density * uNight * 0.85;
      }

      // Below the horizon the sky becomes the display colour of the ground fog.
      col = mix(uFog, col, smoothstep(0.0, 0.045, h));
      col = clamp(col, 0.0, 1.0);

      vec3 hdr = inverseACES(col);

      // HDR highlights (picked up by bloom, tone-mapped to luminous white)
      hdr += vec3(1.0, 0.86, 0.62) * smoothstep(0.99958, 0.99986, sd) * 4.6 * sunAmt;
      hdr += uStarColor * smoothstep(0.99962, 0.99984, md) * uNight * 2.2;
      hdr += vec3(0.85, 0.91, 1.0) * (star * twinkle * 0.7 + bright * 1.2) * density * uNight * uStars * 1.9;

      // Tiny dither against banding
      hdr += (hash12(gl_FragCoord.xy + fract(uTime) * 17.0) - 0.5) / 255.0;

      gl_FragColor = vec4(max(hdr, 0.0), 1.0);
    }
  `,
});
const skyMesh = new THREE.Mesh(new THREE.SphereGeometry(1050, 48, 28), skyMaterial);
skyMesh.frustumCulled = false;
skyMesh.renderOrder = -100;
scene.add(skyMesh);

// ---------------------------------------------------------------------------
// Lights
// ---------------------------------------------------------------------------
const hemi = new THREE.HemisphereLight(LOOKS.golden.hemi.sky, LOOKS.golden.hemi.ground, LOOKS.golden.hemi.intensity);
scene.add(hemi);

const sunLight = new THREE.DirectionalLight(LOOKS.golden.light.color, LOOKS.golden.light.intensity);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(mobile ? 2048 : 4096, mobile ? 2048 : 4096);
sunLight.shadow.camera.left = -98;
sunLight.shadow.camera.right = 98;
sunLight.shadow.camera.top = 98;
sunLight.shadow.camera.bottom = -98;
sunLight.shadow.camera.near = 20;
sunLight.shadow.camera.far = 430;
sunLight.shadow.bias = -0.00025;
sunLight.shadow.normalBias = 0.55;
sunLight.target.position.set(0, 12, -4);
scene.add(sunLight);
scene.add(sunLight.target);

// Warm practical lights placed where the lamps and the sanctum glow live.
const pointLights = [];
function addPointLight(name, pos, color, intensity, distance, moonBoost = 2.0, decay = 2) {
  const light = new THREE.PointLight(new THREE.Color(color), intensity, distance, decay);
  light.position.set(pos[0], pos[1], pos[2]);
  light.userData.base = intensity;
  light.userData.name = name;
  light.userData.moonBoost = moonBoost;
  scene.add(light);
  pointLights.push(light);
  return light;
}
addPointLight('sanctumKey', [0, 11.6, -7.4], '#ffb163', 105, 36, 1.08);
addPointLight('sanctumHeart', [0, 14.5, -10.8], '#ffc178', 42, 22, 1.0);
addPointLight('sanctumLow', [0, 5.6, -14.0], '#ff9450', 38, 24, 1.0);
addPointLight('courtGlow', [0, 11.8, 11.6], '#ffb26c', 85, 34, 1.85);
addPointLight('lampL', [-12, 17.3, 13.2], '#ff9d4e', 72, 26, 2.0);
addPointLight('lampR', [12, 17.3, 13.2], '#ff9d4e', 72, 26, 2.0);
addPointLight('shrineL', [-23.5, 10.7, 11.2], '#ffa458', 34, 16, 1.85);
addPointLight('shrineR', [23.5, 10.7, 11.2], '#ffa458', 34, 16, 1.85);
addPointLight('gateGlow', [0, 15.4, 72.6], '#ffad66', 48, 28, 1.9);

// ---------------------------------------------------------------------------
// Material / model registries
// ---------------------------------------------------------------------------
const mats = {
  glass: [], // { m, base }
  flame: [], // { m, base }
  glint: [], // { m, base }
  gold: [], // { m }
};
let waterMesh = null;
let waterUniforms = null;
let waterBaseColor = new THREE.Color(LOOKS.golden.water);
const flags = [];
const diyas = [];
let diyaMesh = null;

// ---------------------------------------------------------------------------
// Model loading
// ---------------------------------------------------------------------------
const LOAD_STAGES = [
  'Unlocking the torana gate',
  'Carving the rose window',
  'Gilding the mouse god',
  'Filling the tank with sky',
  'Lighting the brass lamps',
  'Waking the pilgrims',
];
let fakeProgress = 0;
let realProgress = 0;
let modelReady = false;
const loadStart = performance.now();
const MIN_LOAD_MS = reducedMotion ? 250 : 1500;

function setLoaderUI(pct, statusText) {
  const p = clamp(Math.round(pct), 0, 100);
  LOADER_BAR.style.width = p + '%';
  LOADER_PCT.textContent = p + '%';
  if (statusText) LOADER_STATUS.textContent = statusText;
}
setLoaderUI(0, LOAD_STAGES[0]);

const fakeTimer = window.setInterval(() => {
  if (modelReady) return;
  fakeProgress = Math.min(92, fakeProgress + (92 - fakeProgress) * 0.075 + 0.55);
  const shown = Math.max(fakeProgress, realProgress * 100);
  const stage = LOAD_STAGES[Math.min(LOAD_STAGES.length - 1, Math.floor((shown / 100) * LOAD_STAGES.length))];
  setLoaderUI(shown, stage);
}, 150);

function failWebGL() {
  const status = document.getElementById('loaderStatus');
  const loader = document.getElementById('loader');
  if (status) status.textContent = 'This view needs WebGL 2. Try a recent desktop or mobile browser.';
  if (loader) loader.classList.add('is-error');
}

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
loader.load(
  'assets/mushika-mandir.glb?v=3',
  (gltf) => {
    try {
      setupModel(gltf.scene);
      modelReady = true;
      realProgress = 1;
      fakeProgress = 100;
      clearInterval(fakeTimer);
      setLoaderUI(100, 'The temple is open');
      const waited = performance.now() - loadStart;
      const delay = Math.max(0, MIN_LOAD_MS - waited);
      window.setTimeout(finishLoading, delay);
    } catch (err) {
      console.error(err);
      showLoadError('The model loaded, but the scene could not be prepared.');
    }
  },
  (evt) => {
    if (evt && evt.total) {
      realProgress = evt.loaded / evt.total;
      const shown = Math.max(fakeProgress, realProgress * 100);
      if (!modelReady) setLoaderUI(Math.min(99, shown));
    }
  },
  (err) => {
    console.error('GLB load failed', err);
    clearInterval(fakeTimer);
    showLoadError('The temple could not be loaded. Check your connection and refresh.');
  }
);

function showLoadError(message) {
  LOADER_STATUS.textContent = message;
  LOADER.classList.add('is-error');
}

function setupModel(root) {
  root.updateMatrixWorld(true);

  // Traverse first to register materials and configure shadows
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const n = obj.name || '';
    const isWater = n === 'Water';
    const isLotus = n === 'Water_Lotus';
    const isFlag = n.startsWith('Flag_');
    const isDiya = n.startsWith('Floating_Diya');
    obj.castShadow = !(isWater || isLotus || isFlag || isDiya);
    obj.receiveShadow = !(isFlag || isDiya);
    const list = Array.isArray(obj.material) ? obj.material : [obj.material];
    list.forEach((m) => registerMaterial(m));
    if (isWater) waterMesh = obj;
  });

  // Register materials deduplicated by name
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const n = obj.name || '';
    if (n.startsWith('Flag_')) {
      flags.push({ obj, phase: flags.length * 1.9 + 0.4, baseY: obj.rotation.y });
    }
    if (n.startsWith('Floating_Diya')) {
      diyaMesh = obj.geometry;
      diyas.push({
        obj,
        base: obj.position.clone(),
        baseRotY: obj.rotation.y,
        phase: diyas.length * 1.37 + 0.6,
      });
    }
  });

  setupWater();
  scene.add(root);

  diyas.forEach((d) => {
    // unify phase a little so bobbing looks like a gentle shared current
    d.phase = d.obj.position.x * 0.13 + d.obj.position.z * 0.29;
  });
}

const registeredMaterials = new Set();
function registerMaterial(m) {
  if (!m || registeredMaterials.has(m)) return;
  registeredMaterials.add(m);
  const name = m.name || '';
  m.envMapIntensity = 1.0;
  if (name.startsWith('glass_') && name !== 'glass_dark') {
    mats.glass.push({ m, base: m.emissiveIntensity ?? 1 });
  } else if (name === 'flame' || name === 'flame_core') {
    mats.flame.push({ m, base: m.emissiveIntensity ?? 1 });
  } else if (name === 'eye_glint') {
    mats.glint.push({ m, base: m.emissiveIntensity ?? 1 });
  }
  if (['gold', 'gold_bright', 'gold_dark', 'rose_gold', 'brass', 'modak', 'copper_ridge'].includes(name)) {
    m.envMapIntensity = 1.25;
    mats.gold.push({ m });
  }
  if (name === 'mouse_eye' || name === 'obsidian' || name === 'ruby' || name === 'emerald' || name === 'pearl') {
    m.envMapIntensity = 1.15;
  }
  if (name === 'landscape') {
    // keep the vast outer ground plane calm and a little deeper in value
    m.color.multiplyScalar(0.78);
    m.roughness = 1.0;
  }
  if (name === 'water_lotus_pad') {
    m.envMapIntensity = 0.7;
  }
}

function setupWater() {
  if (!waterMesh) return;
  // Bake the quantised node transform into geometry so shader coordinates are metres.
  waterMesh.updateWorldMatrix(true, false);
  waterMesh.geometry.applyMatrix4(waterMesh.matrixWorld);
  waterMesh.position.set(0, 0, 0);
  waterMesh.quaternion.identity();
  waterMesh.scale.set(1, 1, 1);
  waterMesh.updateMatrixWorld(true);

  const m = waterMesh.material;
  m.color.set(LOOKS.golden.water);
  m.roughness = 0.075;
  m.metalness = 0.42;
  m.envMapIntensity = 1.45;
  waterBaseColor.set(LOOKS.golden.water);

  waterUniforms = { uTime: { value: 0 } };
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = waterUniforms.uTime;
    shader.vertexShader = 'uniform float uTime;\n' + shader.vertexShader;
    shader.vertexShader = shader.vertexShader.replace(
      '#include <beginnormal_vertex>',
      /* glsl */ `
        vec3 objectNormal = vec3(0.0, 1.0, 0.0);
        float wWx = position.x * 0.46;
        float wWz = position.z * 0.34;
        float wNx = cos(wWx + uTime * 0.85) * 0.040 + cos((position.x + position.z) * 0.72 - uTime * 1.15) * 0.028;
        float wNz = cos(wWz - uTime * 0.72) * 0.040 + cos((position.x - position.z) * 0.58 + uTime * 0.95) * 0.026;
        objectNormal = normalize(vec3(-wNx, 1.0, -wNz));
      `
    );
    shader.vertexShader = shader.vertexShader.replace(
      '#include <begin_vertex>',
      /* glsl */ `
        vec3 transformed = vec3(position);
        transformed.y += sin(wWx + uTime * 0.85) * 0.035
                       + sin(wWz - uTime * 0.72) * 0.030
                       + sin((position.x + position.z) * 0.52 + uTime * 1.25) * 0.018;
      `
    );
  };
  m.customProgramCacheKey = () => 'mushika-water-v1';
  m.needsUpdate = true;
  waterMesh.receiveShadow = true;
  waterMesh.castShadow = false;
}

// ---------------------------------------------------------------------------
// Lighting modes
// ---------------------------------------------------------------------------
const _cA = new THREE.Color();
const _cB = new THREE.Color();
function mixColor(out, hexA, hexB, t) {
  out.set(hexA);
  _cB.set(hexB);
  out.lerp(_cB, t);
  return out;
}
const _dirA = new THREE.Vector3(...LOOKS.golden.light.dir).normalize();
const _dirB = new THREE.Vector3(...LOOKS.moon.light.dir).normalize();
const _dir = new THREE.Vector3();
const _cFogDisp = new THREE.Color();
const _cFogHdr = new THREE.Color();

// JS twin of the sky shader's inverse-ACES: turns a display-linear colour into
// the HDR input that the ACES grade pass maps back to that colour. Used so the
// ground fog matches the art-directed sky horizon seamlessly.
function inverseACESColor(display, exposure, out) {
  const r = display.r, g = display.g, b = display.b;
  const y0 = clamp(0.643038 * r + 0.311187 * g + 0.045775 * b, 0, 0.992);
  const y1 = clamp(0.059269 * r + 0.931436 * g + 0.063929 * b, 0, 0.992);
  const y2 = clamp(0.005962 * r + 0.063929 * g + 0.930118 * b, 0, 0.992);
  const solve = (y) => {
    const A = y * 0.983729 - 1.0;
    const B = y * 0.432951 - 0.0245786;
    const C = y * 0.238081 + 0.000090537;
    const disc = Math.max(B * B - 4 * A * C, 0);
    return (-B - Math.sqrt(disc)) / (2 * A);
  };
  const v0 = solve(y0), v1 = solve(y1), v2 = solve(y2);
  const x0 = 1.764741 * v0 - 0.675778 * v1 - 0.088963 * v2;
  const x1 = -0.147028 * v0 + 1.160252 * v1 - 0.013224 * v2;
  const x2 = -0.036337 * v0 - 0.162436 * v1 + 1.198773 * v2;
  const k = 0.6 / Math.max(exposure, 0.01);
  out.r = Math.max(0, x0 * k);
  out.g = Math.max(0, x1 * k);
  out.b = Math.max(0, x2 * k);
  return out;
}

function applyLighting(time) {
  const t = state.lightT;
  const g = LOOKS.golden;
  const m = LOOKS.moon;

  const exposure = lerp(g.exposure, m.exposure, t);

  // Sky (uniforms hold display-linear colours; the sky shader inverts ACES)
  mixColor(skyUniforms.uTop.value, g.sky.top, m.sky.top, t);
  mixColor(skyUniforms.uMid.value, g.sky.mid, m.sky.mid, t);
  mixColor(skyUniforms.uHorizon.value, g.sky.horizon, m.sky.horizon, t);
  mixColor(skyUniforms.uGlow.value, g.sky.glow, m.sky.glow, t);
  mixColor(skyUniforms.uFog.value, g.fog.color, m.fog.color, t);
  skyUniforms.uNight.value = t;
  skyUniforms.uStars.value = lerp(g.stars, m.stars, t);
  skyUniforms.uTime.value = time;
  skyUniforms.uExposure.value = exposure;

  // Fog matches the horizon band of the sky once tone-mapped
  _cFogDisp.copy(skyUniforms.uFog.value);
  inverseACESColor(_cFogDisp, exposure, _cFogHdr);
  scene.fog.color.copy(_cFogHdr);
  scene.fog.near = lerp(g.fog.near, m.fog.near, t) * (state.portrait ? 1.25 : 1.0);
  scene.fog.far = lerp(g.fog.far, m.fog.far, t) * (state.portrait ? 1.12 : 1.0);

  // Directional key light
  _dir.copy(_dirA).lerp(_dirB, t).normalize();
  sunLight.position.copy(_dir).multiplyScalar(210).add(sunLight.target.position);
  mixColor(sunLight.color, g.light.color, m.light.color, t);
  sunLight.intensity = lerp(g.light.intensity, m.light.intensity, t);

  // Hemisphere + IBL
  mixColor(hemi.color, g.hemi.sky, m.hemi.sky, t);
  mixColor(hemi.groundColor, g.hemi.ground, m.hemi.ground, t);
  hemi.intensity = lerp(g.hemi.intensity, m.hemi.intensity, t);
  scene.environmentIntensity = lerp(g.envIntensity, m.envIntensity, t);

  // Exposure + bloom + grade
  renderer.toneMappingExposure = exposure;
  finalPass.uniforms.uExposure.value = exposure;
  finalPass.uniforms.uSaturation.value = lerp(g.saturation ?? 1.06, m.saturation ?? 1.0, t);
  finalPass.uniforms.uVignette.value = lerp(g.vignette ?? 0.22, m.vignette ?? 0.3, t);
  bloomPass.strength = lerp(g.bloom.strength, m.bloom.strength, t);
  bloomPass.radius = lerp(g.bloom.radius, m.bloom.radius, t);
  bloomPass.threshold = lerp(g.bloom.threshold, m.bloom.threshold, t);

  // Practical point lights (lamps gain extra warmth at night)
  for (const l of pointLights) {
    l.intensity = l.userData.base * lerp(1.0, l.userData.moonBoost ?? 2.0, t);
  }

  // Emissive materials
  const glassMul = lerp(g.glass, m.glass, t);
  for (const item of mats.glass) item.m.emissiveIntensity = item.base * glassMul;
  const glintMul = lerp(g.glint, m.glint, t);
  for (const item of mats.glint) item.m.emissiveIntensity = item.base * glintMul;
  const flameMul = lerp(g.flame, m.flame, t);
  for (let i = 0; i < mats.flame.length; i++) {
    const item = mats.flame[i];
    const flicker = 0.91 + 0.065 * Math.sin(time * 9.3 + i * 2.3) + 0.035 * Math.sin(time * 17.1 + i * 1.1);
    item.m.emissiveIntensity = item.base * flameMul * flicker;
  }
  const goldEnv = lerp(1.22, 1.02, t);
  for (const item of mats.gold) item.m.envMapIntensity = goldEnv;

  // Water tint
  if (waterMesh) {
    mixColor(waterMesh.material.color, g.water, m.water, t);
    waterMesh.material.envMapIntensity = lerp(1.45, 1.15, t);
  }
}

// ---------------------------------------------------------------------------
// Camera choreography
// ---------------------------------------------------------------------------
const _v3 = new THREE.Vector3();

function setCamera(pos, target, fov) {
  camera.position.set(pos[0], pos[1], pos[2]);
  controls.target.set(target[0], target[1], target[2]);
  camera.fov = fov;
  camera.updateProjectionMatrix();
  camera.lookAt(controls.target);
  controls.update();
}

function tweenCamera(pos, target, fov, duration = 2300, ease = easeInOutCubic, onDone = null) {
  if (state.tween) {
    const prevDone = state.tween.onDone;
    state.tween = null;
    if (prevDone) prevDone(true);
  }
  state.tween = {
    t0: performance.now(),
    dur: reducedMotion ? Math.min(600, duration) : duration,
    fromPos: camera.position.clone(),
    fromTarget: controls.target.clone(),
    fromFov: camera.fov,
    toPos: new THREE.Vector3(pos[0], pos[1], pos[2]),
    toTarget: new THREE.Vector3(target[0], target[1], target[2]),
    toFov: fov,
    ease,
    onDone,
  };
}

function updateTween(now) {
  const tw = state.tween;
  if (!tw) return;
  const k = clamp((now - tw.t0) / tw.dur, 0, 1);
  const e = tw.ease(k);
  camera.position.lerpVectors(tw.fromPos, tw.toPos, e);
  controls.target.lerpVectors(tw.fromTarget, tw.toTarget, e);
  camera.fov = lerp(tw.fromFov, tw.toFov, e);
  camera.updateProjectionMatrix();
  camera.lookAt(controls.target);
  if (k >= 1) {
    state.tween = null;
    if (tw.onDone) tw.onDone(false);
  }
}

controls.addEventListener('start', () => {
  if (state.tween) {
    const tw = state.tween;
    state.tween = null;
    if (tw.onDone) tw.onDone(true);
  }
  BODY.classList.add('is-dragging');
  if (state.activeHotspot) closeDetail();
  if (!state.exploring) enterExploring();
});
controls.addEventListener('end', () => {
  BODY.classList.remove('is-dragging');
  BODY.classList.add('has-interacted');
  HINT.classList.add('is-quiet');
});
canvas.addEventListener('wheel', () => {
  BODY.classList.add('has-interacted');
  HINT.classList.add('is-quiet');
}, { passive: true });

// ---------------------------------------------------------------------------
// Intro copy / chapter text
// ---------------------------------------------------------------------------
let swapTimer = null;
function renderIntro(animate = true) {
  const apply = () => {
    if (!state.exploring) {
      EYEBROW_EL.textContent = INTRO.eyebrow;
      TITLE_EL.innerHTML = `${INTRO.titleA}<em>${INTRO.titleEm}</em><br>${INTRO.titleB}`;
      COPY_EL.textContent = INTRO.copy;
      META_EL.textContent = INTRO.meta;
    } else {
      const ch = CHAPTERS.find((c) => c.id === state.chapter) || CHAPTERS[0];
      EYEBROW_EL.textContent = `Chapter ${ch.num} · ${ch.label}`;
      TITLE_EL.innerHTML = CHAPTER_TITLES[ch.id] || ch.title;
      COPY_EL.textContent = ch.text;
      META_EL.textContent = '';
    }
    INTRO_EL.dataset.art = state.exploring ? TITLE_ART[state.chapter] || '' : '';
  };
  if (!animate || reducedMotion) {
    apply();
    return;
  }
  INTRO_EL.classList.add('is-swapping');
  clearTimeout(swapTimer);
  swapTimer = window.setTimeout(() => {
    apply();
    INTRO_EL.classList.remove('is-swapping');
  }, 180);
}

function enterExploring() {
  if (state.exploring) return;
  state.exploring = true;
  BODY.classList.add('is-exploring');
  INTRO_EL.classList.add('is-compact');
  renderIntro(true);
}

// ---------------------------------------------------------------------------
// Chapters
// ---------------------------------------------------------------------------
const chapterButtons = new Map();

function buildChapterNav() {
  CHAPTERS.forEach((ch, i) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'chapter';
    btn.dataset.id = ch.id;
    btn.setAttribute('aria-label', `Viewpoint ${ch.num}: ${ch.label}`);
    btn.innerHTML = `<span class="chapter__num">${ch.num}</span><span class="chapter__label">${ch.label}</span>`;
    btn.addEventListener('click', () => goToChapter(ch.id));
    CHAPTERS_EL.appendChild(btn);
    chapterButtons.set(ch.id, btn);
  });
}

function updateChapterNav() {
  chapterButtons.forEach((btn, id) => {
    const active = id === state.chapter;
    btn.classList.toggle('is-active', active);
    if (active) {
      btn.setAttribute('aria-current', 'true');
      btn.scrollIntoView({ inline: 'center', block: 'nearest', behavior: reducedMotion ? 'auto' : 'smooth' });
    } else {
      btn.removeAttribute('aria-current');
    }
  });
}

function goToChapter(id, opts = {}) {
  const ch = CHAPTERS.find((c) => c.id === id);
  if (!ch) return;
  state.chapter = id;
  enterExploring();
  updateChapterNav();
  if (!opts.keepDetail) closeDetail();
  renderIntro(true);
  const view = getChapterView(ch);
  const duration = opts.duration ?? (reducedMotion ? 650 : 2400);
  tweenCamera(view.pos, view.target, view.fov, duration, easeInOutCubic, () => {
    BODY.classList.add('has-interacted');
  });
  BODY.classList.add('has-interacted');
}

function stepChapter(dir) {
  const idx = CHAPTERS.findIndex((c) => c.id === state.chapter);
  const next = (idx + dir + CHAPTERS.length) % CHAPTERS.length;
  goToChapter(CHAPTERS[next].id);
}

// ---------------------------------------------------------------------------
// Light mode UI
// ---------------------------------------------------------------------------
function setMode(mode) {
  if (mode !== 'golden' && mode !== 'moon') return;
  state.mode = mode;
  BODY.dataset.mode = mode;
  const isMoon = mode === 'moon';
  MODE_GOLDEN.classList.toggle('is-active', !isMoon);
  MODE_MOON.classList.toggle('is-active', isMoon);
  MODE_GOLDEN.setAttribute('aria-pressed', String(!isMoon));
  MODE_MOON.setAttribute('aria-pressed', String(isMoon));
}

// ---------------------------------------------------------------------------
// Hotspots + detail card
// ---------------------------------------------------------------------------
const hotspotButtons = [];
const _project = new THREE.Vector3();

function buildHotspots() {
  HOTSPOTS.forEach((spot) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'hotspot';
    btn.dataset.id = spot.id;
    btn.setAttribute('aria-label', `${spot.kicker}: ${spot.label}`);
    btn.innerHTML = `<span class="hotspot__dot"></span><span class="hotspot__label">${spot.label}</span>`;
    btn.addEventListener('click', () => {
      state.activeHotspot = spot.id;
      hotspotButtons.forEach((h) => h.btn.classList.toggle('is-active', h.spot.id === spot.id));
      goToChapter(spot.chapter, { keepDetail: true });
      openDetail(spot);
    });
    HOTSPOTS_EL.appendChild(btn);
    hotspotButtons.push({ btn, spot });
  });
}

function updateHotspots() {
  if (!state.ready) return;
  const w = window.innerWidth;
  const h = window.innerHeight;
  const topLimit = state.portrait ? INTRO_EL.getBoundingClientRect().bottom + 12 : 76;
  const bottomLimit = state.portrait ? h - 86 : h - 98;
  for (const { btn, spot } of hotspotButtons) {
    _project.set(spot.pos[0], spot.pos[1], spot.pos[2]);
    const cs = _project.clone().applyMatrix4(camera.matrixWorldInverse);
    _project.project(camera);
    const x = (_project.x * 0.5 + 0.5) * w;
    const y = (-_project.y * 0.5 + 0.5) * h;
    const visible = cs.z < -0.5 && x > 16 && x < w - 16 && y > topLimit && y < bottomLimit && !state.drawerOpen;
    btn.classList.toggle('is-hidden', !visible);
    if (visible) {
      btn.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
      btn.classList.toggle('is-flipped', x > w * 0.7);
    }
  }
}

function openDetail(spot) {
  DETAIL_KICKER.textContent = spot.kicker;
  DETAIL_TITLE.textContent = spot.title;
  DETAIL_TEXT.textContent = spot.text;
  state.detailOpen = true;
  DETAIL_EL.hidden = false;
  requestAnimationFrame(() => DETAIL_EL.classList.add('is-open'));
}

function closeDetail() {
  if (!state.detailOpen) return;
  state.detailOpen = false;
  state.activeHotspot = null;
  DETAIL_EL.classList.remove('is-open');
  hotspotButtons.forEach((h) => h.btn.classList.remove('is-active'));
  window.setTimeout(() => {
    if (!state.detailOpen) DETAIL_EL.hidden = true;
  }, 260);
}
DETAIL_CLOSE.addEventListener('click', closeDetail);

// ---------------------------------------------------------------------------
// Drawer ("The Making")
// ---------------------------------------------------------------------------
let lastFocusBeforeDrawer = null;
function getDrawerFocusable() {
  return Array.from(
    DRAWER.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])')
  ).filter((el) => el.offsetParent !== null);
}
function openDrawer() {
  if (state.drawerOpen) return;
  state.drawerOpen = true;
  closeDetail();
  lastFocusBeforeDrawer = document.activeElement;
  DRAWER.classList.add('is-open');
  DRAWER_SCRIM.classList.add('is-open');
  DRAWER.setAttribute('aria-hidden', 'false');
  BODY.classList.add('drawer-open');
  window.getSelection()?.removeAllRanges();
  window.setTimeout(() => {
    CLOSE_MAKING.focus({ preventScroll: true });
    window.getSelection()?.removeAllRanges();
  }, 140);
}
function closeDrawer() {
  if (!state.drawerOpen) return;
  state.drawerOpen = false;
  DRAWER.classList.remove('is-open');
  DRAWER_SCRIM.classList.remove('is-open');
  DRAWER.setAttribute('aria-hidden', 'true');
  BODY.classList.remove('drawer-open');
  if (lastFocusBeforeDrawer && lastFocusBeforeDrawer.focus) {
    lastFocusBeforeDrawer.focus({ preventScroll: true });
  }
}
OPEN_MAKING.addEventListener('click', openDrawer);
CLOSE_MAKING.addEventListener('click', closeDrawer);
DRAWER_SCRIM.addEventListener('click', closeDrawer);
DRAWER.querySelectorAll('[data-close-drawer]').forEach((el) => el.addEventListener('click', closeDrawer));

// ---------------------------------------------------------------------------
// Fullscreen + keyboard
// ---------------------------------------------------------------------------
FULLSCREEN_BTN.addEventListener('click', async () => {
  try {
    if (!document.fullscreenElement) {
      await document.documentElement.requestFullscreen();
    } else {
      await document.exitFullscreen();
    }
  } catch (err) {
    console.warn('Fullscreen not available', err);
  }
});
document.addEventListener('fullscreenchange', () => {
  const on = !!document.fullscreenElement;
  FULLSCREEN_BTN.classList.toggle('is-on', on);
  FULLSCREEN_BTN.setAttribute('aria-label', on ? 'Exit fullscreen' : 'Enter fullscreen');
  FULLSCREEN_BTN.setAttribute('title', on ? 'Exit fullscreen' : 'Fullscreen');
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    if (state.drawerOpen) {
      closeDrawer();
      return;
    }
    if (state.detailOpen) closeDetail();
    return;
  }
  if (state.drawerOpen) {
    if (e.key === 'Tab') {
      const f = getDrawerFocusable();
      if (f.length) {
        const first = f[0];
        const last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }
    return;
  }
  if (!state.ready) return;
  if (e.key === 'ArrowRight') {
    stepChapter(1);
  } else if (e.key === 'ArrowLeft') {
    stepChapter(-1);
  } else if (/^[1-6]$/.test(e.key)) {
    goToChapter(CHAPTERS[Number(e.key) - 1].id);
  } else if (e.key.toLowerCase() === 'n') {
    setMode(state.mode === 'golden' ? 'moon' : 'golden');
  } else if (e.key.toLowerCase() === 'f') {
    FULLSCREEN_BTN.click();
  }
});

MODE_GOLDEN.addEventListener('click', () => setMode('golden'));
MODE_MOON.addEventListener('click', () => setMode('moon'));

const brandHome = document.getElementById('brandHome');
if (brandHome) {
  brandHome.addEventListener('click', (e) => {
    e.preventDefault();
    if (state.drawerOpen) closeDrawer();
    closeDetail();
    goToChapter('arrival');
  });
}

// ---------------------------------------------------------------------------
// Resize
// ---------------------------------------------------------------------------
function resize() {
  const w = window.innerWidth;
  const h = window.innerHeight;
  state.portrait = w / Math.max(1, h) < 0.82;
  dpr = Math.min(window.devicePixelRatio || 1, mobile ? 1.4 : 1.75);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(dpr);
  renderer.setSize(w, h, false);
  composer.setPixelRatio(dpr);
  composer.setSize(w, h);
}
window.addEventListener('resize', resize);
window.addEventListener('orientationchange', () => window.setTimeout(resize, 200));

// ---------------------------------------------------------------------------
// Loading finish + intro
// ---------------------------------------------------------------------------
function finishLoading() {
  if (state.ready) return;
  state.ready = true;
  BODY.classList.remove('is-loading');
  BODY.classList.add('is-ready');
  LOADER.setAttribute('aria-hidden', 'true');
  window.setTimeout(() => {
    LOADER.style.display = 'none';
  }, 1300);

  // Start with a floating, slightly farther establishing shot, then settle into Arrival.
  if (state.portrait) {
    setCamera([-40, 66, 192], [0, 22, 14], 64);
  } else {
    setCamera([-56, 64, 180], [0, 24, 19], 39);
  }
  applyLighting(0);
  const arrival = getChapterView(CHAPTERS[0]);
  window.setTimeout(() => {
    if (reducedMotion) {
      setCamera(arrival.pos, arrival.target, arrival.fov);
    } else {
      tweenCamera(arrival.pos, arrival.target, arrival.fov, 4300, easeInOutCubic);
    }
  }, 420);
}

// ---------------------------------------------------------------------------
// Render loop
// ---------------------------------------------------------------------------
let elapsed = 0;
let lastTick = performance.now();

function tick() {
  const now = performance.now();
  const dt = Math.min((now - lastTick) / 1000, 0.12);
  lastTick = now;
  elapsed += Math.min(dt, 0.05);

  // lighting mode easing
  const targetT = state.mode === 'moon' ? 1 : 0;
  if (Math.abs(state.lightT - targetT) > 0.0005) {
    const factor = 1 - Math.exp(-2.4 * dt);
    state.lightT += (targetT - state.lightT) * factor;
    if (Math.abs(state.lightT - targetT) < 0.001) state.lightT = targetT;
  }

  // camera tween
  updateTween(now);
  controls.update();

  // lighting & shaders
  applyLighting(elapsed);
  if (waterUniforms) waterUniforms.uTime.value = elapsed;

  // flags swaying around the pole
  for (const f of flags) {
    f.obj.rotation.y = f.baseY + Math.sin(elapsed * 1.55 + f.phase) * 0.085 + Math.sin(elapsed * 3.3 + f.phase) * 0.025;
  }
  // floating diyas bob
  for (const d of diyas) {
    const bob = Math.sin(elapsed * 1.05 + d.phase) * 0.035 + Math.sin(elapsed * 1.9 + d.phase * 1.7) * 0.012;
    d.obj.position.y = d.base.y + bob;
    d.obj.rotation.y = d.baseRotY + Math.sin(elapsed * 0.55 + d.phase) * 0.07;
  }

  updateHotspots();
  composer.render();
}

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------
buildChapterNav();
updateChapterNav();
buildHotspots();
setMode('golden');
renderIntro(false);
renderer.setAnimationLoop(tick);
resize();

// Small debug surface (handy for tuning, harmless in production).
window.__mm = { renderer, scene, camera, controls, composer, bloomPass, finalPass, sunLight, hemi, pointLights, state, LOOKS, skyUniforms, mats, applyLighting };

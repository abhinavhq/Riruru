import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const lightStyles = {
  studio: [0xfff4ef, 0xe3dceb, 0xa38a91, 0xffffff, 1.04],
  moonlight: [0xcfdbff, 0xd2ccff, 0x676383, 0x9588ff, 0.95],
  warm: [0xffddc0, 0xffdbd1, 0x9f7769, 0xffb28a, 1.02],
  neutral: [0xffffff, 0xf5f5fa, 0x96949b, 0xffffff, 1.0],
  sunset: [0xffc19b, 0xe5c2e8, 0x806275, 0xff8360, .95],
  neon: [0xdfb6ff, 0xa3c8ed, 0x57506d, 0xf07fbe, .94],
  overcast: [0xe4e9f2, 0xe3e5eb, 0x9a99a7, 0xe2dfef, 1.05],
  candlelight: [0xffd5a4, 0xe3c6be, 0x80616b, 0xffc583, .95]
};

// A small studio reflection map keeps black leather, enamel and silver legible in Lite mode.
function environment(renderer) {
  const panel = document.createElement('canvas');
  panel.width = 256; panel.height = 128;
  const ctx = panel.getContext('2d');
  const fill = ctx.createLinearGradient(0, 0, 0, 128);
  fill.addColorStop(0, '#8a8592'); fill.addColorStop(0.52, '#35313b'); fill.addColorStop(1, '#27232a');
  ctx.fillStyle = fill; ctx.fillRect(0, 0, 256, 128);
  ctx.fillStyle = '#ffebe2'; ctx.fillRect(27, 21, 35, 42);
  ctx.fillStyle = '#d6d6f3'; ctx.fillRect(150, 18, 17, 55);
  ctx.fillStyle = '#c6a7b6'; ctx.fillRect(214, 31, 23, 29);
  const source = new THREE.CanvasTexture(panel);
  source.colorSpace = THREE.SRGBColorSpace;
  source.mapping = THREE.EquirectangularReflectionMapping;
  const generator = new THREE.PMREMGenerator(renderer);
  const target = generator.fromEquirectangular(source);
  generator.dispose(); source.dispose();
  return target.texture;
}

export function createStage(vrm, scene, renderer, camera, viewport, lite) {
  scene.environment = environment(renderer);
  scene.environmentIntensity = 0.45;
  const key = new THREE.DirectionalLight(0xfff4ef, 1.35);
  key.position.set(-1.4, 2.4, 2.1);
  const sky = new THREE.HemisphereLight(0xe3dceb, 0xa38a91, .65);
  const rim = new THREE.DirectionalLight(0xffffff, .55);
  rim.position.set(1.1, 1.5, -.9);
  scene.add(key, sky, rim);

  const head = vrm.humanoid.getRawBoneNode('head').getWorldPosition(new THREE.Vector3());
  const reach = Math.max(0.5, head.y);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = .12;
  controls.minDistance = reach * .24;
  controls.maxDistance = reach * 6;
  controls.maxPolarAngle = Math.PI * .91;
  controls.update();
  const shadeCanvas = document.createElement('canvas');
  shadeCanvas.width = shadeCanvas.height = 128;
  const ctx = shadeCanvas.getContext('2d');
  const shade = ctx.createRadialGradient(64, 64, 0, 64, 64, 63);
  shade.addColorStop(0, 'rgba(0,0,0,.45)'); shade.addColorStop(.45, 'rgba(0,0,0,.24)');
  shade.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = shade; ctx.fillRect(0, 0, 128, 128);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(reach*.86, reach*.45),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(shadeCanvas), transparent: true, depthWrite: false }));
  floor.rotation.x = -Math.PI / 2;
  scene.add(floor);
  let view = 'full', motion = 'idle', currentLight, zoom = 1, fitted = 0;
  let lastBackground;
  let quality=lite?'low':'high', resolution=1, size=[1,1], performanceScale=1;
  const sightline = new THREE.Vector3();
  const target = new THREE.Vector3();
  let focusRemaining = 0;
  const desiredCamera = new THREE.Vector3();
  function frame(immediate = false, keepZoom = false) {
    const close = !['full','upper'].includes(view);
    const dimensions={full:[1.36,.74,.556],upper:[.78,.65,.79],portrait:[.38,.34,1.01],hair:[.66,.5,.96],accessories:[.42,.4,.90]}[view]??[1.36,.74,.556];
    const height = reach*dimensions[0];
    const width = reach*dimensions[1];
    const dist = Math.max(height, width / camera.aspect) / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    if (keepZoom && fitted) zoom = controls.getDistance() / fitted;
    else zoom = 1;
    fitted = dist;
    target.set(0, reach*dimensions[2], 0);
    if (motion === 'sit') target.y -= reach * (close ? .26 : .10);
    if (keepZoom) sightline.copy(camera.position).sub(controls.target).normalize();
    else sightline.set(.055, close ? .01 : .045, 1).normalize();
    desiredCamera.copy(target).addScaledVector(sightline, dist * zoom);
    if (immediate) {
      camera.position.copy(desiredCamera);
      controls.target.copy(target);
      controls.update();
      focusRemaining = 0;
    } else focusRemaining = 0.66;
  }
  controls.addEventListener('start', () => { focusRemaining = 0; });
  function apply(stage) {
    controls.autoRotate=!!stage.autoRotate;
    controls.autoRotateSpeed=.65;
    if(stage.quality&&stage.quality!==quality||stage.resolution&&stage.resolution!==resolution){
      quality=stage.quality??quality;resolution=stage.resolution??resolution;resize(...size);
    }
    if (stage.view !== view || stage.motion !== motion) {
      const reframe = stage.view !== view || stage.motion === 'sit' || motion === 'sit';
      view = stage.view; motion = stage.motion;
      if (reframe) frame();
    }
    if (stage.lighting !== currentLight) {
      currentLight = stage.lighting;
      const [keyColor, skyColor, ground, rimColor, exposure] = lightStyles[currentLight] ?? lightStyles.studio;
      key.color.setHex(keyColor); sky.color.setHex(skyColor);
      sky.groundColor.setHex(ground); rim.color.setHex(rimColor);
      renderer.toneMappingExposure = Math.min(.85, exposure * .8);
    }
    if (stage.background && lastBackground !== stage.background) {
      lastBackground = stage.background;
      viewport.style.setProperty('--stage-color', stage.background);
      document.documentElement.style.setProperty('--stage-color', stage.background);
    }
  }
  function resize(width, height) {
    size=[width,height];
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const cap={low:950,medium:1400,high:1920,ultra:2560}[quality]??950;
    const dpr={low:1,medium:1.25,high:1.65,ultra:2}[quality]??1;
    renderer.setPixelRatio(Math.min(devicePixelRatio,dpr,cap/Math.max(width,height))*resolution*performanceScale);
    renderer.setSize(width, height, false);
    frame(true);
  }
  function update(dt) {
    if (focusRemaining > 0) {
      const amount = Math.min(1, 1 - Math.exp(-10 * dt));
      camera.position.lerp(desiredCamera, amount);
      controls.target.lerp(target, amount);
      focusRemaining -= dt;
    }
    controls.update(dt);
  }
  function setPerformanceScale(value) {
    const next=THREE.MathUtils.clamp(value,.55,1);
    if(Math.abs(next-performanceScale)<.04)return;
    performanceScale=next;
    const cap={low:950,medium:1400,high:1920,ultra:2560}[quality]??950;
    const dpr={low:1,medium:1.25,high:1.65,ultra:2}[quality]??1;
    renderer.setPixelRatio(Math.min(devicePixelRatio,dpr,cap/Math.max(...size))*resolution*performanceScale);
    renderer.setSize(...size,false);
  }
  return { resize, update, apply, frame: () => frame(), setDesktop: enabled => { floor.visible = !enabled; }, setPerformanceScale };
}

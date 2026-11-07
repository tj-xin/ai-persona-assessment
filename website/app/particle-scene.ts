import * as THREE from 'three';

const flight = {
  desktopCount: 3000,
  mobileCount: 950,
  desktopPixelRatio: 1.5,
  mobilePixelRatio: 1,
  fieldOfView: 57,
  far: 100,
  near: 1.7,
  speed: 20,
  colors: ['#3985ff', '#895bff', '#ef49d2'],
};

export function mountParticles(host: HTMLDivElement, paused: () => boolean, onLost: () => void) {
  const mobile = window.matchMedia('(max-width: 42rem)').matches;
  const count = mobile ? flight.mobileCount : flight.desktopCount;
  const renderer = new THREE.WebGLRenderer({ alpha: true, powerPreference: 'low-power' });
  const ratio = Math.min(window.devicePixelRatio, mobile ? flight.mobilePixelRatio : flight.desktopPixelRatio);
  renderer.setPixelRatio(ratio);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(flight.fieldOfView, 1, 0.1, flight.far + 5);
  const tangent = Math.tan(THREE.MathUtils.degToRad(flight.fieldOfView / 2));
  const position = new Float32Array(count * 3);
  const color = new Float32Array(count * 3);
  const size = new Float32Array(count);
  const speed = new Float32Array(count);
  const palette = flight.colors.map((hex) => new THREE.Color(hex));

  function spawn(offset: number, depth: number) {
    // X/Y stay fixed during flight. Only Z changes, so perspective creates the spread.
    const radius = depth * tangent;
    position[offset] = (Math.random() * 2 - 1) * radius * camera.aspect;
    position[offset + 1] = (Math.random() * 2 - 1) * radius;
    position[offset + 2] = -depth;
  }

  camera.aspect = host.clientWidth / Math.max(1, host.clientHeight);
  for (let i = 0; i < count; i++) {
    const offset = i * 3;
    spawn(offset, THREE.MathUtils.randFloat(3, flight.far));
    palette[i % palette.length].toArray(color, offset);
    size[i] = THREE.MathUtils.randFloat(0.55, 1.45);
    speed[i] = flight.speed * THREE.MathUtils.randFloat(0.72, 1.28);
  }

  const geometry = new THREE.BufferGeometry();
  const coordinates = new THREE.BufferAttribute(position, 3).setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute('position', coordinates);
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 3));
  geometry.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  const material = new THREE.ShaderMaterial({
    vertexColors: true,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: {
      uRatio: { value: ratio },
      uFar: { value: flight.far },
    },
    vertexShader: `
      attribute float aSize;
      uniform float uRatio;
      uniform float uFar;
      varying vec3 vTint;
      varying float vAlpha;
      void main() {
        vec4 view = modelViewMatrix * vec4(position, 1.0);
        float depth = -view.z;
        gl_Position = projectionMatrix * view;
        gl_PointSize = clamp(aSize * (1.05 + 64.0 / depth), 0.9, 5.4) * uRatio;
        vTint = color;
        vAlpha = (1.0 - smoothstep(uFar - 19.0, uFar, depth))
          * smoothstep(1.4, 6.0, depth) * (0.34 + 0.55 * (1.0 - depth / uFar));
      }
    `,
    fragmentShader: `
      varying vec3 vTint;
      varying float vAlpha;
      void main() {
        float r = length(gl_PointCoord - 0.5) * 2.0;
        float glow = (1.0 - smoothstep(0.12, 1.0, r)) * 0.48;
        float core = (1.0 - smoothstep(0.07, 0.48, r)) * 0.52;
        gl_FragColor = vec4(vTint, (glow + core) * vAlpha);
        #include <colorspace_fragment>
      }
    `,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  scene.add(points);

  const canvas = renderer.domElement;
  let lost = false;
  let last: number | undefined;
  let aimX = 0;
  let aimY = 0;
  function resize() {
    const width = host.clientWidth;
    const height = host.clientHeight;
    if (lost || !width || !height) return;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    renderer.render(scene, camera);
  }
  function aim(event: PointerEvent) {
    if (mobile || event.pointerType !== 'mouse') return;
    aimX = (event.clientX / window.innerWidth - 0.5) * 0.85;
    aimY = (0.5 - event.clientY / window.innerHeight) * 0.65;
  }
  function contextLost() {
    lost = true;
    renderer.setAnimationLoop(null);
    onLost();
  }

  host.append(canvas);
  resize();
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  window.addEventListener('pointermove', aim, { passive: true });
  canvas.addEventListener('webglcontextlost', contextLost);
  renderer.setAnimationLoop((now: number) => {
    const dt = Math.min((now - (last ?? now)) / 1000, 0.05);
    last = now;
    if (paused() || document.hidden) return;

    camera.position.x = THREE.MathUtils.damp(camera.position.x, aimX, 2, dt);
    camera.position.y = THREE.MathUtils.damp(camera.position.y, aimY, 2, dt);
    for (let i = 0; i < count; i++) {
      const offset = i * 3;
      const depth = -position[offset + 2] - speed[i] * dt;
      const edge = depth * tangent * 1.12;
      if (depth <= flight.near ||
          Math.abs(position[offset] - camera.position.x) > edge * camera.aspect ||
          Math.abs(position[offset + 1] - camera.position.y) > edge) {
        spawn(offset, THREE.MathUtils.randFloat(flight.far - 4, flight.far));
      } else {
        position[offset + 2] = -depth;
      }
    }
    coordinates.needsUpdate = true;
    renderer.render(scene, camera);
  });

  return () => {
    renderer.setAnimationLoop(null);
    observer.disconnect();
    window.removeEventListener('pointermove', aim);
    canvas.removeEventListener('webglcontextlost', contextLost);
    geometry.dispose();
    material.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
  };
}

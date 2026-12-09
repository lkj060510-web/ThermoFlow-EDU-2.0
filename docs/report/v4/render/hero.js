// 보고서용 고해상도 CAD 렌더: 실제 조립 GLB(cad/assembly/out)를 three.js 로 렌더하고 부품 중심의 화면 좌표를 함께 출력한다.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
const P = window.RP;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(P.w, P.h); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(P.bg || 0xffffff);
const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
const camera = new THREE.PerspectiveCamera(P.fov || 30, P.w / P.h, 1, 8000); camera.up.set(0, 0, 1);
const dl = new THREE.DirectionalLight(0xffffff, 2.2); dl.position.set(-250, -500, 900); dl.castShadow = true;
dl.shadow.mapSize.set(4096, 4096); Object.assign(dl.shadow.camera, { left: -600, right: 600, top: 600, bottom: -600, near: 10, far: 3000 }); dl.shadow.bias = -0.0005;
dl.target.position.set(210, 175, 0); scene.add(dl); scene.add(dl.target);
scene.add(new THREE.HemisphereLight(0xffffff, 0xb0b8c0, 0.5));
const ground = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), new THREE.ShadowMaterial({ opacity: 0.18 })); ground.position.set(210, 175, -0.5); ground.receiveShadow = true; scene.add(ground);
const root = new THREE.Group(); scene.add(root);
const bin = Uint8Array.from(atob(window.GLB), (c) => c.charCodeAt(0));
const parts = {};
new GLTFLoader().parse(bin.buffer, '', (gl) => {
  const g = gl.scene; g.rotation.x = Math.PI / 2; root.add(g); g.updateMatrixWorld(true);
  g.traverse((o) => { if (o.name && !parts[o.name]) parts[o.name] = o;
    if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; const m = o.material.clone(); m.metalness = 0.15; m.roughness = 0.55;
      const n = (o.parent && o.parent.name) || o.name;
      if (/^guard/.test(n)) { m.transparent = true; m.opacity = P.guard ?? 0.12; m.depthWrite = false; o.castShadow = false; }
      if (P.hide && P.hide.some((h) => new RegExp(h).test(n))) o.visible = false;
      o.material = m; } });
  window.view = (pos, tgt, explode) => {
    camera.position.set(...pos); camera.lookAt(...tgt); camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    const out = {};
    for (const [k, o] of Object.entries(parts)) { const b = new THREE.Box3().setFromObject(o); if (b.isEmpty()) continue; const c = b.getCenter(new THREE.Vector3()).project(camera);
      out[k] = [(c.x + 1) / 2 * P.w, (1 - c.y) / 2 * P.h]; }
    return out;
  };
  window.READY = true;
});

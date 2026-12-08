import * as THREE from 'three';
const D = window.CAD_DATA;
const W = D.width, H = D.height;
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
renderer.setSize(W, H); renderer.setPixelRatio(1); document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xf4f6f8);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.1));
const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(0.5, -0.7, 1.2); scene.add(dl);
const dl2 = new THREE.DirectionalLight(0xffffff, 0.5); dl2.position.set(-0.8, 0.6, 0.4); scene.add(dl2);
const group = new THREE.Group(); scene.add(group);
for (const p of D.parts) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p.v, 3)); g.setIndex(p.i); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({color: new THREE.Color(...p.c), metalness: p.metal ?? 0.1, roughness: 0.55,
    transparent: p.o < 1, opacity: p.o, side: THREE.DoubleSide, depthWrite: p.o >= 1, flatShading: true});
  const mesh = new THREE.Mesh(g, m); mesh.position.set(...p.off); mesh.scale.set(1, 1, D.zscale); group.add(mesh);
  const e = new THREE.LineSegments(new THREE.EdgesGeometry(g, 30), new THREE.LineBasicMaterial({color: 0x222222, transparent: true, opacity: 0.35}));
  e.position.copy(mesh.position); e.scale.copy(mesh.scale); group.add(e);
}
const cam = new THREE.PerspectiveCamera(D.fov || 35, W / H, 0.1, 5000);
window.view = (pos, tgt) => { cam.position.set(...pos); cam.up.set(0, 0, 1); cam.lookAt(...tgt); renderer.render(scene, cam); };
window.view(D.views[0].pos, D.views[0].tgt);
window.READY = true;

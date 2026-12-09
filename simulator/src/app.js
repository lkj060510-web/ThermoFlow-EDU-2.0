import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { HS2D, FLUID, MidtermPlant, LegacyPI, FilteredModelFollowPI, Motion, Supervisor, FAULTS, viscosity, surfTension, bumpCenters, cadCenters } from './physics.js';
import { HS2DFast } from '../process_lab/engine.js';   // 같은 이산화, 압력식만 직접 해법 (CG 와 결과 동일, 더 빠름)

const D = window.TF_DATA || {};
const $ = (id) => document.getElementById(id);
const fmt = (v, n = 2) => (v === null || v === undefined || Number.isNaN(v) || !Number.isFinite(+v)) ? '—' : (+v).toFixed(n);
const RESINS = { std: [54.3, 2811, 30], low: [54.3 * 0.6, 2811, 30], high: [54.3 * 1.8, 2811, 30] };
const OPT = D.bump?.best || { d_mm: 0.8, pitch_mm: 3.5, h_b_um: 25, array: 'inline', label: 'optimized' };

// ======================================================== 시뮬레이션 상태
let S = null, MODE = 'practice';
function cond() {
  const arr = $('arr').value;
  return { gap: +$('gap').value, cell: arr, d: +$('bd').value, pitch: +$('bp').value, Tset: Math.min(65, Math.max(25, +$('tset').value)),
    Q: Math.min(100, Math.max(0, +$('q').value)), V0: Math.max(0, +$('v0').value), mica: +$('mica').value, Tamb: +$('tamb').value,
    mu45: Math.max(5, +$('mu45').value), B: +$('bact').value, theta: Math.min(75, Math.max(5, +$('theta').value)), v2: $('ver').value === '2' };
}
function geomOf(c) {
  const base = { gap: c.gap, L: 20, W: 20, margin: 1 };
  if (c.cell === 'plain') return { ...base, array: 'plain', d: 0.8, pitch: 2, hb: null };
  if (c.cell === 'inline' || c.cell === 'staggered') return { ...base, array: c.cell, d: 1.3, pitch: 3.5, hb: 65, centers: cadCenters(c.cell) };
  if (c.cell === 'optimized') return { ...base, array: OPT.array, d: OPT.d_mm, pitch: OPT.pitch_mm, hb: OPT.h_b_um };
  const arr = c.cell.replace('custom_', '');
  let d = c.d, p = c.pitch; if (d >= 0.95 * p) { logMsg('범프 직경은 피치의 0.95배보다 작아야 합니다 → 1.3/3.5 mm 로 되돌림'); d = 1.3; p = 3.5; }
  return { ...base, array: arr, d, pitch: p, hb: Math.min(65, c.gap - 10) };
}
const micaGain = (m) => (D.thermal && D.thermal.mica_gain && D.thermal.mica_gain[String(m)]) || 1;
function applyFluid(c) { FLUID.muRef = c.mu45 / 1000; FLUID.B = c.B; FLUID.thetaDeg = c.theta; }
function newSim() {
  const c = cond(); applyFluid(c);
  const g = geomOf(c);
  const plant = new MidtermPlant(micaGain(c.mica)); plant.Tamb = c.Tamb;
  const ctrl = c.v2 ? new FilteredModelFollowPI() : new LegacyPI();
  S = { c, g, plant, ctrl, flow: new HS2DFast(g, { dx: 0.4, thetaSigma: 6, seed: 7 }), syr: new Motion(c.v2, c.v2), sup: new Supervisor(c.v2),
    t: 0, V: c.V0, P: 0, E: 0, Qsup: 0, Qcmd: c.Q, hist: { t: [], T: [], Tset: [], P: [], x: [], xpred: [], xmeas: [], V: [], Qs: [], fill: [], voidp: [] },
    in: { estop: false, reset: false, start: false, lid: false, power: true }, faults: {}, xmeas: 0, visionLost: 0, stalled: 0, lastX: 0, guardMis: 0,
    tStart: null, dispStart: null, fillDone: false, tFill: null, tCycle: null, csv: [] };
  document.querySelectorAll('[data-f]').forEach((cb) => { cb.checked = false; });
  $('log').textContent = '';
  logMsg(`조건 적용: 간극 ${c.gap} µm, ${cellName(c)}, ${c.Tset} °C, ${c.Q} µL/min, 저장량 ${c.V0} µL, 마이카 ${c.mica} mm, 외기 ${c.Tamb} °C, 로직 ${c.v2 ? '2.0' : '1.0'}`);
  logMsg(`수지 μ45 ${fmt(c.mu45, 1)} mPa·s, B ${c.B} K, θ ${c.theta}° → 설정온도 점도 ${fmt(viscosity(c.Tset) * 1000, 1)} mPa·s`);
  logMsg(`2D 격자 ${S.flow.nx}×${S.flow.ny} (0.4 mm), 범프 ${bumpCenters(g).length}개${g.hb ? ` (Ø${g.d} p${g.pitch}, 높이 ${g.hb} µm → 범프 위 국부 간극 ${c.gap - g.hb} µm)` : ''}`);
  logMsg(`제어기: ${ctrl.name}`);
  drawCell(); updateBumps3D(); renderGuide();
}
const cellName = (c) => ({ plain: 'Plain', inline: 'Inline (CAD)', staggered: 'Staggered (CAD)', optimized: `Optimized (Ø${OPT.d_mm} p${OPT.pitch_mm} h${OPT.h_b_um})`, custom_inline: `Inline Ø${c.d} p${c.pitch}`, custom_staggered: `Staggered Ø${c.d} p${c.pitch}` })[c.cell];
function logMsg(m) { const el = $('log'); el.textContent += `[${S ? S.t.toFixed(1) : '0.0'} s] ${m}\n`; el.scrollTop = 1e9; }

// 1D 예측(같은 조건, 공급 충분 가정): Washburn-Darcy 균질화 — 학생 비교용 '예측선'
function predict1D(g, T) {
  const h = g.gap * 1e-6, gc = surfTension(T) * Math.cos(FLUID.thetaDeg * Math.PI / 180);
  let phi = 0, nA = 0; if (g.array !== 'plain' && !g.hb) { const a = Math.PI * g.d * g.d / 4, cell = g.pitch * g.pitch * (g.array === 'inline' ? 1 : Math.sqrt(3) / 2); phi = a / cell; nA = 1 / (cell * 1e-6); }
  const k = h * h / 12 * (1 - phi) / (1 + phi), Pc = gc * (2 / h + Math.PI * g.d * 1e-3 * nA / (1 - phi || 1));
  return (t) => Math.min(20, Math.sqrt(Math.max(0, 2 * k * Pc * t / (viscosity(T) * (1 - phi)))) * 1e3);
}

function inputs() {
  const f = S.faults, p = S.plant;
  return { estop: S.in.estop, reset: S.in.reset, start: S.in.start, lid: S.in.lid, power: true,
    Tcell: f.sensor ? 999 : p.Ts, Theater: p.Th, sensorOk: !f.sensor, fanRpm: f.fan ? 0 : 3000, boxT: f.fan ? 35 + Math.min(25, (S.t - (f.fanT || S.t)) * 0.2) : 35,
    motorErr: f.motor ? 120 : 0, heartbeat: f.comm ? 1 : 0, visionLost: S.visionLost, reservoir: S.V, stalled: S.stalled, guardMismatch: S.guardMis,
    edmOk: !f.weld, Tset: S.c.Tset, primed: S.syr.primed, fillDone: S.fillDone };
}

function tick(dt) {
  const prev = S.sup.state;
  S.guardMis = S.faults.guard ? S.guardMis + dt : 0;     // 2채널 역상 가드: 한 채널 지락 → 두 채널 값이 같아짐 (1.0 단일 채널은 검출 불가)
  const o = S.sup.step(S.t, dt, inputs());
  if (S.sup.state !== prev) { const L = S.sup.log[S.sup.log.length - 1]; logMsg(`${L.from} → ${L.to}  (${L.why})`); onState(L.to); }
  if (S.sup.state === 'PREHEAT' && prev !== 'PREHEAT') S.tStart ??= S.t;
  S.in.start = false;
  // 온도 제어
  const Tm = S.faults.sensor ? 999 : S.plant.Ts + (Math.random() - 0.5) * 0.04;
  let P = 0; if (o.heater) P = Math.max(0, Math.min(30, S.ctrl.update(S.c.Tset, Tm, dt, S.plant)));
  S.plant.lossGain = S.faults.heatloss ? 0.73 : 1.0; S.plant.step(P, dt); S.P = P; S.E += P * dt / 3600;
  // 공급
  let Qcmd = 0;
  if (o.motor) {
    Qcmd = S.c.Q;
    if (S.c.v2 && S.sup.state === 'DISPENSING' && S.V < 30) Qcmd = Math.min(100, S.c.Q + (30 - S.V) * 2); // 공급 부족 피드백
  } else S.syr.priming = !S.syr.primed;
  S.syr.stall = !!S.faults.motor;
  let Qs = 0; const n = Math.max(1, Math.round(dt / 0.01));
  for (let i = 0; i < n; i++) Qs += (o.motor ? S.syr.step(Qcmd, dt / n) : 0) / n;
  S.Qcmd = o.motor ? Qcmd : 0; S.Qsup = Qs;
  S.V += Qs * dt / 60;
  // 유동 (공급 시작 후)
  if (S.sup.state === 'DISPENSING' && !S.fillDone) {
    if (S.dispStart === null) { S.dispStart = S.t; S.pred = predict1D(S.g, S.c.Tset); }
    let rem = dt, guard = 0;
    while (rem > 1e-9 && guard++ < 400 && !S.flow.done) {
      const r = S.flow.step(S.plant.Tc, S.V, Qs, rem); rem -= r.dt; S.V = Math.max(0, S.V - r.Qcell * r.dt / 60);
      if (r.dt === 0) break;
    }
    const st = S.flow.stats();
    if ((S.flow.done || st.fill + st.voidPct / 100 >= 0.999) && !S.fillDone) { S.fillDone = true; S.tFill = S.t + dt - S.dispStart; S.tCycle = S.t + dt - (S.tStart ?? 0); logMsg(`충전 완료: ${S.tFill.toFixed(2)} s, 보이드 ${st.voidPct.toFixed(2)} %, 사이클 ${S.tCycle.toFixed(1)} s`); }
    if (st.xeq - S.lastX > 0.01) { S.lastX = st.xeq; S.stalled = 0; } else S.stalled += dt;
  }
  // 영상 추적 모사
  const st = S.flow.stats();
  if (S.faults.vision) {
    S.visionLost += dt;
    if (S.c.v2) { S.visionState = S.visionLost <= 0.2 ? 'HOLD (직전 정합 유지)' : 'LOST → 출력 중단'; if (S.visionLost > 0.2) S.xmeas = null; }
    else { S.visionState = '정합 실패 — 1.0 은 마지막 이진화 결과를 계속 출력'; S.xmeas = 20 * Math.random(); }
  } else {
    S.visionLost = 0; S.visionState = '정합 OK (마커 4개)';
    const z = st.xeq + (Math.random() - 0.5) * (S.c.v2 ? 0.1 : 0.4);
    S.xmeas = S.c.v2 ? (S.xmeas === null ? z : Math.max(S.xmeas ?? 0, 0.7 * (S.xmeas ?? z) + 0.3 * z)) : z;
  }
  S.t += dt;
  if (!S.hist.t.length || S.t - S.hist.t[S.hist.t.length - 1] >= 0.5) {
    const H = S.hist, tp = S.dispStart !== null ? S.t - S.dispStart : 0;
    H.t.push(S.t); H.T.push(S.plant.Tc); H.Tset.push(S.c.Tset); H.P.push(S.P); H.x.push(st.xeq); H.xmeas.push(S.xmeas ?? NaN);
    H.xpred.push(S.pred ? S.pred(tp) : NaN); H.V.push(S.V); H.Qs.push(S.Qsup); H.fill.push(st.fill * 100); H.voidp.push(st.voidPct);
    if (H.t.length > 4000) for (const k in H) H[k].splice(0, 1000);
    S.csv.push([S.t.toFixed(2), S.sup.state, S.c.Tset, S.plant.Tc.toFixed(3), S.P.toFixed(3), S.E.toFixed(4), st.xeq.toFixed(3), S.xmeas == null ? '' : S.xmeas.toFixed(3), (st.fill * 100).toFixed(2), st.voidPct.toFixed(3), S.V.toFixed(3), S.Qcmd.toFixed(2), S.Qsup.toFixed(3), S.sup.latched.join('|')]);
  }
}
function onState(s) {
  const box = parts3D['MC2_shell'];
  if (box) box.traverse((m) => { if (m.isMesh) m.material.emissive?.setHex(s === 'FAULT' ? 0x661111 : 0x000000); });
  renderGuide();
}

// ======================================================== 3D 뷰
let renderer, scene, camera, controls, root, parts3D = {}, partBase = {}, partRot = {}, fillTex, fillMesh, bumpGroup, motorAngle = 0;
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
const VIEWS = { all: [[-380, -520, 430], [200, 170, 110]], cell: [[150, 60, 140], [200, 170, 26]], pump: [[-80, 330, 220], [60, 250, 60]], box: [[520, -150, 260], [330, 120, 80]] };
function init3D() {
  const el = $('view3d');
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  el.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(40, 1, 1, 5000); camera.up.set(0, 0, 1); camera.position.set(...VIEWS.all[0]);
  controls = new OrbitControls(camera, renderer.domElement); controls.target.set(...VIEWS.all[1]); controls.update();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 1.6));
  const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(-300, -400, 800); scene.add(dl);
  root = new THREE.Group(); scene.add(root);
  const bin = Uint8Array.from(atob(D.glb || ''), (c) => c.charCodeAt(0));
  if (bin.length) new GLTFLoader().parse(bin.buffer, '', (gl) => {
    const g = gl.scene;
    g.rotation.x = Math.PI / 2; root.add(g); g.updateMatrixWorld(true);   // cadquery glTF(Y-up) → Z-up
    g.traverse((o) => { if (o.name && D.parts && D.parts[o.name] && !parts3D[o.name]) { parts3D[o.name] = o; partBase[o.name] = o.position.clone(); partRot[o.name] = o.rotation.clone(); } });
    g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.metalness = 0.2; o.material.roughness = 0.6; if (o.material.opacity < 1) { o.material.transparent = true; o.material.depthWrite = false; } } });
    setupFillOverlay(); updateBumps3D(); window.TF.loaded = true;
  }, (e) => console.error(e));
  renderer.domElement.addEventListener('click', onClick3D);
  addEventListener('resize', resize3D); new ResizeObserver(resize3D).observe($('view3d')); resize3D();
}
function resize3D() { const el = $('view3d'); renderer.setSize(el.clientWidth, el.clientHeight); camera.aspect = el.clientWidth / el.clientHeight; camera.updateProjectionMatrix(); }
function partOf(o) { while (o) { if (parts3D[o.name] === o) return o.name; o = o.parent; } return null; }
function selectPart(n) {
  Object.values(parts3D).forEach((p) => p.traverse((m) => { if (m.isMesh && m.userData.sel) { m.material.emissive.setHex(0); m.userData.sel = false; } }));
  const box = $('partInfo'); if (!n) { box.classList.add('hidden'); return; }
  const info = D.parts[n];
  parts3D[n].traverse((m) => { if (m.isMesh) { m.material.emissive.setHex(0x224466); m.userData.sel = true; } });
  box.innerHTML = `<b>${info.ko || n}</b> <span class="small">(${info.id || n})</span><br>${info.role || ''}<br><span class="small">재질/사양: ${info.material}<br>외형: ${info.envelope} mm · 질량(추정): ${info.mass ?? '—'} g · ${info.make}${info.drawing ? `<br>도면 번호: ${info.drawing}` : ''}</span>` + (info.v2 ? `<br><span class="ok">2.0 변경: ${info.v2}</span>` : '');
  box.classList.remove('hidden');
}
function onClick3D(ev) {
  const r = renderer.domElement.getBoundingClientRect(); mouse.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera); const hit = ray.intersectObjects(root.children, true).find((h) => partOf(h.object));
  selectPart(hit ? partOf(hit.object) : null);
}
function setupFillOverlay() {
  const cv = document.createElement('canvas'); cv.width = cv.height = 200; fillTex = new THREE.CanvasTexture(cv); fillTex.colorSpace = THREE.SRGBColorSpace;
  fillMesh = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.MeshBasicMaterial({ map: fillTex, transparent: true }));
  const z = D.cad.ztop - 4.0 - 0.1; fillMesh.position.set(D.cad.cell_x, D.cad.cell_y, z + 0.06); fillMesh.rotation.z = Math.PI / 2; fillMesh.scale.y = -1; root.add(fillMesh); fillMesh.renderOrder = 2;   // 유동 방향 = CAD +Y
  bumpGroup = new THREE.Group(); root.add(bumpGroup);
}
function updateBumps3D() {
  if (!bumpGroup || !S) return; bumpGroup.clear(); Object.keys(parts3D).filter((k) => k.startsWith('bump_')).forEach((k) => { parts3D[k].visible = false; });
  if (S.g.array === 'plain') return;
  const z = D.cad.ztop - 4.0 - S.g.gap / 1000, h = (S.g.hb || 0) / 1000, geo = new THREE.CylinderGeometry(S.g.d / 2, S.g.d / 2, h * 6, 20), mat = new THREE.MeshStandardMaterial({ color: 0xc98a3a, metalness: 0.6, roughness: 0.4 });
  for (const [x, y] of bumpCenters(S.g)) { const m = new THREE.Mesh(geo, mat); m.rotation.x = Math.PI / 2; m.position.set(D.cad.cell_x - 10 + y, D.cad.cell_y - 10 + x, z + h * 3); bumpGroup.add(m); }   // 높이 ×6 확대 표시
}
function tint(name, r, g, b) { const p = parts3D[name]; if (p) p.traverse((m) => { if (m.isMesh && !m.userData.sel) m.material.emissive.setRGB(r, g, b); }); }
function update3D() {
  if (!S) return;
  const ex = +$('explode').value;
  const stack = ['thermal_isolator', 'heater', 'spreader', 'substrate', 'spacer', 'quartz', 'reservoir', 'pad_L', 'pad_R', 'clamp_L', 'clamp_R', 'nozzle'];
  stack.forEach((k, i) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.z += ex * (i + 1) * 14; } });
  if (fillMesh) fillMesh.position.z = D.cad.ztop - 4.04 + ex * 8 * 14;
  if (bumpGroup) bumpGroup.position.z = ex * 8 * 14;
  ['camera', 'lens', 'ring_light'].forEach((k) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.z += ex * 90; } });
  ['MC2_shell', 'PNOZ_s4_750104', 'LC1D09BD_K1', 'LC1D09BD_K2', 'Pico', 'DRV8825'].forEach((k, i) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.z += ex * (k === 'MC2_shell' ? 0 : 40 + i * 12); } });
  // 시린지 플런저·캐리지 이동 (가시화 배율 ×20), 모터 회전 표시
  const dx = Math.min(30, S.syr.xp * 20);
  ['plunger', 'carriage'].forEach((k) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.x += dx; } });
  if (S.Qsup > 0 || S.syr.priming && S.sup.state === 'PRIMING') motorAngle += 0.15;
  const mot = parts3D['stepper']; if (mot) { mot.rotation.copy(partRot['stepper']); }
  tint('stepper', 0, (S.sup.state === 'PRIMING' || S.sup.state === 'DISPENSING') ? 0.25 + 0.15 * Math.sin(motorAngle * 4) : 0, 0);
  // 히터 온도 색, 냉각 팬, 안전 릴레이, 비상정지
  const c = Math.min(1, Math.max(0, (S.plant.Th - 25) / 50)); tint('heater', c * 0.9, c * 0.25, 0); tint('spreader', c * 0.5, c * 0.12, 0);
  tint('MC4_Delta_fan', S.faults.fan ? 0.8 : 0, S.faults.fan ? 0 : 0.15, S.faults.fan ? 0 : 0.5);
  const run = ['PREHEAT', 'STABLE', 'PRIMING', 'DISPENSING'].includes(S.sup.state);
  ['LC1D09BD_K1', 'LC1D09BD_K2'].forEach((k) => tint(k, run ? 0 : 0.4, run ? 0.4 : 0, 0));
  tint('MC2_estop_head', S.in.estop ? 1 : 0, S.in.estop ? 0.13 : 0, 0);
  const xr = $('xray').checked; Object.keys(parts3D).filter((k) => /^(post_|top_|guard|MC2_shell|MC2_cover|base$)/.test(k)).forEach((k) => { const base = /^guard/.test(k) ? 0.18 : 1; parts3D[k]?.traverse((m) => { if (m.isMesh) { const op = xr ? Math.min(base, 0.22) : base; m.material.transparent = op < 1; m.material.depthWrite = op >= 1; m.material.opacity = op; } }); });
  const gd = parts3D['guard_front_removable']; if (gd) gd.visible = !S.in.lid;
  if (fillTex) { const c2 = fillTex.image.getContext('2d'); c2.clearRect(0, 0, 200, 200); paintFill(c2, 200, true); fillTex.needsUpdate = true; }
  renderer.render(scene, camera);
  $('hw').innerHTML = `<b>장비 상태</b><br>히터 ${S.P > 0.05 ? `<span class="warn">ON ${fmt(S.P, 1)} W</span>` : 'OFF'} · 블록 ${fmt(S.plant.Th, 1)} °C<br>냉각 팬 ${S.faults.fan ? '<span class="bad">정지</span>' : '<span class="ok">3000 rpm</span>'}<br>` +
    `모터 ${S.Qsup > 0.01 || S.sup.state === 'PRIMING' ? `<span class="ok">구동</span> ${fmt(S.Qcmd, 1)} µL/min` : '정지'} · 플런저 ${fmt(S.syr.xp, 3)} mm<br>안전 릴레이 K1/K2 ${run ? '<span class="ok">닫힘</span>' : '<span class="bad">개방</span>'} · 커버 ${S.in.lid ? '<span class="bad">열림</span>' : '닫힘'}`;
}

// ======================================================== 2D 셀 뷰 + 영상 분석
function paintFill(ctx, W, overlay = false) {
  const F = S.flow, nx = F.nx, ny = F.ny, cw = W / nx, bump = F.hmap;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i; let col;
    if (F.s[k]) col = overlay ? 'rgba(0,0,0,0)' : '#555b66';
    else if (F.void[k]) col = '#ff3b3b';
    else { const f = F.f[k]; col = f > 0.01 ? `rgba(${Math.round(200 + 40 * f)},${Math.round(150 - 20 * f)},40,${overlay ? 0.85 * f : 0.25 + 0.75 * f})` : (overlay ? 'rgba(0,0,0,0)' : '#cfd8dc'); }
    if (!overlay && bump[k] < F.h - 1e-9 && !F.void[k]) col = F.f[k] > 0.5 ? '#8a6a3a' : '#7b8794';
    ctx.fillStyle = col; ctx.fillRect(i * cw, (ny - 1 - j) * cw, cw + 0.5, cw + 0.5);
  }
}
function voidStats() {   // 보이드 연결 성분 (4-이웃), 면적 mm²
  const F = S.flow, nx = F.nx, ny = F.ny, seen = new Uint8Array(nx * ny), areas = [], a1 = F.dx * F.dx;
  for (let k = 0; k < nx * ny; k++) if (F.void[k] && !seen[k]) { let n = 0; const st = [k]; seen[k] = 1;
    while (st.length) { const q = st.pop(); n++; const i = q % nx, j = (q - i) / nx;
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = i + di, b = j + dj; if (a < 0 || b < 0 || a >= nx || b >= ny) continue; const r = b * nx + a; if (F.void[r] && !seen[r]) { seen[r] = 1; st.push(r); } } }
    areas.push(n * a1); }
  areas.sort((a, b) => b - a); return areas;
}
// 웹 홈페이지판 ② : 공정 조건 실습실과 같은 표현 (수지 teal, 선단 셀 연한 teal, void orange, bump 윤곽선, 축)
function drawBig() {
  const cv = $('cellBig'); if (!cv || !cv.clientWidth) return;
  const r = devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
  if (cv.width !== Math.round(w * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  const ctx = cv.getContext('2d'); ctx.setTransform(r, 0, 0, r, 0, 0); ctx.clearRect(0, 0, w, h);
  const F = S.flow, nx = F.nx, ny = F.ny, padL = 30, padR = 30, padT = 8, padB = 30;
  const Sz = Math.min(w - padL - padR, h - padT - padB), x0 = padL + (w - padL - padR - Sz) / 2, y0 = padT;
  const img = new ImageData(nx, ny), gl = [26, 38, 50], rs = [31, 122, 122], fr = [140, 197, 194], vo = [217, 130, 43];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i, o = ((ny - 1 - j) * nx + i) * 4, f = F.f[k]; let c;
    if (F.s[k]) c = [85, 91, 102]; else if (F.void[k]) c = vo; else if (f >= 1 - 1e-9) c = rs; else if (f > 1e-6) c = fr.map((x, n) => x + (rs[n] - x) * f * 0.6); else c = gl;
    img.data[o] = c[0]; img.data[o + 1] = c[1]; img.data[o + 2] = c[2]; img.data[o + 3] = 255;
  }
  const off = document.createElement('canvas'); off.width = nx; off.height = ny; off.getContext('2d').putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false; ctx.drawImage(off, x0, y0, Sz, Sz);
  const sc = Sz / 20; ctx.strokeStyle = '#6c9fd6'; ctx.lineWidth = 1.5;
  for (const [cx, cy] of bumpCenters(S.g)) { ctx.beginPath(); ctx.arc(x0 + cx * sc, y0 + Sz - cy * sc, S.g.d / 2 * sc, 0, 7); ctx.stroke(); }
  if (S.xmeas != null && S.dispStart !== null) { ctx.strokeStyle = '#00e5ff'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x0 + S.xmeas * sc, y0); ctx.lineTo(x0 + S.xmeas * sc, y0 + Sz); ctx.stroke(); }
  ctx.strokeStyle = '#8aa0b4'; ctx.lineWidth = 1.5; ctx.strokeRect(x0, y0, Sz, Sz);
  ctx.fillStyle = '#8aa0b4'; ctx.font = '12px sans-serif'; ctx.textAlign = 'center';
  for (let m = 0; m <= 20; m += 5) ctx.fillText(m, x0 + m * sc, y0 + Sz + 15);
  ctx.fillText('x [mm]', x0 + Sz - 22, y0 + Sz + 28);
  ctx.save(); ctx.translate(x0 - 14, y0 + Sz / 2); ctx.rotate(-Math.PI / 2); ctx.fillText('Inlet · 저장부', 0, 0); ctx.restore();
  ctx.save(); ctx.translate(x0 + Sz + 14, y0 + Sz / 2); ctx.rotate(Math.PI / 2); ctx.fillText('Vent', 0, 0); ctx.restore();
}
function drawCell() {
  const cv = $('cellView'), ctx = cv.getContext('2d'), W = cv.width; ctx.clearRect(0, 0, W, W); paintFill(ctx, W);
  const sc = W / 20; ctx.strokeStyle = '#00e5ff'; ctx.lineWidth = 2;
  if (S.xmeas !== null && S.xmeas !== undefined && S.dispStart !== null) { ctx.beginPath(); ctx.moveTo(S.xmeas * sc, 0); ctx.lineTo(S.xmeas * sc, W); ctx.stroke(); }
  if (S.pred && S.dispStart !== null) { ctx.setLineDash([5, 4]); ctx.strokeStyle = '#ffffff'; const xp = S.pred(S.t - S.dispStart) * sc; ctx.beginPath(); ctx.moveTo(xp, 0); ctx.lineTo(xp, W); ctx.stroke(); ctx.setLineDash([]); }
  ctx.fillStyle = '#fff'; const fz = Math.max(11, Math.round(W / 29)); ctx.font = `${fz}px sans-serif`; ctx.fillText('입구(저장부) →', 4, fz + 1); ctx.textAlign = 'right'; ctx.fillText('출구(공기 배출)', W - 4, fz + 1); ctx.textAlign = 'left';
  if ($('cellBig') && document.querySelector('main.big')) drawBig();
  const st = S.flow.stats(), va = voidStats(), unf = Math.max(0, 100 - st.fill * 100 - st.voidPct);
  const pass = S.fillDone ? (st.voidPct <= 3 ? '<span class="ok">합격 (보이드 ≤ 3 %)</span>' : '<span class="bad">불합격 (보이드 > 3 %)</span>') : '판정 대기';
  $('vision').innerHTML = [['영상 상태', `<b>${S.visionState || '-'}</b>`], ['충전 / 미충전 / 보이드', `${fmt(st.fill * 100, 1)} / ${fmt(unf, 1)} / ${fmt(st.voidPct, 2)} %`],
    ['보이드 개수 · 최대 면적', `${va.length} 개 · ${fmt(va[0] || 0, 2)} mm²`], ['소형 보이드 (< 0.5 mm²)', `${va.filter((a) => a < 0.5).length} 개`],
    ['선단 폭 편차', `${fmt(st.xmax - st.xmin, 1)} mm`], ['측정 선단 오차', S.xmeas == null || S.dispStart === null ? '—' : `${fmt(Math.abs(S.xmeas - st.xeq), 2)} mm`], ['품질 판정', pass]]
    .map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');
}

// ======================================================== 차트
class Chart {
  constructor(cv, title, series, yl) { this.cv = cv; this.title = title; this.series = series; this.yl = yl; }
  draw(H) {
    const cv = this.cv, r = devicePixelRatio || 1; if (cv.width !== cv.clientWidth * r) { cv.width = cv.clientWidth * r; cv.height = cv.clientHeight * r; }
    const c = cv.getContext('2d'), W = cv.width, Hh = cv.height, pad = 34 * r; c.clearRect(0, 0, W, Hh);
    c.fillStyle = '#9fb4c7'; c.font = `${11 * r}px sans-serif`; c.fillText(this.title, pad, 13 * r);
    const t = H.t; if (t.length < 2) return; const t0 = t[0], t1 = t[t.length - 1];
    let lo = Infinity, hi = -Infinity; for (const s of this.series) for (const v of H[s.k]) if (Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    if (this.yl) { lo = Math.min(lo, this.yl[0]); hi = Math.max(hi, this.yl[1]); } if (hi - lo < 1e-6) hi = lo + 1;
    const X = (v) => pad + (v - t0) / (t1 - t0 || 1) * (W - pad - 8 * r), Y = (v) => Hh - 16 * r - (v - lo) / (hi - lo) * (Hh - 34 * r);
    c.strokeStyle = '#2a3a4a'; c.beginPath(); c.moveTo(pad, 18 * r); c.lineTo(pad, Hh - 16 * r); c.lineTo(W, Hh - 16 * r); c.stroke();
    c.fillStyle = '#7d93a8'; c.fillText(hi.toFixed(1), 2, 24 * r); c.fillText(lo.toFixed(1), 2, Hh - 18 * r); c.fillText(`${t1.toFixed(0)} s`, W - 40 * r, Hh - 3 * r);
    this.series.forEach((s, si) => { c.strokeStyle = s.c; c.lineWidth = 1.5 * r; c.setLineDash(s.d ? [5 * r, 4 * r] : []); c.beginPath(); let st = false;
      H[s.k].forEach((v, i) => { if (!Number.isFinite(v)) { st = false; return; } st ? c.lineTo(X(t[i]), Y(v)) : c.moveTo(X(t[i]), Y(v)); st = true; }); c.stroke();
      c.setLineDash([]); c.fillStyle = s.c; c.fillText(s.n, pad + 6 * r + si * 70 * r, 26 * r); });
  }
}
let charts;
function readout() {
  const st = S.flow.stats(), p = S.plant;
  const rows = [['셀 온도 (센서)', `${fmt(p.Ts)} °C`], ['히터 블록 온도', `${fmt(p.Th)} °C`], ['히터 출력 · 누적 에너지', `${fmt(S.P)} W · ${fmt(S.E, 3)} Wh`], ['점도 μ(T)', `${fmt(viscosity(p.Tc) * 1000, 1)} mPa·s`],
    ['공급 명령 / 토출', `${fmt(S.Qcmd, 1)} / ${fmt(S.Qsup, 2)} µL/min`], ['저장부 잔량', `${fmt(S.V, 1)} µL`], ['시린지 축력', `${fmt(S.syr.force, 2)} N`],
    ['선단 (실제/측정)', `${fmt(st.xeq)} / ${S.xmeas == null ? '정지' : fmt(S.xmeas)} mm`], ['충전 시간', S.tFill ? `${fmt(S.tFill)} s` : '—'], ['공급 제한', S.flow.starved ? '<span class="warn">예 (저장부 고갈)</span>' : '아니오'],
    ['고장 / 1차 원인', S.sup.latched.length ? `<span class="bad">${S.sup.latched.map((k) => FAULTS[k]).join(', ')}${S.sup.root ? ' / ' + FAULTS[S.sup.root] : ''}</span>` : '<span class="ok">없음</span>']];
  $('readout').innerHTML = rows.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');
  $('simtime').textContent = `t = ${S.t.toFixed(1)} s`; const se = $('state'); se.textContent = S.sup.state; se.className = 'pill st ' + S.sup.state;
  const cyc = S.tCycle ?? (S.tStart != null ? S.t - S.tStart : null);
  const K = [['상태', S.sup.state, 'st ' + S.sup.state], ['셀 온도', `${fmt(p.Ts, 2)} °C`, Math.abs(p.Ts - S.c.Tset) < 0.5 ? 'g' : ''], ['설정', `${S.c.Tset} °C`, ''], ['히터', `${fmt(S.P, 1)} W`, ''],
    ['충전률', `${fmt(st.fill * 100, 1)} %`, S.fillDone ? 'g' : ''], ['보이드', `${fmt(st.voidPct, 2)} %`, st.voidPct > 3 ? 'r' : ''], ['선단 (영상)', S.xmeas == null ? '정지' : `${fmt(S.xmeas, 2)} mm`, ''],
    ['저장부', `${fmt(S.V, 1)} µL`, S.V < 10 && S.dispStart !== null ? 'y' : ''], ['토출', `${fmt(S.Qsup, 1)} µL/min`, ''], ['사이클', cyc == null ? '—' : `${fmt(cyc, 1)} s`, ''],
    ['고장', S.sup.latched.length ? FAULTS[S.sup.root || S.sup.latched[0]] : '없음', S.sup.latched.length ? 'r' : 'g']];
  $('kpi').innerHTML = K.map(([a, b, c]) => `<div class="k ${c}"><span>${a}</span><b>${b}</b></div>`).join('');
  if ($('bigFill')) {   // 웹 홈페이지판: 셀 충전률을 크게
    const PH = { POWER_ON: '전원 인가', SELF_TEST: '자가진단', IDLE: '대기 · START 를 누르세요', PREHEAT: '예열 중', STABLE: '온도 안정', PRIMING: '프라이밍 (첫 토출 전)', DISPENSING: '충전 중', DONE: '충전 완료', FAULT: '고장 정지' };
    const fp = st.fill * 100; $('bigFill').textContent = `${fmt(fp, 1)} %`; $('bigBar').style.width = `${Math.min(100, fp)}%`;
    $('bigPhase').textContent = PH[S.sup.state] || S.sup.state;
    $('bigMeta').textContent = S.dispStart != null ? `충전 시작 후 ${fmt(S.t - S.dispStart, 1)} s · 전체 t = ${fmt(S.t, 1)} s` : `t = ${fmt(S.t, 1)} s · 셀 ${fmt(p.Ts, 1)} / ${S.c.Tset} °C`;
    $('bigStats').innerHTML = [['선단 위치', `${fmt(st.xeq, 1)} / 20 mm`], ['보이드', `${fmt(st.voidPct, 2)} %`], ['저장부', `${fmt(S.V, 0)} µL`], ['충전 시간', S.tFill ? `${fmt(S.tFill, 1)} s` : '—']]
      .map(([a, b]) => `<div><span>${a}</span><b>${b}</b></div>`).join('');
  }
}

// ======================================================== 실습 안내 (실습 모드)
const STEPS = [['POWER_ON', '전원 인가 → 자가진단 (자동)'], ['IDLE', '조건을 확인하고 START'], ['PREHEAT', '예열: 설정 ±0.3 °C 10 s 유지까지 대기'], ['PRIMING', '프라이밍: 첫 토출까지 고속 공급 후 예측 제동'],
  ['DISPENSING', '충전: 선단·보이드를 관찰, 1D 예측선과 비교'], ['DONE', '완료: CSV 저장, 실험표에 기록'], ['FAULT', '고장: 원인 제거 → RESET 누름(해제 시 상승에지) → 새 START']];
function renderGuide() {
  if (!S) return; const st = S.sup.state === 'SELF_TEST' ? 'POWER_ON' : S.sup.state === 'STABLE' ? 'PREHEAT' : S.sup.state;
  $('guide').innerHTML = MODE !== 'practice' ? '' : `<h3>실습 안내 (Guided Steps)</h3><ol class="steps">${STEPS.map(([k, t]) => `<li class="${k === st ? 'now' : ''}">${t}</li>`).join('')}</ol>`;
}
function setMode(m) {
  MODE = m; document.querySelectorAll('#modeSeg button').forEach((b) => b.classList.toggle('on', b.dataset.mode === m));
  $('faultBox').style.display = m === 'practice' ? '' : 'none'; document.body.classList.toggle('op', m === 'operation'); renderGuide();
  if (S) logMsg(m === 'practice' ? '실습 모드: 단계 안내·고장 주입 표시' : '운전 모드: 작업자 화면 (고장 주입 숨김)');
}

// ======================================================== 학생 실험 A–D
const PLAIN = (gap) => ({ gap, array: 'plain', d: 0.8, pitch: 2, L: 20, W: 20, margin: 1 });
const EXPS = {
  A: { title: '실험 A: 간극에 따른 충전 시간', desc: '45 °C, 25 µL/min, 저장량 225 µL, Plain 셀에서 간극만 100/200/300 µm 로 바꾼다. 간극이 작으면 모세관압(∝1/h)은 커지지만 유동 컨덕턴스(∝h³)는 더 크게 줄어든다. 충전 시간 t ≈ 6μL²/(h²P_c) ∝ 1/h.',
    cases: [100, 200, 300].map((g) => ({ label: `${g} µm`, g: PLAIN(g), T: 45, Q: 25, V0: 225 })) },
  B: { title: '실험 B: 온도에 따른 점도와 충전', desc: '200 µm Plain, 25 µL/min, 225 µL. 온도 35/45/55/65 °C. Arrhenius 점도 μ(T) 가 줄어들면 x² 기울기 = h²P_c/(6μ) 가 커진다.',
    cases: [35, 45, 55, 65].map((T) => ({ label: `${T} °C`, g: PLAIN(200), T, Q: 25, V0: 225 })) },
  C: { title: '실험 C: 초기 저장량·공급량과 공급 부족', desc: '200 µm, 45 °C. 저장량 225/65 µL × 공급 1/25 µL/min. 저장량이 셀 체적(80 µL)보다 작으면 충전 속도가 공급 유량에 묶인다(공급 제한).',
    cases: [[225, 25], [225, 1], [65, 25], [65, 1]].map(([V0, Q]) => ({ label: `${V0} µL / ${Q} µL/min`, g: PLAIN(200), T: 45, Q, V0 })) },
  D: { title: '실험 D: 영상 추적 실패와 안전 시스템', desc: '실습 모드에서 공급(DISPENSING) 중 "카메라 가림(마커)"을 체크한다. 2.0 은 0.2 s 동안 직전 정합을 유지한 뒤 출력을 멈추고 VISION 보호정지로 전환한다. 1.0 로직으로 바꿔 같은 조작을 하면 잘못된 선단값을 계속 출력한다. 이어서 "가드 채널 지락"을 체크해 2.0 의 2채널 불일치 검출(0.1 s)을 확인한다.', cases: [] },
  E: { title: '실험 E: 범프 배열 비교와 최적화 셀', desc: '100 µm, 45 °C, 공급 충분. Plain / Inline(CAD) / Staggered(CAD) / Optimized 셀의 충전 시간과 보이드를 비교한다. 최적화 셀은 다목적 최적화(충전 시간·보이드·선단 비대칭)에서 고른 배열이다.',
    cases: [['Plain', PLAIN(100)], ['Inline (CAD)', { ...PLAIN(100), array: 'inline', d: 1.3, pitch: 3.5, hb: 65, centers: cadCenters('inline') }], ['Staggered (CAD)', { ...PLAIN(100), array: 'staggered', d: 1.3, pitch: 3.5, hb: 65, centers: cadCenters('staggered') }],
      ['Optimized', { ...PLAIN(100), array: OPT.array, d: OPT.d_mm, pitch: OPT.pitch_mm, hb: OPT.h_b_um }]].map(([label, g]) => ({ label, g, T: 45, Q: 100, V0: 300 })) },
};
function runCase(cs) { // 헤드리스: 공급 시작부터 충전 완료까지 (예열 제외, 온도 일정)
  const fl = new HS2DFast(cs.g, { dx: 0.4, thetaSigma: 6, seed: 7 }); let V = cs.V0, t = 0, guard = 0;
  while (!fl.done && t < 3600 && guard++ < 200000) { const r = fl.step(cs.T, V, cs.Q, 5.0); V = Math.max(0, V + (cs.Q - r.Qcell) * r.dt / 60); t += r.dt; if (r.dt === 0) break;
    const st = fl.stats(); if (st.fill + st.voidPct / 100 >= 0.999) break; }
  const st = fl.stats(); return { t, void: st.voidPct, starved: fl.starved };
}
function renderExp(key = 'A') {
  const E = EXPS[key], el = $('tab-exp');
  el.innerHTML = `<div>${Object.keys(EXPS).map((k) => `<button data-exp="${k}" class="${k === key ? 'on' : ''}">실험 ${k}</button>`).join(' ')}</div><h3>${E.title}</h3><p>${E.desc}</p>` +
    (E.cases.length ? `<table class="t"><tr><th>조건</th><th>① 내 예측 충전시간 [s]</th><th>② 시뮬레이션 [s]</th><th>오차</th><th>보이드 [%]</th><th>공급 제한</th></tr>` +
      E.cases.map((c, i) => `<tr><td>${c.label}</td><td><input id="pred${i}" type="number" style="width:80px"></td><td id="sim${i}">—</td><td id="err${i}">—</td><td id="vd${i}">—</td><td id="sv${i}">—</td></tr>`).join('') +
      `</table><p><button id="runExp">③ 시뮬레이션 실행</button> <button id="csvExp">④ CSV 저장</button> <span class="small">예측을 먼저 적고 실행하세요. 결과는 2D Hele-Shaw 솔버(0.4 mm 격자)의 계산값입니다.</span></p><canvas id="expChart" style="width:100%;height:180px"></canvas>` : '');
  el.querySelectorAll('[data-exp]').forEach((b) => b.onclick = () => renderExp(b.dataset.exp));
  if (!E.cases.length) return;
  const res = [];
  $('runExp').onclick = () => { $('runExp').textContent = '계산 중…'; setTimeout(() => {
    applyFluid(cond());
    E.cases.forEach((c, i) => { const r = runCase(c); res[i] = r; const p = +$('pred' + i).value; $('sim' + i).textContent = r.t.toFixed(2);
      $('err' + i).textContent = p ? `${((p - r.t) / r.t * 100).toFixed(1)} %` : '—'; $('vd' + i).textContent = r.void.toFixed(2); $('sv' + i).textContent = r.starved ? '예' : '아니오'; });
    $('runExp').textContent = '③ 시뮬레이션 실행'; drawExpChart(E, res); window.TF.expDone = key; }, 30); };
  $('csvExp').onclick = () => download(`experiment_${key}.csv`, ['condition,prediction_s,simulated_s,void_pct,starved', ...E.cases.map((c, i) => `${c.label},${$('pred' + i).value},${res[i]?.t?.toFixed(3) ?? ''},${res[i]?.void?.toFixed(3) ?? ''},${res[i]?.starved ?? ''}`)].join('\n'));
}
function drawExpChart(E, res) {
  const cv = $('expChart'), r = devicePixelRatio || 1; cv.width = cv.clientWidth * r; cv.height = cv.clientHeight * r; const c = cv.getContext('2d'), W = cv.width, H = cv.height;
  const mx = Math.max(...res.map((x) => x.t), ...E.cases.map((_, i) => +$('pred' + i).value || 0)) * 1.1, bw = W / (E.cases.length * 3);
  c.font = `${11 * r}px sans-serif`;
  E.cases.forEach((cs, i) => { const x = (i * 3 + 0.5) * bw, p = +$('pred' + i).value || 0;
    c.fillStyle = '#7d93a8'; c.fillRect(x, H - 20 * r - (p / mx) * (H - 30 * r), bw * 0.9, (p / mx) * (H - 30 * r));
    c.fillStyle = '#3fb6ff'; c.fillRect(x + bw, H - 20 * r - (res[i].t / mx) * (H - 30 * r), bw * 0.9, (res[i].t / mx) * (H - 30 * r));
    c.fillStyle = '#dbe6ef'; c.fillText(cs.label, x, H - 5 * r); });
  c.fillStyle = '#7d93a8'; c.fillText('회색=예측, 파랑=시뮬레이션', 6, 14 * r);
}
function download(name, text) { window.TF.lastDownload = { name, text }; const body = '\ufeff' + text;
  // 웹 게시본(claude.ai artifact): 플랫폼 downloads 기능으로 저장. 그 밖(파일로 연 HTML)은 일반 다운로드
  const fallback = () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([body], { type: 'text/csv' })); a.download = name; a.click();
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(() => logMsg(`${name}: CSV 를 클립보드에도 복사했습니다`)).catch(() => {}); };
  const host = window.claude && window.claude.use ? window.claude.use('downloads') : null;
  if (!host) return fallback();
  host.then((d) => { if (!d) return fallback(); return d.save({ filename: name, data: body }).then(() => logMsg(`${name} 저장`), (e) => {
    if (e && e.code === 'declined') logMsg(`${name}: 저장을 취소했습니다`); else fallback(); }); }).catch(fallback); }

// ======================================================== 1.0 / 2.0 비교 (현재 조건)
function thermalRun(v2, c, noise) {
  const pl = new MidtermPlant(micaGain(c.mica)); pl.Tamb = c.Tamb; const ctl = v2 ? new FilteredModelFollowPI() : new LegacyPI(); const T = [], P = [];
  let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(2 * Math.PI * rnd());
  for (let s = 0; s <= 1500; s++) { const y = pl.T; T.push(y); const u = ctl.update(c.Tset, y + (noise ? 0.12 * gauss() : 0), 1, pl); P.push(u); pl.step(u, 1); }
  let settle = null; for (let i = 0; i + 60 < T.length; i++) { let ok = true; for (let k = i; k < i + 60; k++) if (Math.abs(T[k] - c.Tset) > 0.5) { ok = false; break; } if (ok) { settle = i; break; } }
  const tail = T.slice(-300); const os = Math.max(0, Math.max(...T) - c.Tset);
  return { settle, os, ripple: Math.max(...tail) - Math.min(...tail), E: P.slice(0, (settle ?? 1500) + 1).reduce((a, b) => a + b, 0) / 3600, Phold: P.slice(-300).reduce((a, b) => a + b, 0) / 300 };
}
function supplyRun(v2, Q) {
  const m = new Motion(v2, v2); m.run(Q, 30); const first = m.first; const m2 = new Motion(v2, v2); const T = 300; m2.run(Q, T);
  return { first, over: m2.volume - Q * T / 60, overPct: (m2.volume - Q * T / 60) / (Q * T / 60) * 100 };
}
function renderCmp() {
  $('tab-cmp').innerHTML = `<p>현재 공정 조건에서 선행 모델(1.0)과 최종 설계(2.0)를 같은 모델로 계산해 비교합니다. 1.0 은 PI 제어·예압 없는 이송·Plain 셀, 2.0 은 필터 적용 모델추종 PI·예압 너트 + 축력 프라이밍 + 예측 제동·현재 선택한 셀입니다.</p>
    <button id="cmpRun">비교 계산</button> <button id="cmpCsv">CSV 저장</button><div id="cmpOut"></div>`;
  let rows = [];
  $('cmpRun').onclick = () => { $('cmpOut').textContent = '계산 중…'; setTimeout(() => {
    const c = cond(); applyFluid(c); const g2 = geomOf(c);
    const a = thermalRun(false, c, false), b = thermalRun(true, c, false), an = thermalRun(false, c, true), bn = thermalRun(true, c, true);
    const sa = supplyRun(false, Math.max(1, c.Q)), sb = supplyRun(true, Math.max(1, c.Q));
    const fa = runCase({ g: PLAIN(c.gap), T: c.Tset, Q: c.Q, V0: c.V0 }), fb = runCase({ g: g2, T: c.Tset, Q: c.Q, V0: c.V0 });
    rows = [['예열 정착 시간 (±0.5 °C, 60 s)', 's', a.settle, b.settle, 0], ['오버슈트', '°C', a.os, b.os, 3], ['센서 잡음 리플 (p-p, σ 0.12 °C)', '°C', an.ripple, bn.ripple, 3],
      ['예열 에너지', 'Wh', a.E, b.E, 3], ['유지 전력', 'W', a.Phold, b.Phold, 2], ['첫 토출 시간', 's', sa.first, sb.first, 2], [`토출 오차 (300 s, ${Math.max(1, c.Q)} µL/min)`, '%', sa.overPct, sb.overPct, 3],
      ['충전 시간 (예열 제외)', 's', fa.t, fb.t, 2], ['보이드 면적률', '%', fa.void, fb.void, 2], ['사이클 (예열+충전)', 's', (a.settle ?? NaN) + fa.t, (b.settle ?? NaN) + fb.t, 1]];
    $('cmpOut').innerHTML = `<table class="t"><tr><th>항목</th><th>단위</th><th>1.0 선행 모델</th><th>2.0 최종</th><th>변화</th></tr>` +
      rows.map(([n, u, x, y, d]) => `<tr><td>${n}</td><td>${u}</td><td>${fmt(x, d)}</td><td>${fmt(y, d)}</td><td>${Number.isFinite(x) && Number.isFinite(y) && Math.abs(x) > 1e-9 ? fmt((y - x) / Math.abs(x) * 100, 1) + ' %' : '—'}</td></tr>`).join('') + '</table><p class="small">모두 모델 계산값(시뮬레이션)입니다. 셀: 1.0 = Plain, 2.0 = ' + cellName(c) + '</p>';
    window.TF.cmpRows = rows; }, 30); };
  $('cmpCsv').onclick = () => download('compare_v1_v2.csv', ['item,unit,v1,v2', ...rows.map((r) => `${r[0]},${r[1]},${r[2]},${r[3]}`)].join('\n'));
}

// ======================================================== 공정 조건 추천 (제약을 바꾸면 즉시 재계산)
function recommendJS(C) {
  const all = D.recAll || [], rows = [];
  for (const r of all) {
    const reasons = []; const tf = r.t_fill_s, cyc = r.cycle_s;
    if (r.T_C > C.T_max) reasons.push(`온도 ${r.T_C}°C > 상한 ${C.T_max}`);
    if (r.Q_uLmin > C.Q_max) reasons.push('유량 상한 초과');
    if (r.void_pct > C.void_max) reasons.push(`보이드 ${r.void_pct}% > ${C.void_max}%`);
    if (tf == null) reasons.push('시간 내 미충전 (공급 부족)');
    if (r.starved) reasons.push('저장부 고갈로 공급 제한 충전');
    if (r.resin_uL > C.resin_max) reasons.push(`수지 ${r.resin_uL} µL > ${C.resin_max}`);
    if (r.base_reject && /셀 체적/.test(r.base_reject)) reasons.push('초기 저장량 < 셀 체적 (공급 의존)');
    if (cyc != null && cyc > C.cycle_max && !reasons.length) reasons.push('사이클 시간 초과');
    rows.push({ ...r, ok: !reasons.length, why: reasons.join('; ') });
  }
  const feas = rows.filter((r) => r.ok).sort((a, b) => Math.round(a.cycle_s / 10) - Math.round(b.cycle_s / 10) || a.void_pct - b.void_pct || a.resin_uL - b.resin_uL);
  return { rows, feas };
}
function renderRec() {
  const el = $('tab-rec');
  el.innerHTML = `<p>사용자 제약을 바꾸면 사전 계산된 후보 ${(D.recAll || []).length}개(온도 4 × 간극 3 × 유량 5 × 저장량 3 × 셀 2, 2D 유동·예열 모델)에서 즉시 다시 고릅니다. 정의 범위: 온도 상한 35–65 °C, 보이드 상한 0.5–10 %, 수지 상한 70–400 µL, 사이클 상한 30–900 s.</p>
  <div class="recin"><label>보이드 상한 [%] <input id="rcVoid" type="number" value="3" step="0.5" min="0.5" max="10"></label><label>온도 상한 [°C] <input id="rcT" type="number" value="65" step="5" min="35" max="65"></label>
  <label>수지 상한 [µL] <input id="rcRes" type="number" value="260" step="10" min="70" max="400"></label><label>사이클 상한 [s] <input id="rcCyc" type="number" value="900" step="10" min="30" max="900"></label>
  <label>유량 상한 [µL/min] <input id="rcQ" type="number" value="100" step="5" min="1" max="100"></label><button id="rcRun">추천 계산</button> <button id="rcApply">추천 조건을 장비에 적용</button> <button id="rcCsv">CSV</button></div><div id="rcOut"></div>
  <h3>범프 배열 최적화 결과</h3><p>CAD 기준 ${D.bump?.baseline?.label ?? ''}: 충전 ${fmt(D.bump?.baseline?.t_fill_s)} s, 보이드 ${fmt(D.bump?.baseline?.void_pct)} %, 선단 비대칭 ${fmt(D.bump?.baseline?.skew_mm)} mm →
  최적화 셀 <b>${OPT.label}</b>: 충전 ${fmt(OPT.t_fill_s)} s, 보이드 ${fmt(OPT.void_pct)} %, 비대칭 ${fmt(OPT.skew_mm)} mm (범프 ${OPT.n_bumps}개, 25개 이상 제약). 셀 종류에서 "Optimized" 로 바로 운전할 수 있습니다.</p>`;
  let best = null, res = null;
  const run = () => {
    const C = { void_max: +$('rcVoid').value, T_max: +$('rcT').value, resin_max: +$('rcRes').value, cycle_max: +$('rcCyc').value, Q_max: +$('rcQ').value };
    res = recommendJS(C); best = res.feas[0] || null; window.TF.rec = { C, best, n: res.feas.length };
    const T = (rs) => `<table class="t"><tr><th>T [°C]</th><th>간극</th><th>유량</th><th>저장량</th><th>셀</th><th>보이드 %</th><th>예열 s</th><th>충전 s</th><th>사이클 s</th><th>수지 µL</th></tr>` +
      rs.map((r) => `<tr><td>${r.T_C}</td><td>${r.gap_um}</td><td>${r.Q_uLmin}</td><td>${r.V0_uL}</td><td>${r.array === 'best' ? 'Optimized' : 'Inline (CAD)'}</td><td>${r.void_pct}</td><td>${r.t_preheat_s}</td><td>${fmt(r.t_fill_s)}</td><td>${fmt(r.cycle_s, 1)}</td><td>${r.resin_uL}</td></tr>`).join('') + '</table>';
    if (!best) { const cnt = {}; res.rows.forEach((r) => r.why.split('; ').forEach((w) => { if (w) { const k = w.split(' ')[0]; cnt[k] = (cnt[k] || 0) + 1; } }));
      $('rcOut').innerHTML = `<p class="bad">만족하는 조건이 없습니다 (가능해 0 / ${res.rows.length}). 가장 많이 걸린 제약: ${Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, n]) => `${k} ${n}건`).join(', ')}. 제약을 완화하거나 셀 설계를 바꿔야 합니다.</p>`; return; }
    $('rcOut').innerHTML = `<h3>추천 조건 (${res.feas.length}/${res.rows.length} 조건이 제약 만족)</h3>${T([best])}<p>제약을 만족하는 조건 중 사이클 시간(예열 ${best.t_preheat_s} s + 충전 ${fmt(best.t_fill_s)} s)이 가장 짧고, 같은 시간대에서 보이드 ${best.void_pct} % 로 가장 낮습니다. 저장량 ${best.V0_uL} µL 은 셀 체적보다 커서 공급 부족 없이 모세관력만으로 충전됩니다.</p><h3>차순위 9개</h3>${T(res.feas.slice(1, 10))}` +
      `<h3>탈락 예시</h3><table class="t"><tr><th>조건</th><th>사유</th></tr>${res.rows.filter((r) => !r.ok).slice(0, 6).map((r) => `<tr><td>${r.T_C} °C, ${r.gap_um} µm, ${r.Q_uLmin} µL/min, ${r.V0_uL} µL, ${r.array === 'best' ? 'Optimized' : 'Inline'}</td><td class="bad">${r.why}</td></tr>`).join('')}</table>`;
  };
  $('rcRun').onclick = run; ['rcVoid', 'rcT', 'rcRes', 'rcCyc', 'rcQ'].forEach((k) => { $(k).onchange = run; }); run();
  $('rcApply').onclick = () => { if (!best) return; $('gap').value = best.gap_um; $('arr').value = best.array === 'best' ? 'optimized' : 'inline'; $('tset').value = best.T_C; $('q').value = best.Q_uLmin; $('v0').value = best.V0_uL;
    newSim(); logMsg(`추천 조건 적용: ${best.T_C} °C, ${best.gap_um} µm, ${best.Q_uLmin} µL/min, ${best.V0_uL} µL, ${best.array === 'best' ? 'Optimized' : 'Inline'} → START 를 누르세요`); };
  $('rcCsv').onclick = () => res && download('recommendation.csv', ['T_C,gap_um,Q_uLmin,V0_uL,cell,void_pct,t_preheat_s,t_fill_s,cycle_s,resin_uL,feasible,reason', ...res.rows.map((r) => [r.T_C, r.gap_um, r.Q_uLmin, r.V0_uL, r.array, r.void_pct, r.t_preheat_s, r.t_fill_s ?? '', r.cycle_s ?? '', r.resin_uL, r.ok, `"${r.why}"`].join(','))].join('\n'));
}

// ======================================================== Python 정밀 계산 / 모델 설명
function renderPy() {
  $('tab-py').innerHTML = `<p><b>정밀 모드</b>는 <code>Start_Precision_Mode.bat</code> (또는 <code>python Application/server.py</code>) 로 실행했을 때 동작합니다. 이 경우 아래 버튼이 로컬 Python 솔버(<code>thermoflow.hs2d</code>, 0.25 mm 격자)를 직접 호출해 현재 조건을 다시 계산합니다. HTML 만 열었을 때는 브라우저 내 JS 솔버(0.4 mm 격자)만 사용합니다.</p>
  <p>연결 상태: <b id="pyStat">확인 중…</b></p><button id="pyRun">현재 조건을 Python 솔버로 정밀 계산</button><pre id="pyOut" class="small"></pre>`;
  if (location.protocol === 'file:') { $('pyStat').innerHTML = '<span class="warn">단독 HTML 모드 (정밀 계산 비활성) — Start_Precision_Mode.bat 으로 실행하면 연결됩니다</span>'; $('pyRun').disabled = true; return; }
  fetch('/api/ping').then((r) => r.json()).then((j) => { $('pyStat').innerHTML = `<span class="ok">정밀 모드 연결됨 (Python ${j.python}, numpy ${j.numpy})</span>`; window.TF.py = true; })
    .catch(() => { $('pyStat').innerHTML = '<span class="warn">단독 HTML 모드 (정밀 계산 비활성)</span>'; });
  $('pyRun').onclick = async () => { const c = cond(), g = geomOf(c); $('pyOut').textContent = '계산 중… (셀 종류에 따라 수십 초–수 분)';
    try { const r = await fetch(`/api/hs2d?gap=${c.gap}&array=${g.array}&cell=${c.cell}&d=${g.d}&p=${g.pitch}&hb=${g.hb ?? ''}&T=${c.Tset}&Q=${c.Q}&V0=${c.V0}&mu45=${c.mu45}&B=${c.B}&theta=${c.theta}`);
      const j = await r.json(); window.TF.pyResult = j; const js = runCase({ g, T: c.Tset, Q: c.Q, V0: c.V0 });
      $('pyOut').textContent = JSON.stringify(j, null, 2) + `\n\n브라우저 JS (0.4 mm): 충전 ${js.t.toFixed(2)} s, 보이드 ${js.void.toFixed(2)} %`; }
    catch (e) { $('pyOut').textContent = 'Python 서버에 연결할 수 없습니다 (단독 HTML 모드). Start_Precision_Mode.bat 으로 실행하세요.'; } };
}
function renderAbout() {
  $('tab-about').innerHTML = `<p><b>가상 실험실 (Virtual Laboratory)</b>: 실물 장비와 연결되지 않으며, 모든 값은 모델 계산(시뮬레이션)입니다.</p>
  <ul><li><b>유동</b>: 깊이평균 Hele-Shaw (q = −h³/12μ ∇p, ∇·q = 0), 선단 p = −2γcosθ/h, 젖음 불균일 σθ = 6°, 출구와 끊긴 미충전 영역 = 보이드(상부 투영 면적). 부분 높이 범프 위는 국부 간극 h − h_b 로 흐름.</li>
  <li><b>점도</b>: Arrhenius μ(T) = μ₄₅·exp[B(1/T − 1/318.15 K)], 기본 μ₄₅ = 54.3 mPa·s, B = 2811 K (선행 모델 충전시간에서 보정). 유체 물성 입력으로 바꿀 수 있음.</li>
  <li><b>열</b>: 선행 모델 실험 응답에 맞춘 2극 플랜트 (이득 3.445 / 0.320 °C/W, 시정수 226 / 3598 s). 마이카 6 mm 는 셀 열해석(유지 전력 비)으로 이득을 보정. 2.0 제어 = 모델추종 2-DOF PI + 모델역산 피드포워드 + back-calculation anti-windup + 피드백 저역통과 필터(τ 4 s).</li>
  <li><b>공급</b>: 스테퍼(1/16 µstep)–리드스크루–백래시–축강성 600 N/mm–정지/운동 마찰 모델. 2.0 은 예압 너트(백래시 0.005 mm), 축력 기반 고속 프라이밍과 예측 제동. 시린지는 개방 저장부만 채우며 셀로 강제 압입하지 않음.</li>
  <li><b>안전</b>: 래치 + 감시형 리셋(해제 후 상승에지), 복귀 후 새 START, 전원 복귀 후 자동 재기동 금지, 복합 고장 1차 원인 진단, 커버 가드 2채널 역상 입력 불일치 검출 (최종 개선 제어회로).</li>
  <li><b>한계</b>: 범프 측벽 메니스커스 고정, 관성, 경화 반응, 실제 카메라 광학은 포함하지 않습니다. 하드웨어는 제작·인증되지 않았습니다.</li></ul>`;
}

// ======================================================== UI 연결 & 루프
function bindUI() {
  $('btnApply').onclick = newSim; $('ver').onchange = newSim;
  $('resin').onchange = () => { const r = RESINS[$('resin').value]; if (r) { $('mu45').value = r[0].toFixed(1); $('bact').value = r[1]; $('theta').value = r[2]; } };
  ['mu45', 'bact', 'theta'].forEach((k) => $(k).addEventListener('input', () => { $('resin').value = 'custom'; }));
  $('btnStart').onclick = () => { S.in.start = true; };
  $('btnEstop').onclick = () => { S.in.estop = !S.in.estop; $('btnEstop').classList.toggle('on', S.in.estop); $('btnEstop').textContent = S.in.estop ? 'E-STOP 해제' : 'E-STOP'; logMsg(S.in.estop ? 'E-STOP 눌림' : 'E-STOP 해제'); };
  const rb = $('btnReset'); const rOn = () => { S.in.reset = true; rb.classList.add('on'); }, rOff = () => { S.in.reset = false; rb.classList.remove('on'); };
  rb.addEventListener('pointerdown', rOn); rb.addEventListener('pointerup', rOff); rb.addEventListener('pointerleave', rOff);
  $('btnLid').onclick = () => { S.in.lid = !S.in.lid; $('btnLid').textContent = S.in.lid ? '커버 닫기' : '커버 열기'; logMsg(S.in.lid ? '커버 열림' : '커버 닫힘'); };
  document.querySelectorAll('[data-f]').forEach((cb) => cb.onchange = () => { S.faults[cb.dataset.f] = cb.checked; if (cb.dataset.f === 'fan') S.faults.fanT = S.t; logMsg(`고장 주입: ${cb.parentElement.textContent.trim()} = ${cb.checked ? 'ON' : 'OFF'}`); });
  document.querySelectorAll('#tabs nav button').forEach((b) => b.onclick = () => { document.querySelectorAll('#tabs nav button').forEach((x) => x.classList.toggle('on', x === b)); document.querySelectorAll('.tab').forEach((x) => x.classList.toggle('on', x.id === 'tab-' + b.dataset.tab)); });
  document.querySelectorAll('#modeSeg button').forEach((b) => b.onclick = () => setMode(b.dataset.mode));
  document.querySelectorAll('#views button').forEach((b) => b.onclick = () => { const [p, t] = VIEWS[b.dataset.view]; camera.position.set(...p); controls.target.set(...t); controls.update(); });
  $('btnCsv').onclick = () => download('thermoflow_run.csv', ['t_s,state,T_set_C,T_cell_C,P_heater_W,E_heater_Wh,x_true_mm,x_meas_mm,fill_pct,void_pct,V_res_uL,Q_cmd_uLmin,Q_supply_uLmin,faults', ...S.csv.map((r) => r.join(','))].join('\n'));
}
let last = performance.now();
function loop(now) {
  const dtw = Math.min(0.1, (now - last) / 1000); last = now; const sp = +$('speed').value;
  let simDt = dtw * sp; const h = 0.05; while (simDt > 1e-9) { const d = Math.min(h, simDt); tick(d); simDt -= d; }
  update3D(); drawCell(); readout(); charts.forEach((c) => c.draw(S.hist));
  requestAnimationFrame(loop);
}
if ($('bigStart')) $('bigStart').onclick = () => $('btnStart').click();
if ($('layoutSeg')) {   // 화면 배치 전환: ① 기존 콘솔 / ② 셀 충전 크게 (#cell 로 바로 열기)
  const setLay = (m) => { document.querySelector('main').classList.toggle('big', m === 'big'); $('layoutSeg').querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.lay === m));
    if (location.hash !== (m === 'big' ? '#cell' : '')) history.replaceState(null, '', m === 'big' ? '#cell' : location.pathname + location.search); if (S) drawCell(); };
  $('layoutSeg').querySelectorAll('button').forEach((b) => b.onclick = () => setLay(b.dataset.lay));
  new ResizeObserver(() => { if (S && document.querySelector('main.big')) drawBig(); }).observe($('cellBig'));
  setLay(location.hash === '#cell' ? 'big' : 'classic');
}
window.TF = { parts: () => parts3D, get S() { return S; }, newSim, tick, runCase, EXPS, recommendJS, selectPart, setMode, thermalRun, supplyRun,
  view: (p, t) => { camera.position.set(...p); controls.target.set(...t); controls.update(); }, advance: (sec) => { for (let k = 0; k < sec / 0.05; k++) tick(0.05); } };
addEventListener('DOMContentLoaded', () => {
  charts = [new Chart($('chT'), '셀 온도 [°C] / 설정', [{ k: 'T', c: '#ffb347', n: '셀 온도' }, { k: 'Tset', c: '#888', n: '설정', d: 1 }], [20, 70]),
    new Chart($('chP'), '히터 출력 [W]', [{ k: 'P', c: '#ff6b6b', n: '히터' }], [0, 30]),
    new Chart($('chX'), '선단 위치 [mm]', [{ k: 'x', c: '#38d39f', n: '실제(2D)' }, { k: 'xmeas', c: '#00e5ff', n: '영상' }, { k: 'xpred', c: '#fff', n: '1D 예측', d: 1 }], [0, 20]),
    new Chart($('chF'), '충전률 [%] · 저장부 [µL]', [{ k: 'fill', c: '#f0b429', n: '충전률' }, { k: 'V', c: '#c084fc', n: '저장부' }, { k: 'voidp', c: '#ff3b3b', n: '보이드' }], [0, 100])];
  bindUI(); init3D(); setMode('practice'); newSim(); renderExp('A'); renderCmp(); renderRec(); renderPy(); renderAbout(); requestAnimationFrame(loop);
});

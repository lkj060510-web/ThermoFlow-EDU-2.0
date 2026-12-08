import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { HS2D, MidtermPlant, LegacyPI, ModelFollowPI, FilteredModelFollowPI, Motion, Supervisor, FAULTS, viscosity, bumpCenters, cadCenters } from './physics.js';

const D = window.TF_DATA || {};
const $ = (id) => document.getElementById(id);
const fmt = (v, n = 2) => (v === null || v === undefined || Number.isNaN(v)) ? '—' : (+v).toFixed(n);

// ======================================================== 시뮬레이션 상태
let S = null;
function cond() {
  return { gap: +$('gap').value, array: $('arr').value, d: +$('bd').value, pitch: +$('bp').value, Tset: Math.min(65, Math.max(25, +$('tset').value)),
    Q: Math.min(100, Math.max(0, +$('q').value)), V0: Math.max(0, +$('v0').value), mica: +$('mica').value, v2: $('ver').value === '2' };
}
function newSim() {
  const c = cond();
  const g = { gap: c.gap, array: c.array, d: c.d, pitch: c.pitch, L: 20, W: 20, margin: 1, hb: c.array === 'plain' ? null : 65 };
  if (g.array !== 'plain' && g.d >= 0.95 * g.pitch) { alert('범프 직경은 피치의 0.95배보다 작아야 합니다.'); g.d = 1.3; g.pitch = 3.5; }
  if (g.array !== 'plain' && Math.abs(g.d - 1.3) < 1e-6 && Math.abs(g.pitch - 3.5) < 1e-6) g.centers = cadCenters(g.array);   // CAD 설계 그대로
  const plant = new MidtermPlant();
  const ctrl = c.v2 ? new FilteredModelFollowPI() : new LegacyPI();
  S = { c, g, plant, ctrl, flow: new HS2D(g, { dx: 0.4, thetaSigma: 6, seed: 7 }), syr: new Motion(c.v2), sup: new Supervisor(c.v2),
    t: 0, V: c.V0, P: 0, Qsup: 0, Qcmd: c.Q, hist: { t: [], T: [], Tset: [], P: [], x: [], xpred: [], xmeas: [], V: [], Qs: [], Qc: [] },
    in: { estop: false, reset: false, start: false, lid: false, power: true }, faults: {}, xmeas: 0, visionLost: 0, stalled: 0, lastX: 0, lastXt: 0,
    dispStart: null, fillDone: false, tFill: null, logN: 0, csv: [] };
  S.sup.log = []; $('log').textContent = '';
  logMsg(`조건 적용: 간극 ${c.gap} µm, ${c.array}${c.array !== 'plain' ? ` d${c.d} p${c.pitch}` : ''}, ${c.Tset} °C, ${c.Q} µL/min, 저장량 ${c.V0} µL, 마이카 ${c.mica} mm, 로직 ${c.v2 ? '2.0' : '1.0'}`);
  logMsg(`2D 격자 ${S.flow.nx}×${S.flow.ny} (0.4 mm), 범프 ${bumpCenters(g).length}개${g.hb ? ` (높이 ${g.hb} µm 부분 범프 → 국부 간극 ${c.gap - g.hb} µm)` : ''}, 제어기 ${ctrl.name}`);
  drawCell(); updateBumps3D();
}
function logMsg(m) { const el = $('log'); el.textContent += `[${S ? S.t.toFixed(1) : '0.0'} s] ${m}\n`; el.scrollTop = 1e9; }

// 1D 예측(같은 조건, 공급 충분 가정): Washburn-Darcy 균질화 — 학생 비교용 '예측선'
function predict1D(g, T) {
  const h = g.gap * 1e-6, gc = surfT(T) * Math.cos(30 * Math.PI / 180);
  let phi = 0, nA = 0; if (g.array !== 'plain') { const a = Math.PI * g.d * g.d / 4, cell = g.pitch * g.pitch * (g.array === 'inline' ? 1 : Math.sqrt(3) / 2); phi = a / cell; nA = 1 / (cell * 1e-6); }
  const k = h * h / 12 * (1 - phi) / (1 + phi), Pc = gc * (2 / h + Math.PI * g.d * 1e-3 * nA / (1 - phi));
  return (t) => Math.min(20, Math.sqrt(Math.max(0, 2 * k * Pc * t / (viscosity(T) * (1 - phi)))) * 1e3);
}
const surfT = (T) => 0.030 - 1e-4 * (T - 25);

function inputs() {
  const f = S.faults, p = S.plant;
  return { estop: S.in.estop, reset: S.in.reset, start: S.in.start, lid: S.in.lid, power: true,
    Tcell: f.sensor ? 999 : p.Ts, Theater: p.Th, sensorOk: !f.sensor, fanRpm: f.fan ? 0 : 3000, boxT: f.fan ? 35 + Math.min(25, (S.t - (f.fanT || S.t)) * 0.2) : 35,
    motorErr: f.motor ? 120 : 0, heartbeat: f.comm ? 1 : 0, visionLost: S.visionLost, reservoir: S.V, stalled: S.stalled,
    edmOk: !f.weld, Tset: S.c.Tset, primed: S.syr.primed, fillDone: S.fillDone };
}

function tick(dt) {
  const prev = S.sup.state;
  const o = S.sup.step(S.t, dt, inputs());
  if (S.sup.state !== prev) { const L = S.sup.log[S.sup.log.length - 1]; logMsg(`${L.from} → ${L.to}  (${L.why})`); onState(L.to); }
  S.in.start = false;
  // 온도 제어
  const Tm = S.faults.sensor ? 999 : S.plant.Ts + (Math.random() - 0.5) * 0.04;
  let P = 0; if (o.heater) P = Math.max(0, Math.min(30, S.ctrl.update(S.c.Tset, Tm, dt, S.plant)));
  S.plant.lossGain = S.faults.heatloss ? 1.4 : 1.0; S.plant.step(P, dt); S.P = P;
  // 공급
  let Qcmd = 0;
  if (o.motor) {
    if (S.sup.state === 'PRIMING') { if (S.c.v2) S.syr.startPriming(); Qcmd = S.c.Q; }
    else Qcmd = S.c.Q;
    if (S.c.v2 && S.sup.state === 'DISPENSING' && S.V < 30) Qcmd = Math.min(100, S.c.Q + (30 - S.V) * 2); // 공급 부족 피드백
  } else S.syr.priming = false;
  S.syr.stall = !!S.faults.motor;
  let Qs = 0; const n = Math.max(1, Math.round(dt / 0.01));
  for (let i = 0; i < n; i++) Qs += (o.motor ? S.syr.step(Qcmd, dt / n) : S.syr.step(0, dt / n)) / n;
  S.Qcmd = Qcmd; S.Qsup = Qs;
  S.V += Qs * dt / 60;
  // 유동 (공급 시작 후)
  if (S.sup.state === 'DISPENSING' && !S.fillDone) {
    if (S.dispStart === null) { S.dispStart = S.t; S.pred = predict1D(S.g, S.c.Tset); }
    let rem = dt, guard = 0;
    while (rem > 1e-9 && guard++ < 400 && !S.flow.done) {
      const r = S.flow.step(S.plant.Tc, S.V, Qs, rem); rem -= r.dt; S.V = Math.max(0, S.V - r.Qcell * r.dt / 60);
      if (r.dt === 0) break;
    }
    S.flow.t = S.t - S.dispStart + dt;
    const st = S.flow.stats();
    if ((S.flow.done || st.fill + st.voidPct / 100 >= 0.999) && !S.fillDone) { S.fillDone = true; S.tFill = S.t + dt - S.dispStart; logMsg(`충전 완료: ${S.tFill.toFixed(2)} s, 보이드 ${st.voidPct.toFixed(2)} %`); }
    if (st.xeq - S.lastX > 0.01) { S.lastX = st.xeq; S.stalled = 0; } else S.stalled += dt;
  } else if (S.sup.state !== 'DISPENSING') S.flow.t = S.flow.t;
  // 영상 추적 모사
  const st = S.flow.stats();
  if (S.faults.vision) {
    S.visionLost += dt;
    if (S.c.v2) { S.visionState = S.visionLost <= 0.2 ? 'HOLD(직전 정합 유지)' : 'LOST → 출력 중단'; if (S.visionLost > 0.2) S.xmeas = null; }
    else { S.visionState = '정합 실패 — 1.0 은 마지막 이진화 결과를 계속 출력'; S.xmeas = 20 * Math.random(); }
  } else {
    S.visionLost = 0; S.visionState = '정합 OK (마커 4)';
    const z = st.xeq + (Math.random() - 0.5) * (S.c.v2 ? 0.1 : 0.4);
    S.xmeas = S.c.v2 ? (S.xmeas === null ? z : Math.max(S.xmeas ?? 0, 0.7 * (S.xmeas ?? z) + 0.3 * z)) : z;
  }
  S.t += dt;
  // 기록 (0.5 s 간격)
  if (!S.hist.t.length || S.t - S.hist.t[S.hist.t.length - 1] >= 0.5) {
    const H = S.hist, tp = S.dispStart !== null ? S.t - S.dispStart : 0;
    H.t.push(S.t); H.T.push(S.plant.Tc); H.Tset.push(S.c.Tset); H.P.push(S.P); H.x.push(st.xeq); H.xmeas.push(S.xmeas ?? NaN);
    H.xpred.push(S.pred ? S.pred(tp) : 0); H.V.push(S.V); H.Qs.push(S.Qsup); H.Qc.push(S.Qcmd);
    S.csv.push([S.t.toFixed(2), S.sup.state, S.plant.Tc.toFixed(3), S.P.toFixed(3), st.xeq.toFixed(3), S.xmeas == null ? '' : S.xmeas.toFixed(3), st.fill.toFixed(4), st.voidPct.toFixed(3), S.V.toFixed(3), S.Qsup.toFixed(3)]);
  }
}
function onState(s) {
  const box = parts3D['control_box'];
  if (box) box.traverse((m) => { if (m.material) m.material.emissive?.setHex(s === 'FAULT' ? 0x661111 : 0x000000); });
}

// ======================================================== 3D 뷰
let renderer, scene, camera, controls, root, parts3D = {}, partBase = {}, fillTex, fillMesh, bumpGroup;
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
function init3D() {
  const el = $('view3d');
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  el.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(40, 1, 1, 5000); camera.up.set(0, 0, 1); camera.position.set(-380, -520, 430);
  controls = new OrbitControls(camera, renderer.domElement); controls.target.set(200, 170, 110); controls.update();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 1.6));
  const dl = new THREE.DirectionalLight(0xffffff, 1.6); dl.position.set(-300, -400, 800); scene.add(dl);
  root = new THREE.Group(); scene.add(root);
  const bin = Uint8Array.from(atob(D.glb || ''), (c) => c.charCodeAt(0));
  if (bin.length) new GLTFLoader().parse(bin.buffer, '', (gl) => {
    const g = gl.scene;
    // cadquery glTF 는 Y-up 으로 변환되어 저장됨 → Z-up 으로 되돌림
    g.rotation.x = Math.PI / 2; root.add(g); g.updateMatrixWorld(true);
    g.traverse((o) => { if (o.name && D.parts && D.parts[o.name] && !parts3D[o.name]) { parts3D[o.name] = o; partBase[o.name] = o.position.clone(); } });
    g.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.metalness = 0.2; o.material.roughness = 0.6; if (o.material.opacity < 1) { o.material.transparent = true; o.material.depthWrite = false; } } });
    setupFillOverlay(); updateBumps3D();
  }, (e) => console.error(e));
  renderer.domElement.addEventListener('click', onClick3D);
  addEventListener('resize', resize3D); resize3D();
}
function resize3D() { const el = $('view3d'); renderer.setSize(el.clientWidth, el.clientHeight); camera.aspect = el.clientWidth / el.clientHeight; camera.updateProjectionMatrix(); }
function partOf(o) { while (o) { if (parts3D[o.name] === o) return o.name; o = o.parent; } return null; }
function onClick3D(ev) {
  const r = renderer.domElement.getBoundingClientRect(); mouse.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(mouse, camera); const hit = ray.intersectObjects(root.children, true).find((h) => partOf(h.object));
  const box = $('partInfo');
  Object.values(parts3D).forEach((p) => p.traverse((m) => { if (m.isMesh && m.userData.sel) { m.material.emissive.setHex(0); m.userData.sel = false; } }));
  if (!hit) { box.classList.add('hidden'); return; }
  const n = partOf(hit.object), info = D.parts[n];
  parts3D[n].traverse((m) => { if (m.isMesh) { m.material.emissive.setHex(0x224466); m.userData.sel = true; } });
  box.innerHTML = `<b>${info.ko || n}</b> <span class="small">(${n})</span><br>${info.role || ''}<br><span class="small">재질/사양: ${info.material}<br>외형: ${info.envelope} mm · 질량(추정): ${info.mass ?? '—'} g · ${info.make}</span>` + (info.v2 ? `<br><span class="ok">2.0 변경: ${info.v2}</span>` : '');
  box.classList.remove('hidden');
}
function setupFillOverlay() {
  const cv = document.createElement('canvas'); cv.width = cv.height = 200; fillTex = new THREE.CanvasTexture(cv); fillTex.colorSpace = THREE.SRGBColorSpace;
  fillMesh = new THREE.Mesh(new THREE.PlaneGeometry(20, 20), new THREE.MeshBasicMaterial({ map: fillTex, transparent: true }));
  const z = D.cad.ztop - 4.0 - 0.1; fillMesh.position.set(D.cad.cell_x, D.cad.cell_y, z + 0.06); fillMesh.rotation.z = Math.PI / 2; fillMesh.scale.y = -1; root.add(fillMesh); fillMesh.renderOrder = 2;   // 유동 방향 = CAD +Y
  bumpGroup = new THREE.Group(); root.add(bumpGroup);
}
function updateBumps3D() {
  if (!bumpGroup || !S) return; bumpGroup.clear(); Object.keys(parts3D).filter((k) => k.startsWith('bump_')).forEach((k) => { parts3D[k].visible = false; });
  const z = D.cad.ztop - 4.0 - S.g.gap / 1000, h = (S.g.hb || 0) / 1000, geo = new THREE.CylinderGeometry(S.g.d / 2, S.g.d / 2, h * 6, 20), mat = new THREE.MeshStandardMaterial({ color: 0xc98a3a, metalness: 0.6, roughness: 0.4 });
  for (const [x, y] of bumpCenters(S.g)) { const m = new THREE.Mesh(geo, mat); m.rotation.x = Math.PI / 2; m.position.set(D.cad.cell_x - 10 + y, D.cad.cell_y - 10 + x, z + h * 3); bumpGroup.add(m); }   // 높이 ×6 확대 표시
}
function update3D() {
  if (!S) return;
  const ex = +$('explode').value;
  const stack = ['thermal_isolator', 'heater', 'spreader', 'substrate', 'spacer', 'quartz', 'reservoir', 'pad_L', 'pad_R', 'clamp_L', 'clamp_R', 'nozzle'];
  stack.forEach((k, i) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.z += ex * (i + 1) * 14; } }); // 부품 그룹 로컬 Z = 월드 Z (상위 노드 회전이 상쇄됨, 실측 확인)
  if (fillMesh) fillMesh.position.z = D.cad.ztop - 4.04 + ex * 8 * 14 / 1;
  if (bumpGroup) bumpGroup.position.z = ex * 8 * 14;
  ['camera', 'lens', 'ring_light'].forEach((k) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.z += ex * 90; } });
  // 시린지 플런저·캐리지 이동 (가시화 배율 ×20)
  const dx = Math.min(30, S.syr.xp * 20);
  ['plunger', 'carriage'].forEach((k) => { const p = parts3D[k]; if (p) { p.position.copy(partBase[k]); p.position.x += dx; } });
  // 히터 온도 색
  const hp = parts3D['heater']; if (hp) { const c = Math.min(1, Math.max(0, (S.plant.Th - 25) / 50)); hp.traverse((m) => { if (m.isMesh) m.material.emissive.setRGB(c * 0.9, c * 0.25, 0); }); }
  const es = parts3D['MC2_estop_head']; if (es) es.traverse((m) => { if (m.isMesh) m.material.emissive.setHex(S.in.estop ? 0xff2200 : 0); });
  const xr = $('xray').checked; Object.keys(parts3D).filter((k) => /^(post_|top_|guard|MC2_shell|MC2_cover|base$)/.test(k)).forEach((k) => { const base = /^guard/.test(k) ? 0.18 : 1; /* 가드는 투명 PC 판 */ parts3D[k]?.traverse((m) => { if (m.isMesh) { const op = xr ? Math.min(base, 0.25) : base; m.material.transparent = op < 1; m.material.depthWrite = op >= 1; m.material.opacity = op; } }); });
  if (fillTex) { const c2 = fillTex.image.getContext('2d'); c2.clearRect(0, 0, 200, 200); paintFill(c2, 200, true); fillTex.needsUpdate = true; }
  renderer.render(scene, camera);
}

// ======================================================== 2D 셀 뷰
function paintFill(ctx, W, overlay = false) {
  const F = S.flow, nx = F.nx, ny = F.ny, cw = W / nx;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i; let col;
    if (F.s[k]) col = overlay ? 'rgba(0,0,0,0)' : '#555b66';
    else if (F.void[k]) col = '#ff3b3b';
    else { const f = F.f[k]; col = f > 0.01 ? `rgba(${Math.round(200 + 40 * f)},${Math.round(150 - 20 * f)},40,${overlay ? 0.85 * f : 0.25 + 0.75 * f})` : (overlay ? 'rgba(0,0,0,0)' : '#cfd8dc'); }
    ctx.fillStyle = col; ctx.fillRect(i * cw, (ny - 1 - j) * cw, cw + 0.5, cw + 0.5);
  }
}
function drawCell() {
  const cv = $('cellView'), ctx = cv.getContext('2d'), W = cv.width; ctx.clearRect(0, 0, W, W); paintFill(ctx, W);
  const sc = W / 20; ctx.strokeStyle = '#00e5ff'; ctx.lineWidth = 2;
  if (S.xmeas !== null && S.xmeas !== undefined) { ctx.beginPath(); ctx.moveTo(S.xmeas * sc, 0); ctx.lineTo(S.xmeas * sc, W); ctx.stroke(); }
  if (S.pred && S.dispStart !== null) { ctx.setLineDash([5, 4]); ctx.strokeStyle = '#ffffff'; const xp = S.pred(S.t - S.dispStart) * sc; ctx.beginPath(); ctx.moveTo(xp, 0); ctx.lineTo(xp, W); ctx.stroke(); ctx.setLineDash([]); }
  ctx.fillStyle = '#fff'; ctx.font = '11px sans-serif'; ctx.fillText('입구(저장부) →', 4, 12); ctx.fillText('출구(공기 배출)', W - 88, 12);
  const st = S.flow.stats();
  $('visionInfo').innerHTML = `영상 상태: <b>${S.visionState || '-'}</b><br>청록 실선 = 영상 측정 선단, 흰 점선 = 1D 예측, 빨강 = 보이드(갇힌 공기 투영 면적)<br>충전률 ${fmt(st.fill * 100, 1)} %, 보이드 ${fmt(st.voidPct, 2)} %, 선단 폭 편차 ${fmt(st.xmax - st.xmin, 1)} mm`;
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
      c.setLineDash([]); c.fillStyle = s.c; c.fillText(s.n, pad + 6 * r + si * 82 * r, 26 * r); });
  }
}
let charts;
function readout() {
  const st = S.flow.stats(), p = S.plant;
  const rows = [['셀 온도 (센서)', `${fmt(p.Ts)} °C`], ['히터 블록 온도', `${fmt(p.Th)} °C`], ['히터 출력', `${fmt(S.P)} W`], ['점도 μ(T)', `${fmt(viscosity(p.Tc) * 1000, 1)} mPa·s`],
    ['공급 명령 / 토출', `${fmt(S.Qcmd, 1)} / ${fmt(S.Qsup, 2)} µL/min`], ['저장부 잔량', `${fmt(S.V, 1)} µL`], ['시린지 압력', `${fmt(S.syr.p / 1000, 2)} kPa`],
    ['선단 (실제/측정)', `${fmt(st.xeq)} / ${S.xmeas == null ? '정지' : fmt(S.xmeas)} mm`], ['충전률', `${fmt(st.fill * 100, 1)} %`], ['보이드 면적률', `${fmt(st.voidPct, 2)} %`],
    ['공급 제한', S.flow.starved ? '<span class="warn">예 (저장부 고갈)</span>' : '아니오'], ['충전 시간', S.tFill ? `${fmt(S.tFill)} s` : '—'],
    ['고장 / 1차 원인', S.sup.latched.length ? `<span class="bad">${S.sup.latched.map((k) => FAULTS[k]).join(', ')}${S.sup.root ? ' / ' + FAULTS[S.sup.root] : ''}</span>` : '<span class="ok">없음</span>']];
  $('readout').innerHTML = rows.map(([a, b]) => `<tr><td>${a}</td><td>${b}</td></tr>`).join('');
  $('simtime').textContent = `t = ${S.t.toFixed(1)} s`; const se = $('state'); se.textContent = S.sup.state; se.className = 'pill st ' + S.sup.state;
}

// ======================================================== 학생 실험 A–D
const EXPS = {
  A: { title: '실험 A: 간극에 따른 충전 시간', desc: '45 °C, 25 µL/min, 저장량 225 µL, Plain 셀에서 간극만 100/200/300 µm 로 바꾼다. 간극이 작으면 모세관압은 커지지만 점성 저항은 h³ 에 반비례해 더 크게 증가한다.',
    cases: [100, 200, 300].map((g) => ({ label: `${g} µm`, g: { gap: g, array: 'plain', d: 0.8, pitch: 2, L: 20, W: 20, margin: 1 }, T: 45, Q: 25, V0: 225 })) },
  B: { title: '실험 B: 온도에 따른 점도와 충전', desc: '200 µm Plain, 25 µL/min, 225 µL. 온도 35/45/55/65 °C. x² 기울기 = 2kPc/(με) 이므로 점도가 줄면 기울기가 커진다.',
    cases: [35, 45, 55, 65].map((T) => ({ label: `${T} °C (μ=${(viscosity(T) * 1000).toFixed(1)} mPa·s)`, g: { gap: 200, array: 'plain', d: 0.8, pitch: 2, L: 20, W: 20, margin: 1 }, T, Q: 25, V0: 225 })) },
  C: { title: '실험 C: 초기 저장량·공급량과 공급 부족', desc: '200 µm, 45 °C. 저장량 225/65 µL × 공급 1/25 µL/min. 저장량이 셀 체적(80 µL)보다 작으면 충전 속도가 공급 유량에 묶인다.',
    cases: [[225, 25], [225, 1], [65, 25], [65, 1]].map(([V0, Q]) => ({ label: `${V0} µL / ${Q} µL/min`, g: { gap: 200, array: 'plain', d: 0.8, pitch: 2, L: 20, W: 20, margin: 1 }, T: 45, Q, V0 })) },
  D: { title: '실험 D: 영상 추적 실패와 안전 시스템', desc: '상단 시뮬레이터에서 공급 중 "카메라 가림(마커)"을 체크한다. 2.0 은 0.2 s 동안 직전 정합을 유지한 뒤 출력을 멈추고 VISION 보호정지로 전환한다. 1.0 로직으로 바꿔 같은 조작을 하면 잘못된 선단값을 계속 출력하는 것을 확인하고, 두 결과를 비교해 기록한다.', cases: [] },
};
function runCase(cs) { // 헤드리스: 공급 시작부터 충전 완료까지 (예열 제외, 온도 일정)
  const fl = new HS2D(cs.g, { dx: 0.4, thetaSigma: 6, seed: 7 }); let V = cs.V0, t = 0, guard = 0;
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
    E.cases.forEach((c, i) => { const r = runCase(c); res[i] = r; const p = +$('pred' + i).value; $('sim' + i).textContent = r.t.toFixed(2);
      $('err' + i).textContent = p ? `${((p - r.t) / r.t * 100).toFixed(1)} %` : '—'; $('vd' + i).textContent = r.void.toFixed(2); $('sv' + i).textContent = r.starved ? '예' : '아니오'; });
    $('runExp').textContent = '③ 시뮬레이션 실행'; drawExpChart(E, res); }, 30); };
  $('csvExp').onclick = () => download(`experiment_${key}.csv`, ['condition,prediction_s,simulated_s,void_pct,starved', ...E.cases.map((c, i) => `${c.label},${$('pred' + i).value},${res[i]?.t?.toFixed(3) ?? ''},${res[i]?.void?.toFixed(3) ?? ''},${res[i]?.starved ?? ''}`)].join('\n'));
}
function drawExpChart(E, res) {
  const cv = $('expChart'), r = devicePixelRatio || 1; cv.width = cv.clientWidth * r; cv.height = cv.clientHeight * r; const c = cv.getContext('2d'), W = cv.width, H = cv.height;
  const mx = Math.max(...res.map((x) => x.t), ...E.cases.map((_, i) => +$('pred' + i).value || 0)) * 1.1, bw = W / (E.cases.length * 3);
  c.font = `${11 * r}px sans-serif`;
  E.cases.forEach((cs, i) => { const x = (i * 3 + 0.5) * bw, p = +$('pred' + i).value || 0;
    c.fillStyle = '#7d93a8'; c.fillRect(x, H - 20 * r - (p / mx) * (H - 30 * r), bw * 0.9, (p / mx) * (H - 30 * r));
    c.fillStyle = '#3fb6ff'; c.fillRect(x + bw, H - 20 * r - (res[i].t / mx) * (H - 30 * r), bw * 0.9, (res[i].t / mx) * (H - 30 * r));
    c.fillStyle = '#dbe6ef'; c.fillText(cs.label.split(' (')[0], x, H - 5 * r); });
  c.fillStyle = '#7d93a8'; c.fillText('회색=예측, 파랑=시뮬레이션', 6, 14 * r);
}
function download(name, text) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['﻿' + text], { type: 'text/csv' })); a.download = name; a.click(); }

// ======================================================== 추천 / Python / 소개 탭
function renderRec() {
  const R = D.recommend; if (!R) { $('tab-rec').textContent = '추천 데이터 없음'; return; }
  const b = R.best, T = (rows) => `<table class="t"><tr><th>T [°C]</th><th>간극</th><th>유량</th><th>저장량</th><th>배열</th><th>보이드 %</th><th>예열 s</th><th>충전 s</th><th>사이클 s</th><th>수지 µL</th></tr>` +
    rows.map((r) => `<tr><td>${r.T_C}</td><td>${r.gap_um}</td><td>${r.Q_uLmin}</td><td>${r.V0_uL}</td><td>${r.array}</td><td>${r.void_pct}</td><td>${r.t_preheat_s}</td><td>${r.t_fill_s}</td><td>${r.cycle_s}</td><td>${r.resin_uL}</td></tr>`).join('') + '</table>';
  $('tab-rec').innerHTML = `<h3>추천 공정 조건 (Python 최적화 결과, ${R.n_feasible}/${R.n_total} 조건 제약 만족)</h3>${T([b])}<p>${R.reason}</p><h3>상위 10개</h3>${T(R.top10)}` +
    `<h3>탈락 예시 (제약 위반 사유)</h3><table class="t"><tr><th>조건</th><th>사유</th></tr>${(R.rejected || []).map((r) => `<tr><td>${r.T_C} °C, ${r.gap_um} µm, ${r.Q_uLmin} µL/min, ${r.V0_uL} µL, ${r.array}</td><td class="bad">${r.reject_reasons}</td></tr>`).join('')}</table>` +
    `<h3>제약 강화 시 (${R.strict_case.constraints})</h3><p class="warn">${R.strict_case.message}</p>` +
    `<h3>범프 배열 최적화 (F07)</h3><p>기준 inline d0.8 p2.0: 충전 ${fmt(D.bump.baseline.t_fill_s)} s, 보이드 ${fmt(D.bump.baseline.void_pct)} %, 비대칭 ${fmt(D.bump.baseline.skew_mm)} mm → 추천 <b>${D.bump.best.label}</b>: 충전 ${fmt(D.bump.best.t_fill_s)} s, 보이드 ${fmt(D.bump.best.void_pct)} %, 비대칭 ${fmt(D.bump.best.skew_mm)} mm (범프 ${D.bump.best.n_bumps}개 ≥ 64개 제약)</p>`;
}
function renderPy() {
  $('tab-py').innerHTML = `<p>이 페이지의 JS 솔버는 Python <code>thermoflow.hs2d</code> 를 포팅한 것입니다. <code>python simulator/server.py</code> 로 실행하면 아래 버튼이 로컬 Python 솔버(0.2 mm 격자)를 직접 호출합니다. 단독 HTML 로 열면 이 기능은 비활성입니다.</p>
  <button id="pyRun">현재 조건을 Python 솔버로 정밀 계산</button><pre id="pyOut" class="small"></pre>`;
  $('pyRun').onclick = async () => { const c = cond(); $('pyOut').textContent = '요청 중…';
    try { const r = await fetch(`/api/hs2d?gap=${c.gap}&array=${c.array}&d=${c.d}&p=${c.pitch}&T=${c.Tset}&Q=${c.Q}&V0=${c.V0}`); $('pyOut').textContent = JSON.stringify(await r.json(), null, 2); }
    catch (e) { $('pyOut').textContent = 'Python 서버에 연결할 수 없습니다 (단독 HTML 모드). python simulator/server.py 로 실행하세요.'; } };
}
function renderAbout() {
  $('tab-about').innerHTML = `<p><b>디지털 트윈 지향 가상 장비</b>: 실물 장비와 연동되지 않으며, 모든 값은 모델 계산(시뮬레이션)입니다. 실측값이 아닙니다.</p>
  <ul><li>유동: 깊이평균 Hele-Shaw (q = −h³/12μ ∇p), 선단 p = −2γcosθ/h, 젖음 불균일 σθ = 6°, 출구와 단절된 미충전 영역 = 보이드(상부 투영 면적).</li>
  <li>점도: Arrhenius μ(T) = μ₄₅·exp[B(1/T − 1/318.15)], μ₄₅ = 54.3 mPa·s (중간고사 충전시간에서 역산), B = 3728 K.</li>
  <li>열: 2-노드 집중 모델, 총 열저항은 중간고사 CalculiX 결과(65 °C 유지 10.387 W)에서 결정. 2.0 제어 = PI + 정상상태 피드포워드 + back-calculation anti-windup.</li>
  <li>공급: 스테퍼–리드스크루–백래시–축강성–stick-slip–기포 컴플라이언스 모델. 셀로 강제 압송하지 않고 개방 저장부에 공급.</li>
  <li>안전: 감시형 리셋(해제→상승에지), 복귀 후 별도 START, 전원 복귀 후 자동 재기동 금지, 11종 고장 감시와 복합 고장 1차 원인 진단(2.0).</li>
  <li>한계: 메니스커스의 범프 측벽 젖음, 관성, 경화 반응, 실제 카메라 광학은 모델에 포함되지 않습니다.</li></ul>`;
}

// ======================================================== UI 연결 & 루프
function bindUI() {
  $('btnApply').onclick = newSim; $('ver').onchange = newSim;
  $('btnStart').onclick = () => { S.in.start = true; };
  $('btnEstop').onclick = () => { S.in.estop = !S.in.estop; $('btnEstop').classList.toggle('on', S.in.estop); $('btnEstop').textContent = S.in.estop ? 'E-STOP 해제' : 'E-STOP'; logMsg(S.in.estop ? 'E-STOP 눌림' : 'E-STOP 해제'); };
  const rb = $('btnReset'); const rOn = () => { S.in.reset = true; rb.classList.add('on'); }, rOff = () => { S.in.reset = false; rb.classList.remove('on'); };
  rb.addEventListener('pointerdown', rOn); rb.addEventListener('pointerup', rOff); rb.addEventListener('pointerleave', rOff);
  $('btnLid').onclick = () => { S.in.lid = !S.in.lid; $('btnLid').textContent = S.in.lid ? '커버 닫기' : '커버 열기'; logMsg(S.in.lid ? '커버 열림' : '커버 닫힘'); };
  document.querySelectorAll('[data-f]').forEach((cb) => cb.onchange = () => { S.faults[cb.dataset.f] = cb.checked; if (cb.dataset.f === 'fan') S.faults.fanT = S.t; logMsg(`고장 주입: ${cb.parentElement.textContent.trim()} = ${cb.checked ? 'ON' : 'OFF'}`); });
  document.querySelectorAll('#tabs nav button').forEach((b) => b.onclick = () => { document.querySelectorAll('#tabs nav button').forEach((x) => x.classList.toggle('on', x === b)); document.querySelectorAll('.tab').forEach((x) => x.classList.toggle('on', x.id === 'tab-' + b.dataset.tab)); });
  const csvBtn = document.createElement('button'); csvBtn.textContent = '운전 기록 CSV 저장'; csvBtn.style.gridColumn = '1/3'; $('btnLid').after(csvBtn);
  csvBtn.onclick = () => download('thermoflow_run.csv', ['t_s,state,T_cell_C,P_W,x_true_mm,x_meas_mm,fill_ratio,void_pct,V_res_uL,Q_supply_uLmin', ...S.csv.map((r) => r.join(','))].join('\n'));
}
let last = performance.now();
function loop(now) {
  const dtw = Math.min(0.1, (now - last) / 1000); last = now; const sp = +$('speed').value;
  let simDt = dtw * sp; const h = 0.05; while (simDt > 1e-9) { const d = Math.min(h, simDt); tick(d); simDt -= d; }
  update3D(); drawCell(); readout(); charts.forEach((c) => c.draw(S.hist));
  requestAnimationFrame(loop);
}
window.TF = { parts: () => parts3D, get S() { return S; }, newSim, tick, runCase, EXPS, view: (p, t) => { camera.position.set(...p); controls.target.set(...t); controls.update(); } };
addEventListener('DOMContentLoaded', () => {
  charts = [new Chart($('chT'), '셀 온도 [°C] / 설정', [{ k: 'T', c: '#ffb347', n: '셀 온도' }, { k: 'Tset', c: '#888', n: '설정', d: 1 }], [20, 70]),
    new Chart($('chX'), '선단 위치 [mm]', [{ k: 'x', c: '#38d39f', n: '실제(2D)' }, { k: 'xmeas', c: '#00e5ff', n: '영상 측정' }, { k: 'xpred', c: '#fff', n: '1D 예측', d: 1 }], [0, 20]),
    new Chart($('chV'), '저장부 [µL] / 토출 [µL/min]', [{ k: 'V', c: '#c084fc', n: '저장부' }, { k: 'Qs', c: '#3fb6ff', n: '토출' }], [0, 30])];
  bindUI(); init3D(); newSim(); renderExp('A'); renderRec(); renderPy(); renderAbout(); requestAnimationFrame(loop);
});

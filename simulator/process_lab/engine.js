// ThermoFlow-EDU 2.0 공정 조건 실습실: 계산 엔진
// simulator/src/physics.js (Python thermoflow 패키지의 JS 포팅, tests/test_js_parity.py 로 검증) 를 그대로 쓰고,
// validation/scripts/integrated_24_conditions.py 의 C 모드(2.0)·B 모드(1.0) 연결 방식을 따른다.
import { HS2D, FLUID, MidtermPlant, LegacyPI, FilteredModelFollowPI, Motion, viscosity, surfTension, bumpCenters, cadCenters } from '../src/physics.js';


// HS2D 와 같은 이산화·같은 선단 처리. 압력 방정식만 CG(1e-10) 대신 열 우선 순서의 skyline Cholesky 로 직접 푼다.
// (Python hs2d.py 도 직접 해법을 쓴다.) 결과는 CG 수렴 오차 범위에서 같고 계산은 약 5배 빠르다.
export class HS2DFast extends HS2D {
  constructor(g, o) { super(g, o); const { nx, ny } = this, N = nx * ny;
    this.nbr = new Int32Array(N * 4).fill(-1);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i;
      if (i < nx - 1) this.nbr[4 * k] = k + 1; if (i > 0) this.nbr[4 * k + 1] = k - 1; if (j < ny - 1) this.nbr[4 * k + 2] = k + nx; if (j > 0) this.nbr[4 * k + 3] = k - nx; }
    this._T = null; }
  step(T, V, Qsup, dtMax) {
    const { nx, ny, s, f, hmap, nbr } = this, N = nx * ny;
    if (this._T !== T) { this._ck = null; const mu = viscosity(T); this._T = T; this._gam = surfTension(T); this._gc = hmap.map((hh) => hh ** 3 / (12 * mu)); }
    const gam = this._gam, gc = this._gc;
    const Gf = (a, b) => 2 * gc[a] * gc[b] / (gc[a] + gc[b]);
    const F = new Uint8Array(N), front = new Uint8Array(N);
    for (let k = 0; k < N; k++) F[k] = !s[k] && f[k] >= 1 - 1e-12 ? 1 : 0;
    let anyFront = false;
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i; if (s[k] || F[k] || this.void[k]) continue;
      if (i === 0 || (i > 0 && F[k - 1]) || (i < nx - 1 && F[k + 1]) || (j > 0 && F[k - nx]) || (j < ny - 1 && F[k + nx])) { front[k] = 1; anyFront = true; }
    }
    if (!anyFront) { this.done = true; return { dt: 0, Qcell: 0 }; }
    const Pc = (k) => 2 * gam * this.cos[k] / hmap[k];
    const fe = front.slice(); let qf, Qin;
    // 열 우선 순서 (i 바깥, j 안쪽): 대역폭 ≈ ny
    const idx = new Int32Array(N).fill(-1), list = [];
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const k = j * nx + i; if (F[k]) { idx[k] = list.length; list.push(k); } }
    const n = list.length, first = new Int32Array(n), off = new Int32Array(n + 1);
    for (let a = 0; a < n; a++) { const k = list[a]; let m0 = a; for (let e = 0; e < 4; e++) { const m = nbr[4 * k + e]; if (m >= 0 && F[m] && idx[m] < m0) m0 = idx[m]; } first[a] = m0; off[a + 1] = off[a] + (a - m0 + 1); }
    const A = new Float64Array(off[n]), rhs = new Float64Array(n), x = new Float64Array(n);
    for (let pin = 0; pin < 6; pin++) {
      A.fill(0); rhs.fill(0);
      for (let a = 0; a < n; a++) { const k = list[a]; let d = 0;
        for (let e = 0; e < 4; e++) { const m = nbr[4 * k + e]; if (m < 0) continue; const G = Gf(k, m);
          if (F[m]) { d += G; const b = idx[m]; if (b < a) A[off[a] + (b - first[a])] = -G; }
          else if (fe[m]) { d += G; rhs[a] += G * -Pc(m); } }
        if (k % nx === 0) d += 2 * gc[k];
        A[off[a] + (a - first[a])] = d; }
      // 이전 분해와 같은 앞쪽 행은 Cholesky 인자를 그대로 쓴다 (행 a 의 인자는 a 이하 행에만 의존)
      const P = this._ck; let a0 = 0;
      if (P) { while (a0 < n && a0 < P.n && list[a0] === P.list[a0] && first[a0] === P.first[a0]) {
          let same = true; for (let q = off[a0]; q < off[a0 + 1]; q++) if (A[q] !== P.A[q]) { same = false; break; }
          if (!same) break; a0++; } }
      const Lv = new Float64Array(off[n]);
      if (a0 > 0) Lv.set(P.L.subarray(0, off[a0]));
      Lv.set(A.subarray(off[a0]), off[a0]);
      // skyline Cholesky (행 방향), a0 행부터
      for (let a = a0; a < n; a++) { const fa = first[a], oa = off[a];
        for (let b = fa; b <= a; b++) { const fb = first[b], ob = off[b], c0 = fa > fb ? fa : fb; let sum = Lv[oa + b - fa];
          for (let c = c0; c < b; c++) sum -= Lv[oa + c - fa] * Lv[ob + c - fb];
          if (b < a) Lv[oa + b - fa] = sum / Lv[ob + b - fb]; else Lv[oa + a - fa] = Math.sqrt(sum); } }
      this._ck = { n, list: Int32Array.from(list), first: first.slice(), A: A.slice(), L: Lv };
      for (let a = 0; a < n; a++) { const fa = first[a], oa = off[a]; let sum = rhs[a]; for (let c = fa; c < a; c++) sum -= Lv[oa + c - fa] * x[c]; x[a] = sum / Lv[oa + a - fa]; }
      for (let a = n - 1; a >= 0; a--) { x[a] /= Lv[off[a] + a - first[a]]; const v = x[a], fa = first[a], oa = off[a]; for (let c = fa; c < a; c++) x[c] -= Lv[oa + c - fa] * v; }
      for (let a = 0; a < n; a++) this.p[list[a]] = x[a];
      qf = new Float64Array(N); Qin = 0;
      for (let k = 0; k < N; k++) if (fe[k]) {
        const pf = -Pc(k);
        for (let e = 0; e < 4; e++) { const m = nbr[4 * k + e]; if (m >= 0 && F[m]) qf[k] += Gf(k, m) * (this.p[m] - pf); }
        if (k % nx === 0) { const qd = 2 * gc[k] * (0 - pf); qf[k] += qd; Qin += qd; }
      }
      for (let j = 0; j < ny; j++) { const k = j * nx; if (F[k]) Qin += 2 * gc[k] * (0 - this.p[k]); }
      let bad = false; for (let k = 0; k < N; k++) if (fe[k] && f[k] <= 1e-9 && qf[k] < 0) { fe[k] = 0; bad = true; }
      if (!bad) break;
    }
    let QinU = Qin * 1e9 * 60, scale = 1;
    this.starved = V <= this.Vmin && QinU > Qsup;
    if (this.starved && QinU > 0) scale = Qsup / QinU;
    let rmax = 0, dtFill = Infinity;
    for (let k = 0; k < N; k++) if (front[k]) {
      const rate = qf[k] * scale / this.cellV[k]; rmax = Math.max(rmax, Math.abs(rate));
      const tf = rate > 0 ? (1 - f[k]) / rate : rate < 0 ? f[k] / -rate : Infinity;
      if (tf > 1e-12) dtFill = Math.min(dtFill, tf);
    }
    let dt = Math.min(rmax > 0 ? 0.35 / rmax : 1, Math.max(dtFill, 1e-6) * 1.0001, dtMax);
    if (this.starved && Qsup <= 0) dt = dtMax;
    for (let k = 0; k < N; k++) if (front[k]) f[k] = Math.min(1, Math.max(0, f[k] + qf[k] * scale / this.cellV[k] * dt));
    this.t += dt; this.steps++; this.Qin = QinU * scale;
    if (this.steps - this.lastVoid >= 5) { this.lastVoid = this.steps; this.detectVoids(); }
    return { dt, Qcell: QinU * scale };
  }
}

export const V_MIN_RES = 60.0;        // src/thermoflow/process.py
export const FRAME_CONFIRM_S = 0.8;   // 20 mm 도달 + 유효 영상 8 프레임 (10 fps)
export const OPT = { array: 'inline', d: 0.8, pitch: 3.5, hb: 25 };   // validation/results/opt_bump_best.json

export function geometry(gap, cell) {
  const base = { gap, L: 20, W: 20, margin: 1 };
  if (cell === 'plain') return { ...base, array: 'plain', d: 0.8, pitch: 2, hb: null };
  if (cell === 'inline' || cell === 'staggered') return { ...base, array: cell, d: 1.3, pitch: 3.5, hb: 65, centers: cadCenters(cell) };
  if (cell === 'optimized') return { ...base, array: OPT.array, d: OPT.d, pitch: OPT.pitch, hb: OPT.hb };
  throw new Error('unknown cell ' + cell);
}

export function setFluid(f) { Object.assign(FLUID, f); }
export function fluidProps(T) {
  return { mu: viscosity(T), gamma: surfTension(T), Pc: (h) => 2 * surfTension(T) * Math.cos(FLUID.thetaDeg * Math.PI / 180) / (h * 1e-6) };
}

// 예열: 2극 플랜트 + 제어기, 1 s 간격. ±0.5 °C 를 60 s 유지하기 시작한 시각 (thermal_midterm._sustained)
export function preheat(Tset, v2, { Tamb = 25, tEnd = 2400 } = {}) {
  const pl = new MidtermPlant(1); pl.Tamb = Tamb;
  const ctl = v2 ? new FilteredModelFollowPI(4, 4, 0.1) : new LegacyPI();
  const T = [], P = [];
  for (let s = 0; s <= tEnd; s++) { const y = pl.T; T.push(y); const u = ctl.update(Tset, y, 1); P.push(u); pl.step(u, 1); }
  let settle = null;
  for (let i = 0; i + 60 <= T.length; i++) { let ok = true; for (let k = i; k < i + 60; k++) if (Math.abs(T[k] - Tset) > 0.5) { ok = false; break; } if (ok) { settle = i; break; } }
  const os = Math.max(0, Math.max(...T) - Tset);
  const n = Math.min(T.length, (settle ?? 600) + 120);
  return { settle, overshoot: os, T: T.slice(0, n), P: P.slice(0, n), energyWh: P.slice(0, (settle ?? tEnd) + 1).reduce((a, b) => a + b, 0) / 3600 };
}

// 공급: 보존 Motion(백래시·강성·마찰·1/16 µstep) → 개방 저장부. 2.0 은 공급 부족 피드백 포함 (integrated_24 CoupledSupply.cmd)
class Supply {
  constructor(v2, Q, feedback) { this.m = new Motion(v2, v2); this.v2 = v2; this.Q = Q; this.fb = feedback; this.delivered = 0; }
  cmd(V) { let q = this.Q; if (this.fb) q = Math.min(100, q + Math.max(0, (V_MIN_RES + 25) - V) * 2); return q; }
  advance(V, dt) { const before = this.m.volume; this.m.run(this.cmd(V), dt); const a = this.m.volume - before; this.delivered += a; return a; }
  get first() { return this.m.first; }
}

// 한 조건 실행. onFrame(snapshot) 로 진행 상황을 넘긴다.
export function runProcess(c, onFrame, { frameEvery = 0.25, tEnd = 600, seed = 3 } = {}) {
  const v2 = c.logic !== '1.0';
  const g = geometry(c.gap, c.cell);
  const fl = new (c.solver === 'cg' ? HS2D : HS2DFast)(g, { dx: c.dx || 0.4, thetaSigma: 6, seed, Vmin: V_MIN_RES });
  const sup = new Supply(v2, c.Q, v2 && c.feedback !== false);
  let V = c.V0, t = 0, guard = 0, nextFrame = 0, starvedTime = 0, minV = V;
  const hist = { t: [], x: [], xmin: [], xmax: [], V: [], fill: [], void: [], Qcell: [] };
  let dtPrev = 0.05;
  const push = () => { const st = fl.stats(); hist.t.push(t); hist.x.push(st.xeq); hist.xmin.push(st.xmin); hist.xmax.push(st.xmax); hist.V.push(V); hist.fill.push(st.fill * 100); hist.void.push(st.voidPct); hist.Qcell.push(fl.Qin); return st; };
  push();
  while (!fl.done && t < tEnd && guard++ < 400000) {
    // 다음 스텝 크기만큼 공급을 먼저 적분해 저장부에 넣고, 셀 유입은 HS2D 가 정한다
    const dtMax = Math.min(2.0, tEnd - t);
    const add = sup.advance(V, Math.min(dtPrev, dtMax));
    V += add; const Qsup = add / Math.max(1e-9, Math.min(dtPrev, dtMax)) * 60;
    const r = fl.step(c.T, V, Qsup, dtMax);
    if (r.dt === 0) break;
    V = Math.max(0, V - r.Qcell * r.dt / 60); t += r.dt; dtPrev = r.dt; minV = Math.min(minV, V);
    if (fl.starved) starvedTime += r.dt;
    const st = fl.stats();
    if (t >= nextFrame) { push(); nextFrame = t + frameEvery; onFrame && onFrame({ t, st, V, f: fl.f, void: fl.void }); }
    if (st.fill + st.voidPct / 100 >= 0.999) break;
  }
  const st = push();
  const done = st.fill + st.voidPct / 100 >= 0.999 || fl.done;
  return { g, nx: fl.nx, ny: fl.ny, solid: fl.s, hmap: fl.hmap, f: fl.f, void: fl.void, hist, done,
    tFill: done ? t + FRAME_CONFIRM_S : null, voidPct: st.voidPct, fillPct: st.fill * 100, starvedTime, minV,
    firstDelivery: sup.first, delivered: sup.delivered, nBumps: bumpCenters(g).length };
}

// Washburn–Darcy 1D 예측 (공급 충분, 범프 무시): x(t) = sqrt(h² Pc t / (6 μ)) — 학생 비교선
export function washburn(gap, T) {
  const h = gap * 1e-6, mu = viscosity(T), Pc = 2 * surfTension(T) * Math.cos(FLUID.thetaDeg * Math.PI / 180) / h;
  const k = h * h * Pc / (6 * mu);
  return { x: (t) => Math.min(20, Math.sqrt(k * t) * 1e3), tL: (0.02 ** 2) / k };
}

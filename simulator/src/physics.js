// ThermoFlow-EDU 2.0 — 브라우저용 물리 엔진 (Python thermoflow 패키지의 JS 포팅)
// 동일 식·동일 파라미터 사용. tests/test_js_parity.py 가 Python 결과와 비교 검증한다.
export const FLUID = { muRef: 0.0543, TrefC: 45.0, B: 3728.0, gamma0: 0.030, dgdT: -1e-4, thetaDeg: 30.0 };
export const viscosity = (T) => FLUID.muRef * Math.exp(FLUID.B * (1 / (T + 273.15) - 1 / (FLUID.TrefC + 273.15)));
export const surfTension = (T) => FLUID.gamma0 + FLUID.dgdT * (T - 25.0);

// ---------------------------------------------------------------- 셀 기하
export function bumpCenters(g) {
  if (g.array === 'plain') return [];
  const p = g.pitch, pts = [], dxRow = g.array === 'inline' ? p : p * Math.sqrt(3) / 2;
  let x = g.margin + p / 2, row = 0;
  while (x <= g.L - g.margin - g.d / 2 + 1e-9) {
    const off = g.array === 'staggered' && row % 2 ? p / 2 : 0;
    let y = p / 2 + off;
    while (y <= g.W - g.d / 2 - 1e-9) { if (y >= g.d / 2) pts.push([x, y]); y += p; }
    x += dxRow; row++;
  }
  return pts;
}
export function rasterSolid(g, dx) {
  const nx = Math.round(g.L / dx), ny = Math.round(g.W / dx), s = new Uint8Array(nx * ny), r2 = (g.d / 2) ** 2;
  for (const [cx, cy] of bumpCenters(g))
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const x = (i + 0.5) * dx, y = (j + 0.5) * dx;
      if ((x - cx) ** 2 + (y - cy) ** 2 <= r2) s[j * nx + i] = 1;
    }
  return { s, nx, ny };
}

// 결정론적 난수 (mulberry32) + 가우시안
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function gaussField(nx, ny, sigma, corr, seed) {
  const r = rng(seed), f = new Float64Array(nx * ny);
  for (let k = 0; k < f.length; k++) { const u = 1 - r(), v = r(); f[k] = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  if (corr > 0) { // 분리형 박스-가우시안 평활 (3회 박스 ≈ 가우시안)
    const rad = Math.max(1, Math.round(corr));
    for (let pass = 0; pass < 3; pass++) {
      const t = new Float64Array(f.length);
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { let s = 0; for (let k = -rad; k <= rad; k++) s += f[j * nx + ((i + k + nx) % nx)]; t[j * nx + i] = s / (2 * rad + 1); }
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { let s = 0; for (let k = -rad; k <= rad; k++) s += t[((j + k + ny) % ny) * nx + i]; f[j * nx + i] = s / (2 * rad + 1); }
    }
    let m = 0, v = 0; for (const x of f) m += x; m /= f.length; for (const x of f) v += (x - m) ** 2; v = Math.sqrt(v / f.length) || 1;
    for (let k = 0; k < f.length; k++) f[k] = (f[k] - m) / v;
  }
  return f.map((x) => Math.min(80, Math.max(5, FLUID.thetaDeg + sigma * x)));
}

// ---------------------------------------------------------------- 2D Hele-Shaw 충전 솔버 (pseudo-VOF, CG 압력해)
export class HS2D {
  constructor(g, { dx = 0.4, thetaSigma = 6, seed = 1, Vmin = 5 } = {}) {
    this.g = g; this.dx = dx; const R = rasterSolid(g, dx); Object.assign(this, R);
    this.h = g.gap * 1e-6; this.dxm = dx * 1e-3; this.cellV = this.dxm * this.dxm * this.h;
    this.f = new Float64Array(this.nx * this.ny); this.void = new Uint8Array(this.nx * this.ny);
    const th = gaussField(this.nx, this.ny, thetaSigma, 0.6 / dx, seed); this.cos = th.map((t) => Math.cos(t * Math.PI / 180));
    this.nOpen = 0; for (const v of this.s) if (!v) this.nOpen++;
    this.t = 0; this.Vmin = Vmin; this.done = false; this.steps = 0; this.lastVoid = 0; this.starved = false; this.Qin = 0;
    this.p = new Float64Array(this.nx * this.ny);
  }
  // 한 스텝 진행 (최대 dtMax). T: 온도, V: 저장부 µL, Qsup: 공급 µL/min → {dt, Qcell}
  step(T, V, Qsup, dtMax) {
    const { nx, ny, s, f } = this, N = nx * ny, mu = viscosity(T), gam = surfTension(T), h = this.h;
    const G = h ** 3 / (12 * mu);
    const F = new Uint8Array(N), front = new Uint8Array(N);
    for (let k = 0; k < N; k++) F[k] = !s[k] && f[k] >= 1 - 1e-12 ? 1 : 0;
    let anyFront = false;
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i; if (s[k] || F[k] || this.void[k]) continue;
      if (i === 0 || (i > 0 && F[k - 1]) || (i < nx - 1 && F[k + 1]) || (j > 0 && F[k - nx]) || (j < ny - 1 && F[k + nx])) { front[k] = 1; anyFront = true; }
    }
    if (!anyFront) { this.done = true; return { dt: 0, Qcell: 0 }; }
    const Pc = (k) => 2 * gam * this.cos[k] / h;
    // 압력: 충전 셀 Laplace — 대각 우세 CG (Jacobi 전처리)
    const idx = new Int32Array(N).fill(-1), list = []; for (let k = 0; k < N; k++) if (F[k]) { idx[k] = list.length; list.push(k); }
    const n = list.length, diag = new Float64Array(n), rhs = new Float64Array(n);
    const nb = (k) => { const i = k % nx, j = (k / nx) | 0, o = []; if (i < nx - 1) o.push(k + 1); if (i > 0) o.push(k - 1); if (j < ny - 1) o.push(k + nx); if (j > 0) o.push(k - nx); return o; };
    const nbs = list.map(nb);
    for (let a = 0; a < n; a++) {
      const k = list[a];
      for (const m of nbs[a]) { if (F[m]) diag[a] += G; else if (front[m]) { diag[a] += G; rhs[a] += G * -Pc(m); } }
      if (k % nx === 0) diag[a] += 2 * G; // 입구 p=0
    }
    const x = new Float64Array(n); for (let a = 0; a < n; a++) x[a] = this.p[list[a]];
    const Ax = (v, out) => { for (let a = 0; a < n; a++) { let sum = diag[a] * v[a]; for (const m of nbs[a]) if (F[m]) sum -= G * v[idx[m]]; out[a] = sum; } };
    if (n) {
      const r = new Float64Array(n), z = new Float64Array(n), q = new Float64Array(n), Ap = new Float64Array(n);
      Ax(x, Ap); for (let a = 0; a < n; a++) r[a] = rhs[a] - Ap[a];
      for (let a = 0; a < n; a++) z[a] = r[a] / diag[a]; q.set(z);
      let rz = 0; for (let a = 0; a < n; a++) rz += r[a] * z[a];
      const bn = Math.sqrt(rhs.reduce((u, v) => u + v * v, 0)) || 1;
      for (let it = 0; it < 4 * n + 50; it++) {
        Ax(q, Ap); let qAq = 0; for (let a = 0; a < n; a++) qAq += q[a] * Ap[a];
        const al = rz / qAq; let rn = 0;
        for (let a = 0; a < n; a++) { x[a] += al * q[a]; r[a] -= al * Ap[a]; rn += r[a] * r[a]; }
        if (Math.sqrt(rn) / bn < 1e-10) break;
        for (let a = 0; a < n; a++) z[a] = r[a] / diag[a];
        let rz2 = 0; for (let a = 0; a < n; a++) rz2 += r[a] * z[a];
        const be = rz2 / rz; rz = rz2; for (let a = 0; a < n; a++) q[a] = z[a] + be * q[a];
      }
      for (let a = 0; a < n; a++) this.p[list[a]] = x[a];
    }
    // 선단 유량
    const qf = new Float64Array(N); let Qin = 0;
    for (let k = 0; k < N; k++) if (front[k]) {
      const pf = -Pc(k);
      for (const m of nb(k)) if (F[m]) qf[k] += G * (this.p[m] - pf);
      if (k % nx === 0) { const qd = 2 * G * (0 - pf); qf[k] += qd; Qin += qd; }
    }
    for (let j = 0; j < ny; j++) { const k = j * nx; if (F[k]) Qin += 2 * G * (0 - this.p[k]); }
    let QinU = Qin * 1e9 * 60, scale = 1;
    this.starved = V <= this.Vmin && QinU > Qsup;
    if (this.starved && QinU > 0) scale = Qsup / QinU;
    let rmax = 0, dtFill = Infinity;
    for (let k = 0; k < N; k++) if (front[k]) {
      const rate = qf[k] * scale / this.cellV; rmax = Math.max(rmax, Math.abs(rate));
      const tf = rate > 0 ? (1 - f[k]) / rate : rate < 0 ? f[k] / -rate : Infinity;
      if (tf > 1e-12) dtFill = Math.min(dtFill, tf);
    }
    let dt = Math.min(rmax > 0 ? 0.35 / rmax : 1, Math.max(dtFill, 1e-6) * 1.0001, dtMax);
    if (this.starved && Qsup <= 0) dt = dtMax;
    for (let k = 0; k < N; k++) if (front[k]) f[k] = Math.min(1, Math.max(0, f[k] + qf[k] * scale / this.cellV * dt));
    this.t += dt; this.steps++; this.Qin = QinU * scale;
    if (this.steps - this.lastVoid >= 5) { this.lastVoid = this.steps; this.detectVoids(); }
    return { dt, Qcell: QinU * scale };
  }
  detectVoids() { // 출구(x=L)와 단절된 미충전 영역 → 보이드
    const { nx, ny, s, f } = this, N = nx * ny, lab = new Int32Array(N).fill(0); let L = 0; const comps = [];
    for (let k0 = 0; k0 < N; k0++) {
      if (s[k0] || f[k0] >= 1 - 1e-12 || this.void[k0] || lab[k0]) continue;
      L++; const st = [k0]; lab[k0] = L; let vent = false; const mem = [];
      while (st.length) { const k = st.pop(); mem.push(k); const i = k % nx, j = (k / nx) | 0; if (i === nx - 1) vent = true;
        for (const m of [i < nx - 1 ? k + 1 : -1, i > 0 ? k - 1 : -1, j < ny - 1 ? k + nx : -1, j > 0 ? k - nx : -1])
          if (m >= 0 && !lab[m] && !s[m] && f[m] < 1 - 1e-12 && !this.void[m]) { lab[m] = L; st.push(m); } }
      comps.push({ vent, mem });
    }
    if (comps.length > 1) for (const c of comps) if (!c.vent) for (const k of c.mem) this.void[k] = 1;
  }
  stats() {
    const { nx, ny, s, f } = this; let fa = 0, va = 0, xmax = 0, xmin = 1e9;
    for (let k = 0; k < f.length; k++) if (!s[k]) { fa += f[k]; if (this.void[k]) va++; }
    for (let j = 0; j < ny; j++) { let last = 0; for (let i = 0; i < nx; i++) if (f[j * nx + i] >= 0.5) last = i + 1; xmax = Math.max(xmax, last * this.dx); xmin = Math.min(xmin, last * this.dx); }
    const openPerCol = this.nOpen / nx;
    return { xeq: fa / openPerCol * this.dx, fill: fa / this.nOpen, voidPct: va / this.nOpen * 100, xmin, xmax };
  }
}

// ---------------------------------------------------------------- 열 플랜트 + 제어기 (thermal.py 포팅)
export class ThermalPlant {
  constructor(mica = 3) { this.Ch = 74.34; this.Cc = 15.29; this.Rhc = 0.0750; this.Tamb = 25; const P65 = mica === 6 ? 6.524 : 10.387;
    this.Rtot = 40 / P65; this.Rhl = this.Rtot / 0.55; this.Rcl = this.Rtot / 0.45 + this.Rhc; this.Th = 25; this.Tc = 25; this.Ts = 25; this.lossGain = 1; }
  steadyPower(Tc) { const qcl = (Tc - this.Tamb) / this.Rcl, Th = Tc + qcl * this.Rhc; return qcl + (Th - this.Tamb) / this.Rhl; }
  step(P, dt) { const dTh = (P - (this.Th - this.Tc) / this.Rhc - (this.Th - this.Tamb) / this.Rhl) / this.Ch;
    const dTc = ((this.Th - this.Tc) / this.Rhc - this.lossGain * (this.Tc - this.Tamb) / this.Rcl) / this.Cc;
    this.Th += dTh * dt; this.Tc += dTc * dt; this.Ts += (this.Tc - this.Ts) / 1.5 * dt; }
}
export class PIBaseline { constructor() { this.Kp = 3.90; this.Ki = 0.00664; this.I = 0; this.name = '1.0 PI'; }
  reset(I0 = 0) { this.I = I0; } update(Ts, Tm, dt) { const e = Ts - Tm; this.I += this.Ki * e * dt; return this.Kp * e + this.I; } }
export class PI2 { constructor() { this.Kp = 16; this.Ki = 0.8; this.b = 1; this.Kaw = 0.5; this.ramp = 0.5; this.Cff = 1.0; this.name = '2.0 PI+FF+AW'; this.reset(); }
  reset() { this.I = 0; this.r = null; }
  update(Ts, Tm, dt, plant) { if (this.r === null) this.r = Tm; const st = Math.max(-this.ramp * dt, Math.min(this.ramp * dt, Ts - this.r)); this.r += st;
    const ff = plant.steadyPower(this.r) + this.Cff * (plant.Ch + plant.Cc) * st / dt, e = this.r - Tm, v = this.Kp * (this.b * this.r - Tm) + this.I + ff, u = Math.max(0, Math.min(30, v));
    this.I += (this.Ki * e + this.Kaw * (u - v)) * dt; return u; } }

// ---------------------------------------------------------------- 시린지 (supply.py stick-slip 포팅)
export class Syringe {
  constructor(v2 = true) { Object.assign(this, v2 ? { micro: 16, k: 600, b: 0.005, Fs: 24.5, Fk: 24 } : { micro: 4, k: 150, b: 0.04, Fs: 27, Fk: 24 });
    this.A = Math.PI * (4.7e-3) ** 2 / 4; this.uLmm = this.A * 1e-3 * 1e9; this.mmPerStep = 2 / (200 * this.micro);
    this.Cf = 5e-14; this.Rout = 2.4e13; this.pos = 0; this.xm = 0; this.xp = 0; this.p = 0; this.Vout = 0; this.priming = false; this.primed = false; this.stall = false; }
  startPriming() { if (!this.primed) this.priming = true; }
  step(Qcmd, dt) { // Qcmd µL/min → 저장부 토출 µL/min
    let v = 0;
    if (this.priming) { v = 0.2; if (this.p / 1e3 >= 0.5) { this.priming = false; this.primed = true; } }
    else v = Qcmd / 60 / this.uLmm;
    if (this.stall) v = 0;
    this.pos += v * dt; this.xm = Math.floor(this.pos / this.mmPerStep) * this.mmPerStep;
    const Fnet = this.k * Math.max(0, this.xm - this.xp - this.b) - this.p * this.A;
    let vp = 0; if (Fnet > this.Fs) vp = 2 * (Fnet - this.Fk) / this.k / dt;
    this.xp += vp * dt; const Qin = this.A * vp * 1e-3, Qout = Math.max(this.p, 0) / this.Rout;
    this.p = Math.max(0, this.p + (Qin - Qout) / this.Cf * dt); this.Vout += Qout * dt * 1e9;
    if (!this.primed && this.Vout > 0.05) this.primed = true;
    return Qout * 1e9 * 60;
  }
}

// ---------------------------------------------------------------- 안전 감독기 (safety.py 포팅, 2.0 / Rev D)
export const FAULTS = { ESTOP: '비상정지', INTERLOCK: '커버 열림', OVERTEMP: '과열', SENSOR: '온도센서 이상', COOLING: '냉각 이상', MOTOR: '모터 탈조', COMM: '통신 두절', VISION: '영상 추적 실패', SUPPLY: '공급 부족', EDM: '접점 용착', RESET_STUCK: '리셋 고착' };
const PRIO = Object.keys(FAULTS);
export class Supervisor {
  constructor(v2 = true) { this.v2 = v2; this.state = 'POWER_ON'; this.tState = 0; this.latched = []; this.root = null; this.log = []; this.resetPrev = false; this.startPrev = false; this.releasedAfterFault = true; this.resetOn = 0; this.stableSince = null; }
  detect(u) { const f = [], st = this.state, run = ['PREHEAT', 'STABLE', 'PRIMING', 'DISPENSING'].includes(st);
    if (u.estop) f.push('ESTOP'); if (u.Tcell > 75 || u.Theater > 110) f.push('OVERTEMP');
    if (st === 'DISPENSING' && u.visionLost > 0.2) f.push('VISION');
    if (!u.edmOk && ['IDLE', 'SELF_TEST', 'FAULT'].includes(st)) f.push('EDM');
    if (this.v2) { if (u.lid && run) f.push('INTERLOCK'); if (!u.sensorOk) f.push('SENSOR'); if (u.fanRpm < 500 || u.boxT > 50) f.push('COOLING');
      if (Math.abs(u.motorErr) > 40) f.push('MOTOR'); if (u.heartbeat > 0.5) f.push('COMM');
      if (st === 'DISPENSING' && u.reservoir < 2 && u.stalled > 5) f.push('SUPPLY'); if (this.resetOn > 5) f.push('RESET_STUCK'); }
    return f; }
  diagnose(f) { const s = new Set(f); if (!f.length) return null;
    if (s.has('COOLING') && s.has('OVERTEMP')) return 'COOLING'; if (s.has('SENSOR') && s.has('OVERTEMP')) return 'SENSOR';
    if (s.has('COMM') && s.has('VISION')) return 'COMM'; if (s.has('MOTOR') && s.has('SUPPLY')) return 'MOTOR';
    return f.slice().sort((a, b) => PRIO.indexOf(a) - PRIO.indexOf(b))[0]; }
  go(t, s, why) { this.log.push({ t: +t.toFixed(2), from: this.state, to: s, why }); this.state = s; this.tState = t; }
  step(t, dt, u) {
    if (!u.power) { if (this.state !== 'POWER_ON') this.go(t, 'POWER_ON', '전원 상실'); this.latched = []; return this.out(); }
    this.resetOn = u.reset ? this.resetOn + dt : 0;
    const faults = this.detect(u), rr = u.reset && !this.resetPrev, rs = u.start && !this.startPrev; this.resetPrev = u.reset; this.startPrev = u.start;
    if (faults.length && this.state !== 'FAULT') { this.latched = faults; this.root = this.v2 ? this.diagnose(faults) : null; this.releasedAfterFault = !u.reset;
      this.go(t, 'FAULT', `고장: ${faults.map((k) => FAULTS[k]).join(', ')}` + (this.root ? ` / 1차 원인: ${FAULTS[this.root]}` : '')); return this.out(); }
    const st = this.state;
    if (st === 'POWER_ON') this.go(t, 'SELF_TEST', '전원 인가 — 자동 재기동 금지');
    else if (st === 'SELF_TEST') { if (t - this.tState >= 0.5 && u.edmOk && u.sensorOk) this.go(t, 'IDLE', '자가진단 통과'); }
    else if (st === 'IDLE') { if (rs && !u.lid) this.go(t, 'PREHEAT', 'START'); }
    else if (st === 'PREHEAT') { if (Math.abs(u.Tcell - u.Tset) < 0.3) { this.stableSince ??= t; if (t - this.stableSince > 10) this.go(t, 'STABLE', '±0.3 °C 10 s 유지'); } else this.stableSince = null; }
    else if (st === 'STABLE') this.go(t, 'PRIMING', '프라이밍 시작');
    else if (st === 'PRIMING') { if (u.primed) this.go(t, 'DISPENSING', '첫 토출 감지 → 공급 시작'); }
    else if (st === 'DISPENSING') { if (u.fillDone) this.go(t, 'DONE', '충전 완료'); }
    else if (st === 'FAULT') { if (!u.reset) this.releasedAfterFault = true;
      const cleared = !faults.filter((k) => k !== 'RESET_STUCK').length && u.edmOk;
      if (cleared && rr && this.releasedAfterFault) { this.latched = []; this.root = null; this.stableSince = null; this.go(t, 'IDLE', '감시형 리셋 — 새 START 필요'); } }
    return this.out(); }
  out() { return { heater: ['PREHEAT', 'STABLE', 'PRIMING', 'DISPENSING'].includes(this.state), motor: ['PRIMING', 'DISPENSING'].includes(this.state) }; }
}

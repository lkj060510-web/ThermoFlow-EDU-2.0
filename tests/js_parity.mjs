// JS 물리엔진 ↔ Python 솔버 동등성 검증 (최종 모델): JSON 출력
import { HS2D, MidtermPlant, LegacyPI, ModelFollowPI, FilteredModelFollowPI, Motion, cadCenters } from '../simulator/src/physics.mjs';
const out = [];
for (const [gap, array] of [[100, 'plain'], [200, 'plain'], [300, 'plain'], [200, 'inline'], [200, 'staggered'], [100, 'staggered']]) {
  const g = { gap, array, d: 1.3, pitch: 3.5, L: 20, W: 20, margin: 1, hb: array === 'plain' ? null : 65, centers: array === 'plain' ? null : cadCenters(array) };
  const fl = new HS2D(g, { dx: 0.4, thetaSigma: 0 }); let t = 0;
  while (!fl.done) { const r = fl.step(45, 1e9, 1e9, 10); t += r.dt; if (r.dt === 0) break; }
  out.push({ kind: 'hs2d', gap, array, t_complete: t });
}
for (const [name, C] of [['1.0', LegacyPI], ['2.0i', ModelFollowPI], ['2.0', FilteredModelFollowPI]]) {
  const pl = new MidtermPlant(), c = new C(), T = [];
  for (let s = 0; s <= 2200; s++) { const Ts = s < 1000 ? 45 : 65; const y = pl.T; T.push(y); pl.step(c.update(Ts, y, 1), 1); }
  out.push({ kind: 'thermal', ctrl: name, T1100: T[1100], T1300: T[1300], T2199: T[2199] });
}
for (const [ver, v2, br] of [['1.0', false, false], ['2.0i', true, false], ['2.0', true, true]]) { const m = new Motion(v2, br); m.run(1.0, 30); out.push({ kind: 'motion', ver, first: m.first }); }
console.log(JSON.stringify(out));

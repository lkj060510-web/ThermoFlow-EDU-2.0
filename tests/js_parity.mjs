// JS 물리엔진 ↔ Python 솔버 동등성 검증용: JSON 으로 결과 출력
import { HS2D, ThermalPlant, PI2, Syringe } from '../simulator/src/physics.mjs';
const out = [];
for (const [gap, array] of [[100, 'plain'], [200, 'plain'], [300, 'plain'], [200, 'inline'], [200, 'staggered']]) {
  const g = { gap, array, d: 0.8, pitch: 2.0, L: 20, W: 20, margin: 1 };
  const fl = new HS2D(g, { dx: 0.4, thetaSigma: 0 }); let t = 0, V = 1e9;
  while (!fl.done) { const r = fl.step(45, V, 1e9, 10); t += r.dt; if (r.dt === 0) break; }
  out.push({ kind: 'hs2d', gap, array, t_complete: t, void: fl.stats().voidPct });
}
const pl = new ThermalPlant(3); out.push({ kind: 'plant', P65: pl.steadyPower(65) });
const s = new Syringe(false); let first = null; for (let i = 0; i < 30000; i++) { s.step(1.0, 0.01); if (first === null && s.Vout >= 0.05) first = i * 0.01; } out.push({ kind: 'syringe_v1_first', first });
console.log(JSON.stringify(out));

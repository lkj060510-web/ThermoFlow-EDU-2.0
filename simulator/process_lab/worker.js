// 공정 조건 실습실 Web Worker: engine.js 와 같은 파일에 이어 붙여 blob 으로 띄운다
let lastPost = 0;
const quant = (f, vd) => { const q = new Uint8Array(f.length); for (let k = 0; k < f.length; k++) q[k] = vd[k] ? 255 : Math.round(Math.min(1, f[k]) * 250); return q; };
onmessage = (e) => {
  const m = e.data; if (m.cmd !== 'run') return;
  const c = m.c, v2 = c.logic !== '1.0';
  const ph = preheat(c.T, v2);
  postMessage({ type: 'pre', id: m.id, ph });
  const snaps = [];
  const res = runProcess(c, (fr) => {
    const q = quant(fr.f, fr.void); snaps.push({ t: fr.t, fill: fr.st.fill * 100, q });
    const now = performance.now();
    if (now - lastPost > 45) { lastPost = now; postMessage({ type: 'frame', id: m.id, t: fr.t, q, st: fr.st, V: fr.V }); }
  }, { frameEvery: c.dx >= 0.8 ? 0.1 : 0.2 });
  snaps.push({ t: res.hist.t.at(-1), fill: res.fillPct, q: quant(res.f, res.void) });
  const { f, void: vd, solid, hmap, ...rest } = res;
  postMessage({ type: 'done', id: m.id, res: rest, snaps });
};

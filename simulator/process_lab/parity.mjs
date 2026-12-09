// 공정 조건 실습실 엔진을 integrated_24.csv (Python B·C 모드) 48개 조건과 비교한다. 실행: node simulator/process_lab/parity.mjs (약 5분)
import { runProcess, preheat } from './engine.js';
import fs from 'fs';
const lines = fs.readFileSync(new URL('../../validation/results/integrated_24.csv', import.meta.url),'utf8').replace(/^﻿/,'').trim().split('\n');
const H = lines[0].split(','); const out=[];
for (const l of lines.slice(1)) { const a=l.split(','); const r=Object.fromEntries(H.map((h,i)=>[h,a[i]]));
  let c; if (r.mode==='C 2.0') c={gap:+r.gap_um,cell:'inline',T:+r.T_C,Q:+r.Q,V0:+r.V0,logic:'2.0'};
  else if (r.mode.startsWith('B ')) c={gap:+r.gap_um,cell:'plain',T:+r.T_C,Q:+r.Q,V0:+r.V0,logic:'1.0'}; else continue;
  const js=runProcess(c); const ph=preheat(c.T, c.logic==='2.0');
  out.push({case:r.case, mode:r.mode[0], ...c, py_done:r.done==='True', py_fill:r.t_fill_s?+r.t_fill_s:null, py_void:+r.void_pct, py_pre:+r.t_preheat_s, py_first:r.first_delivery_s?+r.first_delivery_s:null, py_fillpct:+r.fill_pct,
   js_done:js.done, js_fill:js.tFill, js_void:js.voidPct, js_pre:ph.settle, js_first:js.firstDelivery, js_fillpct:js.fillPct});
  console.log(JSON.stringify(out.at(-1)));
  fs.writeFileSync(new URL('../../validation/results/process_lab_parity.json', import.meta.url), JSON.stringify(out)); }

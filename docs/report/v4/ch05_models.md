# 5. 물리 모델 및 소스 코드

## 5.1 모듈 구성

물리 모델은 Python 패키지 `src/thermoflow`로 구현하였고, 같은 모델의 실시간 버전을 브라우저 시뮬레이터 `simulator/src/physics.js`에 구현하였다. [@tbl:modtable] 은 주요 모듈의 입력, 계산 내용, 출력과 함께 연결되는 시뮬레이터 기능 및 하드웨어 설계값을 정리한 것이다.

| 모듈 (경로) | 언어 | 기능 | 입력 | 계산 | 출력 | 시뮬레이터 기능 | 하드웨어 값 |
|---|---|---|---|---|---|---|---|
| `src/thermoflow/interfaces.py` | Python | 공통 데이터 변환 | `geometry.json` | 장비 좌표 → 솔버 좌표 | 셀 형상 객체 | 셀 선택 | 간극, 범프 좌표 |
| `cad/assembly/model.py` | Python | CAD 생성 | 간극, 배열 | CadQuery 솔리드 | STEP, GLB, BOM | 3D 장비 | 부품 치수 전체 |
| `src/thermoflow/thermal_midterm.py` | Python | 열 플랜트, 온도 제어 | 설정·측정 온도 | 2극 모델, 피드포워드, PI | 히터 전력 | 예열 그래프 | 히터 30 W, 단열판 |
| `src/thermoflow/supply_midterm.py` | Python | 공급 모델 | 유량 명령 | 백래시, 강성, 마찰, 예측 제동 | 토출 유량 | 저장부, 프라이밍 | 예압 너트, 시린지 |
| `src/thermoflow/hs2d.py` | Python | 2D 유동 | 셀 형상, T, 공급 | 압력 선형계, 선단 이동 | 충전률, 보이드 | 셀 화면, 충전 시간 | 간극, 범프 |
| `src/thermoflow/vision2.py` | Python | 영상 처리 | 카메라 프레임 | 정합, 분류, 선단, 보이드 | 선단 위치, 신뢰도 | 영상 선단 | 카메라, 조명, 마커 |
| `src/thermoflow/safety_v2.py` | Python | 안전 감시 | 센서·스위치 신호 | 고장 판정, 상태 전이 | 상태, 출력 허가 | 상태 표시, 고장 주입 | 가드, E-stop, 팬 |
| `simulator/src/app.js` | JavaScript | 통합 루프 | 사용자 입력 | 모델 결합, 시간 적분 | 화면, CSV | 전체 | – |
| `simulator/server.py` | Python | 정밀 계산 서버 | 현재 조건 | 0.25 mm 격자 2D 계산 | 충전 시간, 보이드 | Python 정밀 모드 | – |

: @T 주요 모듈의 입력·계산·출력과 연결 {#tbl:modtable}

이하에서는 각 모델의 원리를 설명하고 저장소 코드에서 핵심 계산 부분을 발췌하였다. 생략한 줄은 `...`로 표시하였다.

## 5.2 공통 설계 데이터와 CAD 생성

CAD와 유동 솔버가 같은 셀을 표현하려면 좌표계가 일치해야 한다. `geometry.json`은 장비 절대 좌표(mm)로 범프 중심을 저장하며 유동 방향은 +Y이다. 유동 솔버는 셀 입구를 원점으로 하는 국부 좌표를 사용하며, `cells_from_cad_geometry()`가 이 변환을 한 곳에서 담당한다.

::: code
**① 공통 데이터 → 유동 솔버** · `src/thermoflow/interfaces.py`

```python
def cells_from_cad_geometry(obj) -> list[CellGeometry]:
    out = []
    for c in obj["configurations"]:
        X0, Y0, X1, Y1 = c["roi_mm"]; ox, oy = c["world_origin_mm"][:2]
        assert c["flow_axis"] == "+Y", c["config_id"]
        W, L = X1 - X0, Y1 - Y0
        cen = tuple(cad_to_solver(b[0] - ox, b[1] - oy, W) for b in c["bumps_mm"])
        plain = c["pattern"] == "plain"
        out.append(CellGeometry(gap_um=float(c["gap_um"]), array=c["pattern"],
                                bump_d_mm=0.8 if plain else float(c["bump_diameter_mm"]),
                                pitch_mm=2.0 if plain else float(c["pitch_mm"]), L_mm=L, W_mm=W,
                                bump_h_um=None if plain else float(c["bump_height_mm"]) * 1000.0,
                                centers_override=cen if not plain else None))
    return out
```

범프 좌표를 장비 원점 기준에서 셀 입구 기준으로 변환하고 범프 높이를 µm 단위로 바꾸어 솔버에 전달한다. 유동 방향이 +Y가 아니면 실행을 중단하여 좌표 오류를 방지한다.
:::

::: code
**② CAD 조립체 생성** · `cad/assembly/model.py`

```python
def build(gap_um=200, pattern="inline"):
    cfg = next(c for c in GEO["configurations"] if c["gap_um"] == gap_um and c["pattern"] == pattern)
    g = gap_um / 1000.0; P = {}
    ...
    # ---- 셀 모듈 (기판 상면 z = 22.0, 쿼츠 z = 22+g … 26+g)
    add("thermal_isolator", box(178, 150, 6, 222, 190, 17.7), "cell")
    add("heater", box(180, 152, 17.7, 220, 188, 18.0), "cell")
    add("spreader", box(178, 150, 18.0, 222, 190, 20.0), "cell")
    add("substrate", box(180, 152, 20.0, 220, 188, 22.0), "cell")
    add("PT100_left", box(178.2, 168, 20.0, 179.7, 172, 21.0), "cell")
```

같은 `geometry.json` 항목(`cfg`)에서 간극과 범프 배열을 읽어 조립체를 생성한다. 셀 적층의 z 좌표가 코드에 명시되어 있어 도면의 치수 체인과 해석 모델이 같은 값을 사용한다.
:::

## 5.3 온도 제어 및 공급 제어

**온도 제어.** 기존 PI 제어기는 오차만으로 출력을 결정하므로 설정이 크게 바뀌면 히터가 포화된 상태에서 적분이 누적되었다가 서서히 해소된다. 개선된 제어기는 2극 열 모델을 내부에 두고, 다음 시간 단계에 설정 온도에 도달하는 데 필요한 전력을 모델에서 역산하여 먼저 인가한다(피드포워드). 피드백은 측정값과 모델 출력의 차이만 PI로 보정한다 [3]. 모델이 정확하면 피드백의 기여는 작고, 모델과 실제가 다를 때 보정이 이루어진다. 측정값과 모델 출력에는 동일한 1차 저역통과 필터(τf = 4 s)를 적용하여 센서 잡음이 히터 전력으로 전달되는 것을 줄였고, 출력이 30 W에서 제한되면 그 차이만큼 적분을 되돌리는 역계산 방식으로 적분 누적을 방지하였다.

::: code
**③ 온도 제어 (모델추종 2자유도 PI)** · `src/thermoflow/thermal_midterm.py` (같은 식이 `physics.js` 225–234행에 있다)

```python
def __init__(self, tau_f=4.0, Kp=4.0, Ki=0.1, **kw):   # 검증·시뮬레이터와 같은 최종값
    super().__init__(Kp=Kp, Ki=Ki, **kw); self.tau_f = tau_f
def update(self, Ts, Tm, dt, plant):
    m = self.model; g = np.array(m.gain); a = np.exp(-dt / np.array(m.tau))
    base = m.T_amb + m.offset * (1 - np.exp(-self.k * dt / 800))
    y_model = base + self.xh.sum()
    base_next = m.T_amb + m.offset * (1 - np.exp(-(self.k + 1) * dt / 800))
    free = base_next + (a * self.xh).sum()
    P_ff = float(np.clip((Ts - free) / ((1 - a) * g).sum(), 0.0, self.P_ff_max))
    if self.Tf is None: self.Tf, self.Yf = Tm, y_model
    af = dt / (self.tau_f + dt) if self.tau_f > 0 else 1.0
    self.Tf += af * (Tm - self.Tf); self.Yf += af * (y_model - self.Yf)
    e = self.Yf - self.Tf
    v = P_ff + self.Kp * e + self.I
    u = float(np.clip(v, 0.0, 30.0))
    self.I += (self.Ki * e + self.Kaw * (u - v)) * dt
    self.xh = a * self.xh + (1 - a) * g * P_ff
    self.k += 1
    return u
```

`free`는 이후 전력을 인가하지 않을 때의 모델 온도이고, `P_ff`는 이를 한 단계 뒤 설정값으로 올리는 전력이다(상한 24 W). `Kaw*(u-v)`가 역계산 적분 누적 방지 항이다.
:::

제어기 파라미터는 Kp 4, Ki 0.1, τf 4 s이다. 이전 코드의 Python 기본 인자에는 Kp 8, τf 6 s가 남아 있어 검증 스크립트와 시뮬레이터의 값과 달랐으므로 기본 인자를 최종값으로 통일하였다. 검증 스크립트는 처음부터 값을 명시하여 호출하였으므로 검증 결과(정착 81 s, 외란 편차 0.74 °C)는 변하지 않았다.

**공급 제어.** 시린지가 수지를 토출하려면 먼저 리드스크루 백래시를 지나고 마개의 정지 마찰을 이길 만큼 축력이 형성되어야 한다. 기존 방식은 낮은 유량에서도 25 µL/min으로 프라이밍하였으나 축력을 고려하지 않아 첫 토출이 늦었다. 신규 방식은 100 µL/min으로 빠르게 축력을 형성하다가, 감속 중 추가로 생길 압축량 `brake`를 미리 더하여 문턱에 도달하는 순간 목표 유량으로 전환한다. 감속 거리를 고려하므로 문턱을 넘어 과도하게 토출되는 현상이 생기지 않는다.

::: code
**④ 공급 프라이밍 (예측 제동)** · `src/thermoflow/supply_midterm.py`

```python
def run_supply(version, q, t_end=900.0, dt=.02, prime=True):
    m = make(version); first = None; priming = prime; vol = [0.0]; t = 0.0; i = 0
    while t < t_end - 1e-9:
        if priming:
            if version == "1.0":
                qq = max(q, 25)
            ...
            else:  # 2.0 최종, 예측 제동: 지금 감속을 시작해도 남는 압축량까지 더해 문턱을 판단
                vg = q / (60 * m.A)
                brake = max(0.0, (m.speed ** 2 - vg ** 2) / (2 * m.accel))
                if m.force + m.stiffness * brake >= m.fs - 0.3:
                    priming = False; qq = q
                else:
                    qq = 100.0
        else:
            qq = q
        _, v = m.tick(qq, dt)
```

`brake`는 등가속 감속식 (v² − v_g²)/(2a)로 구한 잔여 이동량이며, 축강성 600 N/mm를 곱하여 축력으로 환산한다. 정지 마찰 `fs`보다 0.3 N 작은 값에서 전환한다.
:::

## 5.4 2차원 유동 솔버

간극 h가 셀 크기보다 충분히 작으면 간극 방향으로 평균한 유량 q는 압력 기울기에 비례한다(Hele-Shaw 흐름) [2].

$$ \mathbf{q} = -\frac{h^3}{12\,\mu(T)}\,\nabla p, \qquad \nabla\cdot\mathbf{q} = 0 $$

입구는 개방 저장부이므로 대기압(p = 0)이고, 자유 선단에서는 모세관 압력만큼 압력이 낮다(p = −2γcosθ/h). 범프 위에서는 국부 간극 h − h_b로 흐름 저항이 증가한다. 셀을 격자로 나누고 수지가 찬 격자의 압력을 희소 선형계로 푼 뒤, 선단 격자로 유입되는 유량만큼 충전률을 증가시킨다. 출구와 연결되지 않은 빈 영역은 공기가 갇힌 것으로 보고 보이드로 고정한다. 점도는 Arrhenius 식 μ(T) = μ₄₅·exp[B(1/T − 1/318.15)]로 계산하며 μ₄₅ = 54.3 mPa·s, B = 2811 K, 접촉각 30°를 사용한다.

::: code
**⑤ 2D 유동: 압력 선형계 조립과 풀이** · `src/thermoflow/hs2d.py`

```python
for dy, dxn in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    jy, jx = iy + dy, ix + dxn
    ...
    gi, gj = gflat[fi], gflat[jflat]
    Gij = 2 * gi * gj / (gi + gj)          # 조화평균 (면 컨덕턴스)
    # 충전-충전
    k = np.flatnonzero(isF)
    rows.append(k); cols.append(idx.ravel()[jflat[k]]); vals.append(-Gij[k])
    diag[k] += Gij[k]
    # 충전-선단 (Dirichlet p = -Pc)
    k = np.flatnonzero(isFront)
    diag[k] += Gij[k]
    rhs[k] += Gij[k] * pfix[jflat[k]]
    # 입구 (x<0 면): 반셀 거리 → 2g, p_res = 0
    if dxn == -1:
        k = np.flatnonzero(jx < 0)
        diag[k] += 2 * gi[k]
rows.append(np.arange(nF)); cols.append(np.arange(nF)); vals.append(diag)
A = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nF, nF))
p = spla.spsolve(A.tocsc(), rhs)
```

격자 사이 컨덕턴스 g ∝ h³/μ를 조화평균하여 범프 경계의 저항 변화를 반영하며, 선단은 모세관 압력, 입구는 대기압 경계 조건으로 처리한다.
:::

솔버는 매 단계 입구 유입량과 충전 체적 증가량을 비교하여 질량 오차를 기록한다. 평판 셀의 충전 시간은 1차원 해석해와 0.000 % 이내로 일치하였고, 질량 오차는 최대 2.8e-13이었다(7.2절). 개발 과정에서 빈 선단 격자에 계산상 역류가 발생하여 셀 충전 체적이 저장부 유출량보다 4.7–7.3 % 커지는 문제를 발견하였으며, 해당 격자를 그 단계에서만 차단하고 압력을 다시 계산하도록 수정하였다. 수정 후 저장부와 결합한 체적 수지 오차는 0.0004 %이다.

## 5.5 영상 처리 및 보이드 분류

카메라 영상에서 기준 마커 4개로 셀 위치를 정합한 뒤 셀 영역을 수지, 빈 영역, 보이드로 분류한다 [9]. 밝기 임계값은 Otsu 방법으로 결정하되 [10], 반사광으로 임계값이 상승하면 빈 셀 보정 밝기로 제한한다. 각 행에서 길이 6 px 이상 이어진 어두운(수지) 구간의 끝을 그 행의 선단으로 보고, 전체 행의 중앙값을 선단 위치로 출력한다. 신뢰도는 선명도와 대비를 영상의 기준 밝기로 나눈 상대값으로 계산하여 조명이 어두워져도 신뢰도가 떨어지지 않도록 하였다. 신뢰도가 낮은 영상에서는 선단 위치의 출력을 제한하고, 이 상태가 0.2 s 이상 지속되면 추적을 중단하여 잘못된 위치가 제어에 사용되지 않도록 하였다.

::: code
**⑥ 선단 추적** · `src/thermoflow/vision2.py` `Tracker2.step`

```python
for r in range(0, 300, 2):
    # 행별 선단 = 길이 6 px 이상 어두운(수지) 구간의 마지막 끝.
    run = np.convolve(closed[r].astype(int), np.ones(6, int), "valid") == 6
    k = np.flatnonzero(run)
    fronts.append((k[-1] + 6) / PX if k.size else 0.0)
fr = np.array(fronts)
x = float(np.median(fr)); iqr = float(np.subtract(*np.percentile(fr, [75, 25])))
crel = contrast / max(ref, 1.0); srel = sharp / max(ref, 1.0) ** 2
conf = min(1.0, srel / SHARP_REL_OK) * min(1.0, crel / CONTRAST_REL_OK)
...
if conf < self.conf_min:
    self.low_since = t if self.low_since is None else self.low_since
    st = "STOP" if t - self.low_since > self.stop_after_s else "LOW_CONF"
    return dict(state=st, x=None, conf=conf, held=held, dark=closed)
```

중앙값을 사용하므로 범프 뒤에서 일부 행이 지연되어도 선단 위치가 크게 흔들리지 않는다. 신뢰도 0.45 미만에서는 `x=None`을 반환하고, 0.2 s가 지나면 `STOP` 상태가 된다.
:::

::: code
**⑦ 보이드 분류** · `src/thermoflow/vision2.py`

```python
def voids_from_dark(dark, x_front_mm, bm, min_px=6, margin_mm=0.6):
    """선단 뒤쪽의 밝은 영역 중 미충전 본체와 연결되지 않은 것 = 보이드. CAD 범프 제외."""
    nd = ~dark & ~bm
    n, lab, st, _ = cv.connectedComponentsWithStats(nd.astype(np.uint8), 8)
    out = np.zeros_like(nd)
    lim = int((x_front_mm - margin_mm) * PX)
    for i in range(1, n):
        x0, y0, w, h, a = st[i]
        if a < min_px: continue
        if x0 + w >= lim: continue          # 선단에 닿거나 넘음 → 미충전 본체
        out |= lab == i
    return out
```

CAD 범프 좌표로 만든 마스크 `bm`을 제외하므로 범프가 보이드로 오판정되지 않는다. 마스크를 적용하지 않으면 범프 화소의 5.6 %(반사광 조건 26.7 %)가 보이드로 잘못 분류되었다.
:::

## 5.6 안전 감시기

안전 감시기는 POWER_ON, SELF_TEST, IDLE, PREHEAT, STABLE, PRIMING, DISPENSING, DONE, FAULT 상태를 갖는 유한 상태 기계이다. 매 단계 모든 센서 신호에서 성립하는 고장 코드를 수집하고, 고장이 하나라도 발생하면 FAULT 상태로 전이하여 히터와 모터 출력을 차단하고 고장을 래치한다. 개선된 감시기는 첫 고장 후 0.5 s 동안 동시에 발생하는 고장을 모두 기록하고, 미리 정한 인과 순서로 근본 원인을 판정한다. 예를 들어 팬 정지로 냉각 유량이 떨어진 뒤 제어함이 과열되면 근본 원인은 냉각 유량 저하로 표시된다. 리셋은 고장이 1.5 s 이상 해소되고 접촉기 접점 감시가 정상일 때, 리셋 입력의 상승 에지(누르는 순간)에서만 인정한다. 고장 발생 시점에 이미 눌려 있던 버튼은 한 번 놓아야 하며, 5 s 이상 계속 눌린 경우에는 리셋 고착 고장으로 기록한다. 리셋 후에도 새로운 START 입력이 있어야 운전을 재개한다. 하드와이어 안전릴레이는 버튼을 놓는 순간 출력을 투입하므로(4.5절), 학생은 리셋 버튼을 눌렀다 놓는 한 번의 조작으로 두 조건을 모두 만족시킨다.

::: code
**⑧ 안전 감시기 상태 전이** · `src/thermoflow/safety_v2.py` `Supervisor.step`

```python
codes = checks(s, st, new)
rise_r = s["reset"] and not self.prev_reset; rise_s = s["start"] and not self.prev_start
...
if self.state not in ("FAULT",) and codes:
    self.latched = list(codes)
    self.root = root_cause(self.latched)
    self.t_fault = t; self.good_since = None
    self.go(t, "FAULT", f"codes={self.latched}"); return
if self.state == "FAULT":
    if new and t - self.t_fault <= self.capture_s:          # 0.5 s 동안 동시 고장 수집
        for c in codes:
            if c not in self.latched: self.latched.append(c)
        self.root = root_cause(self.latched)
    ...
    if rise_r and self.good_since is not None and t - self.good_since >= 1.5 and s["edm_ok"]:
        self.go(t, "IDLE", "monitored reset: new START required")
    return
if self.state == "IDLE" and rise_s and not codes:
    self.go(t, "PREHEAT", "START")
```

리셋은 상승 에지(`rise_r`)에서, 고장이 1.5 s 이상 없고 접촉기 접점 감시(`edm_ok`)가 정상일 때만 인정한다. 리셋 후에는 IDLE 상태에서 새로운 START를 기다린다.
:::

## 5.7 시뮬레이션 실행 루프 및 Python 연동

브라우저 시뮬레이터는 화면 갱신 주기(`requestAnimationFrame`)마다 실제 경과 시간에 배속을 곱한 만큼 0.05 s 단계를 반복한다. 한 단계에서 안전 감시기, 온도 제어와 열 플랜트, 공급 모델과 저장부, 2D 유동, 영상 모델을 순서대로 계산하고, 0.5 s마다 기록과 CSV 행을 저장한 뒤 3D 장비, 셀 화면, 그래프를 갱신한다([@fig:exec]).

::: code
**⑨ 통합 루프** · `simulator/src/app.js` `tick` 과 `loop`

```javascript
function tick(dt) {
  const o = S.sup.step(S.t, dt, inputs());                        // 안전 감시기
  let P = 0; if (o.heater) P = Math.max(0, Math.min(30, S.ctrl.update(S.c.Tset, Tm, dt, S.plant)));
  S.plant.step(P, dt);                                            // 열 플랜트
  let Qcmd = 0;
  if (o.motor) {
    Qcmd = S.c.Q;
    if (S.c.v2 && S.sup.state === 'DISPENSING' && S.V < 30) Qcmd = Math.min(100, S.c.Q + (30 - S.V) * 2); // 공급 부족 피드백
  }
  ...
  S.V += Qs * dt / 60;                                            // 저장부 체적
  if (S.sup.state === 'DISPENSING' && !S.fillDone) {
    while (rem > 1e-9 && guard++ < 400 && !S.flow.done) {
      const r = S.flow.step(S.plant.Tc, S.V, Qs, rem); rem -= r.dt; S.V = Math.max(0, S.V - r.Qcell * r.dt / 60);
    }
    ...
}
function loop(now) {
  const dtw = Math.min(0.1, (now - last) / 1000); last = now; const sp = +$('speed').value;
  let simDt = dtw * sp; const h = 0.05; while (simDt > 1e-9) { const d = Math.min(h, simDt); tick(d); simDt -= d; }
  update3D(); drawCell(); readout(); charts.forEach((c) => c.draw(S.hist));
  requestAnimationFrame(loop);
}
```

안전 감시기가 허가한 출력(`o.heater`, `o.motor`)만 플랜트와 모터에 전달된다. 저장부 잔량이 30 µL 아래로 내려가면 부족분의 2배를 공급 명령에 더한다(상한 100 µL/min).
:::

브라우저의 2D 유동 계산은 실시간성을 위해 0.4 mm 격자를 사용한다(`app.js`의 `new HS2D(g, { dx: 0.4, ... })`). 정밀한 값이 필요하면 배포 패키지의 `server.py`로 Python 서버를 실행하여 같은 조건을 0.25 mm 격자로 계산할 수 있다. 시뮬레이터의 "Python 정밀 계산" 탭이 현재 조건을 `/api/hs2d`로 전송하면, 서버는 공통 데이터의 CAD 범프 좌표를 사용하여 계산한다.

::: code
**⑩ Python 정밀 계산 서버** · `simulator/server.py` `solve`

```python
def solve(q):
    gap, d, p, T, Q, V0 = f("gap", 200), f("d", 1.3), f("p", 3.5), f("T", 45), f("Q", 25), f("V0", 225)
    ...
    elif cell in ("inline", "staggered") and (gap, arr) in CAD: g = CAD[(gap, arr)]; src = "CAD 범프 좌표 (Ø1.3, 65 µm 부분 높이)"
    ...
    r = simulate_hs2d(g, T_of_t=lambda t: T, Q_supply_of_t=lambda t: Q, V0_uL=V0, fluid=fluid, dx_mm=0.25, theta_sigma_deg=6.0, seed=7, t_end=600)
```

요청 인자에서 공정 조건을 읽고, 정렬·엇갈림 셀은 공통 설계 데이터의 CAD 범프 좌표를 그대로 사용하여 0.25 mm 격자 Python 솔버를 실행한다.
:::

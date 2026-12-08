"""모사 유체 물성 (Model fluid properties).

중간고사(ThermoFlow-EDU 1.0) 보고서의 간극별 충전시간(100/200/300 um → 25.02/12.54/8.36 s,
45 °C)이 평행판 Washburn 식 x^2 = γcosθ·h·t/(3μ) 과 정확히 일치함을 확인하고,
γ=0.030 N/m, θ=30° 가정에서 μ(45 °C)=0.0543 Pa·s 를 역산하였다 (이론 역산값, 실측 아님).
온도 의존 점도는 Arrhenius 형(Andrade) 모델을 사용한다.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

R_GAS = 8.314

@dataclass(frozen=True)
class Fluid:
    name: str = "CUF 교육용 모사 수지 (glycerol-water class surrogate)"
    mu_ref: float = 0.0543        # Pa·s at T_ref (back-calculated from midterm report)
    T_ref_C: float = 45.0
    B_K: float = 2811.0           # Arrhenius 계수 B = Ea/R [K]. ISSUE-02: 중간고사 보존 코드 재실행(Codex) 충전시간 25.02→14.84 s 에서 μ(65)/μ(45)=0.593 역산 (draft1 가정 3728 K, 비 0.50 폐기)
    gamma_ref: float = 0.030      # N/m at 25 °C
    dgamma_dT: float = -1.0e-4    # N/m/K
    theta_deg: float = 30.0       # 쿼츠/유리 위 정적 접촉각
    rho: float = 1150.0           # kg/m^3

    def viscosity(self, T_C: float) -> float:
        T = T_C + 273.15
        Tr = self.T_ref_C + 273.15
        return self.mu_ref * math.exp(self.B_K * (1.0 / T - 1.0 / Tr))

    def surface_tension(self, T_C: float) -> float:
        return self.gamma_ref + self.dgamma_dT * (T_C - 25.0)

    def gamma_cos(self, T_C: float, theta_deg: float | None = None) -> float:
        th = self.theta_deg if theta_deg is None else theta_deg
        return self.surface_tension(T_C) * math.cos(math.radians(th))

# 중간고사 기준 모델은 온도 영향 없이 γcosθ 를 상수(0.02598 N/m)로 사용한 것으로 역산됨
MIDTERM_GAMMA_COS = 0.030 * math.cos(math.radians(30.0))
DEFAULT_FLUID = Fluid()

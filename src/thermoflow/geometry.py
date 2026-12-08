"""교체형 범프 배열 모사 셀 기하 (Replaceable bump-array cell geometry).

교육용 확대 모델(scale-up model): 실제 플립칩 범프(직경 ~80 µm, 피치 ~150 µm) 대신
관찰 가능한 크기(직경 0.4~1.4 mm, 피치 1.0~3.0 mm)의 기둥(pillar)을 상·하판 사이에 둔다.
CAD(cad/), 유동 솔버(hs2d, flow1d), 영상처리(vision)는 모두 이 클래스 하나의 파라미터를 공유한다.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, replace
import numpy as np

ARRAYS = ("plain", "inline", "staggered")

@dataclass(frozen=True)
class CellGeometry:
    gap_um: float = 200.0         # 상·하판 간극
    array: str = "inline"         # plain | inline | staggered
    bump_d_mm: float = 0.8        # 범프(기둥) 직경
    pitch_mm: float = 2.0         # 범프 피치 (staggered: 행 간격 = pitch·√3/2, 홀수 행 반 피치 이동)
    L_mm: float = 20.0            # 유동 방향 관찰 길이
    W_mm: float = 20.0            # 폭
    margin_mm: float = 1.0        # 입구/출구 쪽 범프 없는 여유
    bump_h_um: float | None = None          # 범프 높이. None = 상·하판을 잇는 기둥(관통). Codex MC4 파생 CAD 는 65 µm (부분 높이)
    centers_override: tuple | None = None   # CAD 인수 좌표 (솔버 좌표 x,y mm 튜플). 주면 규칙 배열 대신 사용

    def __post_init__(self):
        if self.array not in ARRAYS:
            raise ValueError(f"array must be one of {ARRAYS}")
        if self.array != "plain" and self.bump_d_mm >= self.pitch_mm * 0.95:
            raise ValueError("bump diameter must be < 0.95 × pitch")

    @property
    def h(self) -> float:
        return self.gap_um * 1e-6

    def with_(self, **kw) -> "CellGeometry":
        return replace(self, **kw)

    def bump_centers(self) -> np.ndarray:
        """범프 중심 좌표 [mm] (솔버 좌표 x: 유동 방향 = CAD +Y, y: 폭 방향 = CAD X + W/2)."""
        if self.centers_override is not None:
            return np.array(self.centers_override, dtype=float).reshape(-1, 2)
        if self.array == "plain":
            return np.zeros((0, 2))
        p = self.pitch_mm
        pts = []
        if self.array == "inline":
            dx_row = p
        else:
            dx_row = p * math.sqrt(3) / 2
        x = self.margin_mm + p / 2
        row = 0
        while x <= self.L_mm - self.margin_mm - self.bump_d_mm / 2 + 1e-9:
            off = (p / 2 if (self.array == "staggered" and row % 2) else 0.0)
            y = p / 2 + off
            while y <= self.W_mm - self.bump_d_mm / 2 - 1e-9:
                if y >= self.bump_d_mm / 2:
                    pts.append((x, y))
                y += p
            x += dx_row
            row += 1
        return np.array(pts)

    def solid_fraction(self) -> float:
        """이론적 고체 분율 φ (단위 셀 기준)."""
        if self.array == "plain":
            return 0.0
        a = math.pi * self.bump_d_mm ** 2 / 4
        if self.array == "inline":
            return a / self.pitch_mm ** 2
        return a / (self.pitch_mm ** 2 * math.sqrt(3) / 2)

    def volume_fraction(self) -> float:
        """간극 체적 중 범프가 차지하는 분율 (부분 높이 범프면 φ·h_b/h)."""
        phi = self.solid_fraction()
        return phi * (self.bump_h_um / self.gap_um) if self.bump_h_um is not None else phi

    def number_density(self) -> float:
        """범프 수밀도 [1/m^2]."""
        if self.array == "plain":
            return 0.0
        cell = self.pitch_mm ** 2 * (1.0 if self.array == "inline" else math.sqrt(3) / 2)
        return 1.0 / (cell * 1e-6)

    def raster(self, dx_mm: float) -> np.ndarray:
        """고체(범프) 마스크 [ny, nx] — True=범프. 셀 중심이 원 안이면 고체."""
        nx = int(round(self.L_mm / dx_mm))
        ny = int(round(self.W_mm / dx_mm))
        xs = (np.arange(nx) + 0.5) * dx_mm
        ys = (np.arange(ny) + 0.5) * dx_mm
        X, Y = np.meshgrid(xs, ys)
        m = np.zeros((ny, nx), bool)
        r2 = (self.bump_d_mm / 2) ** 2
        for cx, cy in self.bump_centers():
            m |= (X - cx) ** 2 + (Y - cy) ** 2 <= r2
        return m

    def label(self) -> str:
        if self.array == "plain":
            return f"G{int(self.gap_um)}-plain"
        hb = f"-h{self.bump_h_um:g}" if self.bump_h_um is not None else ""
        return f"G{int(self.gap_um)}-{self.array}-d{self.bump_d_mm:g}-p{self.pitch_mm:g}{hb}"

def standard_cells() -> list[CellGeometry]:
    """F02: 3간극 × 3배열 = 9종 표준 셀."""
    out = []
    for g in (100.0, 200.0, 300.0):
        for a in ARRAYS:
            out.append(CellGeometry(gap_um=g, array=a))
    return out

"""Codex(CAD·도면·KiCad·구조/열) ↔ Claude(소프트웨어) 인수 인터페이스.

좌표 규약 (docs/interfaces/README.md):
  CAD 셀 국부 좌표: 원점 = 관찰영역(20×20 mm) 주입 모서리의 중앙, +Y = 유동 방향, +X = 폭 방향, +Z = 위, 단위 mm.
  솔버 좌표: x_s = Y_cad (유동 방향, 0..L), y_s = X_cad + W/2 (폭 방향, 0..W).
모든 수치 항목은 data_class 를 가진다: measured(실측) | fea(수치해석) | synthetic(합성) | theory(이론) | assumed(가정) | target(목표).
"""
from __future__ import annotations
import json, os
from .geometry import CellGeometry

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_DIR = os.path.join(ROOT, "docs", "interfaces", "schemas")
DATA_CLASSES = ("measured", "fea", "synthetic", "theory", "assumed", "target")

def _validate(obj, schema_name):
    import jsonschema
    with open(os.path.join(SCHEMA_DIR, schema_name), encoding="utf-8") as f:
        jsonschema.validate(obj, json.load(f))

def load_json(path, schema_name):
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)
    _validate(obj, schema_name)
    return obj

def cad_to_solver(X, Y, W_mm=20.0):
    return Y, X + W_mm / 2

def solver_to_cad(x, y, W_mm=20.0):
    return y - W_mm / 2, x

def cells_from_handoff(obj) -> list[CellGeometry]:
    """cell_geometry.json → CellGeometry 목록. bumps_cad 가 있으면 그 좌표를 그대로 사용."""
    out = []
    for c in obj["cells"]:
        W, L = c.get("W_mm", 20.0), c.get("L_mm", 20.0)
        cen = None
        if c.get("bumps_cad"):
            cen = tuple(cad_to_solver(b[0], b[1], W) for b in c["bumps_cad"])
        out.append(CellGeometry(gap_um=float(c["gap_um"]), array=c["array"],
                                bump_d_mm=float(c.get("bump_d_mm", 0.8)), pitch_mm=float(c.get("pitch_mm", 2.0)),
                                L_mm=L, W_mm=W, margin_mm=float(c.get("margin_mm", 1.0)), centers_override=cen))
    return out

def cells_to_handoff(cells, data_class="assumed", source="thermoflow.geometry.standard_cells (규칙 배열)") -> dict:
    rows = []
    for g in cells:
        rows.append(dict(id=g.label(), gap_um=g.gap_um, array=g.array, bump_d_mm=g.bump_d_mm, pitch_mm=g.pitch_mm,
                         L_mm=g.L_mm, W_mm=g.W_mm, margin_mm=g.margin_mm,
                         bumps_cad=[list(map(lambda v: round(float(v), 4), solver_to_cad(x, y, g.W_mm))) for x, y in g.bump_centers()]))
    return dict(schema="thermoflow.cell_geometry/1", units="mm", frame="CAD cell local: origin inlet-edge center, +Y flow, +X width",
                data_class=data_class, source=source, cells=rows)


def cells_from_codex_geometry(obj) -> list[CellGeometry]:
    """Codex Phase 3 인수 geometry.json (schema_version 1) → CellGeometry 목록.
    Codex 좌표: 장비 절대 좌표 mm, world_origin_mm = 주입 모서리 중앙, 유동 +Y, roi_mm = [X0, Y0, X1, Y1]."""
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

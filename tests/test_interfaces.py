import os, sys, json, copy
import numpy as np, pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
from thermoflow.interfaces import load_json, cells_from_handoff, cad_to_solver, solver_to_cad, _validate
from thermoflow.geometry import standard_cells
EX = os.path.join(ROOT, "data", "examples")

def test_frame_roundtrip():
    for x, y in [(0, 0), (20, 20), (3.5, 12.25)]:
        X, Y = solver_to_cad(x, y)
        assert np.allclose(cad_to_solver(X, Y), (x, y))
    # 유동 방향 = CAD +Y
    X0, Y0 = solver_to_cad(0, 10); X1, Y1 = solver_to_cad(20, 10)
    assert X0 == X1 and Y1 - Y0 == 20

def test_cell_handoff_reproduces_standard_cells():
    obj = load_json(os.path.join(EX, "cell_geometry.assumed.json"), "cell_geometry.schema.json")
    cells = cells_from_handoff(obj)
    assert len(cells) == 9
    for a, b in zip(cells, standard_cells()):
        assert a.gap_um == b.gap_um and a.array == b.array
        assert np.allclose(a.bump_centers(), b.bump_centers(), atol=1e-3)
        assert (a.raster(0.4) == b.raster(0.4)).all()

@pytest.mark.parametrize("name,schema", [("thermal.assumed.json", "thermal_handoff.schema.json"),
    ("structural.assumed.json", "structural_handoff.schema.json"), ("supply_drive.assumed.json", "supply_drive.schema.json"),
    ("io_map.assumed.json", "io_map.schema.json"), ("camera.assumed.json", "camera.schema.json")])
def test_examples_valid(name, schema):
    load_json(os.path.join(EX, name), schema)

def test_schema_rejects_bad_gap_and_forced_feed():
    import jsonschema
    obj = json.load(open(os.path.join(EX, "cell_geometry.assumed.json"), encoding="utf-8"))
    bad = copy.deepcopy(obj); bad["cells"][0]["gap_um"] = 150
    with pytest.raises(jsonschema.ValidationError): _validate(bad, "cell_geometry.schema.json")
    sd = json.load(open(os.path.join(EX, "supply_drive.assumed.json"), encoding="utf-8"))
    sd["outlet"]["into"] = "cell_pressure_feed"      # 셀 강제 압송 금지
    with pytest.raises(jsonschema.ValidationError): _validate(sd, "supply_drive.schema.json")

def test_design_geometry_import():
    from thermoflow.interfaces import cells_from_cad_geometry
    obj = json.load(open(os.path.join(ROOT, "data", "design_inputs", "baseline_v1", "geometry.json"), encoding="utf-8"))
    cells = cells_from_cad_geometry(obj)
    assert len(cells) == 9 and {c.gap_um for c in cells} == {100, 200, 300}
    for c in cells:
        b = c.bump_centers()
        if c.array == "plain":
            assert len(b) == 0; continue
        assert len(b) == 25 and c.bump_h_um == 65.0 and c.bump_d_mm == 1.3
        assert b[:, 0].min() >= 0 and b[:, 0].max() <= c.L_mm and b[:, 1].min() >= 0 and b[:, 1].max() <= c.W_mm
        if c.array == "staggered":   # 홀수 행이 폭 방향(y)으로 반 피치 이동
            rows = sorted(set(np.round(b[:, 0], 3)))
            y0 = b[np.isclose(b[:, 0], rows[0]), 1].min(); y1 = b[np.isclose(b[:, 0], rows[1]), 1].min()
            assert abs((y1 - y0) - 1.75) < 1e-6

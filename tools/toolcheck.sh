#!/bin/bash
# Phase 0: 개발 도구 최소 실행 시험 (설치 확인만이 아니라 실제로 한 번 실행)
T=$(mktemp -d)
ok(){ echo "PASS | $1 | $2"; } ; ng(){ echo "FAIL | $1 | $2"; }
python3 -c "import numpy,scipy;import numpy.linalg as l;print(numpy.__version__,scipy.__version__,l.solve([[2.]], [4.])[0])" >/dev/null && ok python-numpy-scipy "$(python3 -c 'import numpy,scipy;print(numpy.__version__,scipy.__version__)')" || ng numpy
python3 -c "import cadquery as cq; s=cq.Workplane().box(1,1,1); cq.exporters.export(s,'$T/b.step'); print(cq.__version__)" >/dev/null 2>&1 && [ -s $T/b.step ] && ok cadquery "STEP export $(python3 -c 'import cadquery;print(cadquery.__version__)')" || ng cadquery "STEP export"
python3 -c "import gmsh;gmsh.initialize();gmsh.option.setNumber('General.Terminal',0);gmsh.model.occ.addBox(0,0,0,1,1,1);gmsh.model.occ.synchronize();gmsh.model.mesh.generate(3);print(len(gmsh.model.mesh.getNodes()[0]))" >/dev/null 2>&1 && ok gmsh "3D mesh $(python3 -c 'import gmsh;print(gmsh.__version__)')" || ng gmsh mesh
printf '*NODE\n1,0,0,0\n2,1,0,0\n3,0,1,0\n4,0,0,1\n*ELEMENT,TYPE=C3D4,ELSET=E\n1,1,2,3,4\n*MATERIAL,NAME=S\n*ELASTIC\n2e5,0.3\n*SOLID SECTION,ELSET=E,MATERIAL=S\n*STEP\n*STATIC\n*BOUNDARY\n1,1,3\n2,2,3\n3,3\n*CLOAD\n4,3,1.\n*NODE FILE\nU\n*END STEP\n' > $T/t.inp; (cd $T && ccx t >/dev/null 2>&1) && grep -q DISP $T/t.frd && ok calculix "$(ccx -v 2>/dev/null | head -1 | tr -d '\n')" || ng calculix solve
printf 'rc\nV1 1 0 1\nR1 1 2 1k\nC1 2 0 1u\n.control\ntran 1u 5m\nmeas tran v2 find v(2) at=5m\nquit\n.endc\n.end\n' > $T/rc.cir; ngspice -b $T/rc.cir 2>&1 | grep -q v2 && ok ngspice "$(ngspice -v 2>/dev/null | grep -o 'ngspice-[0-9]*' | head -1)" || ng ngspice
kicad-cli version >/dev/null 2>&1 && ok kicad-cli "$(kicad-cli version) (sch export netlist 사용, ERC 명령은 8.0 부터라 없음)" || ng kicad-cli
python3 -c "import cv2,numpy as np;im=np.zeros((50,50),np.uint8);im[10:20,10:20]=255;print(cv2.connectedComponents(im)[0])" >/dev/null && ok opencv "$(python3 -c 'import cv2;print(cv2.__version__)')" || ng opencv
python3 -c "import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p;p.plot([1,2]);p.savefig('$T/a.png')" && ok matplotlib "$(python3 -c 'import matplotlib;print(matplotlib.__version__)')" || ng matplotlib
node -e "console.log(1+1)" >/dev/null && ok node "$(node -v)" || ng node
[ -f /tmp/npmx/node_modules/three/package.json ] && ok three.js "$(node -p "require('/tmp/npmx/node_modules/three/package.json').version")" || ng three.js
/tmp/npmx/node_modules/.bin/esbuild --version >/dev/null 2>&1 && ok esbuild "$(/tmp/npmx/node_modules/.bin/esbuild --version)" || ng esbuild
/usr/bin/google-chrome --version >/dev/null 2>&1 && ok "chrome(WebGL swiftshader)" "$(/usr/bin/google-chrome --version)" || ng chrome
ffmpeg -loglevel error -f lavfi -i testsrc=d=1 -y $T/t.mp4 && ok ffmpeg "$(ffmpeg -version | head -1 | cut -d' ' -f1-3)" || ng ffmpeg
espeak-ng -v ko -w $T/t.wav "시험" && ok espeak-ng "$(espeak-ng --version | head -1)" || ng espeak-ng
git --version >/dev/null && ok git "$(git --version)" || ng git
python3 -c "import ezdxf;d=ezdxf.new();d.modelspace().add_line((0,0),(1,1));d.saveas('$T/a.dxf')" && ok ezdxf "$(python3 -c 'import ezdxf;print(ezdxf.__version__)')" || ng ezdxf
which freecad freecadcmd FreeCADCmd >/dev/null 2>&1 && ok freecad "" || ng freecad "미설치 — CadQuery(OCP) 로 대체"

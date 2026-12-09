# 관찰 셀과 장비 CAD

| 파일 또는 경로 | 용도 |
| --- | --- |
| [model.py](assembly/model.py) | 간극과 범프 배열을 입력받아 기판·스페이서·석영 상판과 장비 조립체를 구성한다. |
| [build.py](assembly/build.py) | 전체 조립체와 부품 STEP, 3D 시뮬레이터용 GLB를 생성한다. |
| [optimized_cell.py](assembly/optimized_cell.py) | 최적화로 선정한 배열을 CAD 좌표로 변환하고 간극별 셀 도면을 생성한다. |
| [out](assembly/out/) | CAD 편집기에 가져올 STEP과 브라우저용 GLB. 셀별 모델은 cells, 부품별 모델은 parts에 있다. |

CadQuery가 있는 프로젝트 작업 사본에서 `python cad/assembly/build.py`를 실행한다. 생성 결과는 작업 사본에 저장한다.

# Detection 첫 실습: DET-002

이 문서는 프로젝트 루트(`2026-fall-semester-capstone/`)를 기준으로 한다.
현재 구현은 **정규화된 Common Event**를 입력으로 받으며, Kali 공격 명령이나
AWS 접근이 필요 없다.

## 1. 기존 코드 확인

```bash
git status --short
python3 --version
```

미커밋 작업이 있으면 보존한 다음 진행한다. 기본 테스트는 Python 표준 라이브러리로
실행된다. `jsonschema`가 설치되지 않은 환경에서는 JSON Schema 테스트 한 개만 건너뛴다.

## 2. 테스트 실행

```bash
python3 -m unittest discover -s detection-correlation/tests -v
```

주요 확인 사항:
- 합성 SQLi 입력 `id=1%27`은 의심 이벤트로 판정됨
- 정상 `id=1`과 단순 페이지 방문은 탐지되지 않음
- 샘플의 비밀 쿼리 값이 탐지 결과에 노출되지 않음
- 실제 BASE-001 Nginx 9건 + Suricata 9건은 탐지 0건을 기대
- 테스트에서 실제 AWS 공격이나 DB 연동을 수행하지 않음

## 3. 실제 백엔드 파일 입력으로 연결해보기 (선택)

아래 명령은 원본 샘플을 **읽고**, 임시 디렉터리에 정규화 결과를 만든다.
`--output-dir`은 매번 새 디렉터리를 사용한다.

```bash
OUT_DIR=$(mktemp -d)
PYTHONPATH=backend python3 -m app.ingestion.cli \
  --nginx lab/samples/nginx/baseline-001.log \
  --suricata lab/samples/suricata/baseline-001.jsonl \
  --nginx-source-id baseline-001-nginx \
  --suricata-source-id baseline-001-suricata \
  --output-dir "$OUT_DIR"

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input "$OUT_DIR/events-nginx.jsonl"

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input "$OUT_DIR/events-suricata.jsonl"
```

마지막 두 명령은 정상 Baseline이므로 **탐지 출력이 없는 것**이 기대 결과다.
중간에 오류가 발생하면 생성 파일을 바로 삭제하기 전에 원인을 확인한다.

## 4. 합성 공격 입력으로 판정 결과 확인

```bash
python3 - <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, 'detection-correlation')
from detection_engine import detect_det002

event = json.loads(Path('docs/specs/examples/synthetic-web-event.json').read_text())
result = detect_det002(event)
print(json.dumps(result, indent=2, ensure_ascii=False))
PY
```

여기서 출력되는 결과는 **합성 데이터에 대한 탐지**다. 실제 공격 성공이나
실제 WEB-001 탐지 검증이 끝났다는 의미는 아니다.

## 5. 다음 작업

- Lab: 실제 WEB-001의 공개 가능한 정제 Event/요청별 Ground Truth 확보
- Backend: `Detection Result v0.1.0`를 Repository에 저장하는 인계 규칙 협의
- Detection: 실제 WEB-001과 NOISE로 오탐·미탐 평가, 규칙 수정 이력 기록
- Correlation: 동일 IP·가까운 시각만으로 사건을 합치지 않는 기준 설계

# Detection 첫 실습: DET-002

> 2026-11-28 최신 통합 후보 #159: CI 3종/6 jobs 성공. [설치 및 실행 재현 가이드](../docs/reproduction-guide.md]()가 최신 코드 기준, 환경, DB 없는 검증 및 격리 CI/현장 실행의 구분을 안내한다. 아래 날짜가 명시된 설명은 기존 시점의 역사적 기록이며 현재 기능 상태는 최신 가이드와 [종합 검증](../docs/evaluation/scenario-b-consolidated-validation-20261128.md]()을 우선한다. main 미병합, 실제 Lab 및 운영 승인 별도.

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

## 5. 실제 WEB-001 정제본: Ingestion → Detection → Correlation

실제 WEB-001 후보 데이터셋은 비공개 로컬 경로에 있으며 이 저장소에는 포함되지 않는다. 전제 조건은 Kali 환경에 `$HOME/capstone-private/web001/web001-nginx.log`(3줄), `web001-suricata.jsonl`(3줄)가 존재하는 것이다. 두 파일은 최종 Ground Truth가 아닌 **정제 후보 데이터**다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077
WEB001_OUT=$(mktemp -d)

PYTHONPATH=backend python3 -m app.ingestion.cli \
  --nginx "$HOME/capstone-private/web001/web001-nginx.log" \
  --suricata "$HOME/capstone-private/web001/web001-suricata.jsonl" \
  --nginx-source-id WEB-001-nginx \
  --suricata-source-id WEB-001-suricata \
  --output-dir "$WEB001_OUT"

for source in nginx suricata; do
  PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
    --input "$WEB001_OUT/events-$source.jsonl" \
    > "$WEB001_OUT/detections-$source.jsonl"
done

PYTHONPATH=detection-correlation python3 -m detection_engine.correlation \
  --events-nginx "$WEB001_OUT/events-nginx.jsonl" \
  --events-suricata "$WEB001_OUT/events-suricata.jsonl" \
  --detections-nginx "$WEB001_OUT/detections-nginx.jsonl" \
  --detections-suricata "$WEB001_OUT/detections-suricata.jsonl" \
  > "$WEB001_OUT/correlation-candidates.jsonl"

wc -l "$WEB001_OUT"/*.jsonl
```

2026-11-04 실제 Kali 검증에서는 Nginx/Suricata Event 각 3건, Detection 각 1건, Correlation 후보 1건이 생성됐다. 후보가 연결한 Event·Detection은 각 2개였고 시간 차이는 0.211초, `evidence_kind=inferred`였다. 이는 같은 HTTP 요청의 복수 관측 가능성을 나타내며 공격 성공·완전한 Incident 재구성의 증거가 아니다. 세부 조건과 검증 한계는 [진행 기록](../docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md]()을 참고한다.


## 6. GitHub Actions 자동 회귀 검증 (PR)

[Detection Correlation Unit and Contract Tests](../.github/workflows/detection-correlation-tests.yml]()는 Detection 코드, Backend Repository 검증 함수, 공통 JSON Schema 또는 워크플로 자체가 변경된 Pull Request에서 실행되도록 작성한 CI 구성이다. GitHub Actions는 `ubuntu-24.04`, Python `3.11`의 독립된 실행 환경을 사용한다.

검증 순서는 Python 소스 컴파일 → Detection 전체 `unittest` → Backend Incident/Detection Repository의 인메모리 유효성 테스트 → JSON Schema 예시 및 참조 검증이다. 실제 PostgreSQL 서버를 띄우거나 실습 AWS/Kali에 접속하지 않는다.

로컬에서 동일한 검증 절차를 재현하려면 프로젝트 루트에서 아래 명령을 사용한다.

```bash
python3 -m pip install -r backend/requirements.txt -r detection-correlation/requirements-dev.txt
python3 -m compileall -q detection-correlation/detection_engine detection-correlation/tests
PYTHONPATH=backend:detection-correlation python3 -m unittest discover -s detection-correlation/tests -v
PYTHONPATH=backend python3 -m unittest discover -s backend/tests -p test_incident_repository.py -v
PYTHONPATH=backend python3 -m unittest discover -s backend/tests -p test_result_repository.py -v
python3 docs/specs/scripts/validate_contracts.py
```

새 패키지를 설치하기 전에는 프로젝트용 가상환경에서 실행한다. 위 명령은 코드와 합성 샘플을 시험하며 실제 로그의 무결성, RECON-001/WEB-001 Run 동일성, PostgreSQL 저장·API 응답의 정상 동작을 보증하지 않는다. GitHub Actions의 상태가 `success`인지, 실제로 워크플로가 시작됐는지는 PR의 **Checks**에서 별도로 확인해야 한다.

## 7. 다음 작업


- Lab: WEB-001 공유 가능한 익명화 샘플 검토 및 요청별 최종 Ground Truth 확정
- Backend: Detection Result 영속 저장과 Correlation Reason 연동 계약 합의
- Detection: BASE-001과 NOISE, 비공격 작은따옴표 사례로 오탐·미탐 평가
- Correlation: 시간 창, Reverse Proxy 주소 의미, 중복 요청 모호성, Incident Model 매핑 추가 검증

## 8. BASE-001 실측 정상 로그 + 합성 SQLi 레코드로 HTTP Incident 경로 검증

이 테스트는 저장소의 **정제된 실제 BASE-001 정상 로그**를 입력으로
Backend Parser/Normalizer → DET-002 → 교차 소스 Correlation → HTTP-only Incident
후보 생성까지 호출한다. 별도로 테스트 코드가 **가상 SQLi 요청**을 Nginx와
Suricata 원본 형식으로 덧붙여 탐지 경로의 양성 사례를 만든다.

```bash
PYTHONPATH=backend:detection-correlation python3 -m unittest \
  discover -s detection-correlation/tests -p test_raw_log_to_incident.py -v
```

검증 목표:

- BASE-001 정상 9+9건은 DET-002 / Correlation 후보 **0건**
- 합성 HTTP 요청을 각 원본 로그에 1건씩 추가했을 때 정상 Event 9+9건과
  추가 Event 1+1건 → DET-002 각 1건 → inferred HTTP 후보 1건 →
  `Incident v0.1.0` candidate 1건
- Nginx/Suricata 가운데 한쪽만 합성 요청이 있으면 관계 후보 0건
- 최초 생성한 HTTP 후보에 이후 중복 HTTP 관측이 추가되면 1:1 관계가
  모호해지므로 Incident 재구성을 거부
- 탐지 후보에는 실제 URL/IP를 출력하지 않으며, 구조는 공식 Incident
  JSON Schema를 통과해야 함

이 테스트는 외부 AWS/Kali 환경에 접속하지 않고 DB 쓰기도 수행하지 않는다.
여기서 **양성 사례는 실측 공격이 아니라 테스트에서 생성한 합성 레코드**다.
실제 WEB-001 정제본/요청별 Ground Truth와 연속된 Scenario B 검증을
대체하지 않으며, 기존 RECON-001과 WEB-001을 동일 Run으로 취급하지 않는다.

또한 HTTP 후보 재검증은 함수 호출자에게 **실제로 제공된 Event/Detection
집합** 안에서만 모호성을 검사한다. 전체 Run 데이터가 빠짐없이 전달되었는지
보증하거나 그 출처를 인증하는 기능은 아니다.

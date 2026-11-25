# Scenario B — Multi-Run Evaluation

2026-11-25 KST / [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) / head `fcbc8c73df60603602f3cc200cabdbdfc2501c72` / Draft, #111 기반.

## 1. 목적과 범위

여러 정상·양성·혼합 실험의 평가 결과를 각각 재검증하고 대상별로 합산한다. 이미 집계한 숫자만 받아 재합산하지 않고, 각 Run의 reviewed Events, review, saved preview, 이전 receipt 및 독립 labels를 #111의 검증 절차에 다시 통과시킨다. 기존 탐지·상관분석 정책, JSON/CSV 평가 입력과 단일 Run 계약은 유지한다.

## 2. 입력 및 독립성

한 실행에 2–100개의 독립 Run을 지정한다. 각 Run은 [prediction matching 계약](scenario-b-prediction-matching.md)의 5개 입력을 제공한다. 실제 평가 전 평가 단위, rule/version, 분석 정책, 센서 관측 범위, 레이블 기준을 동일 평가 집단으로 비교 가능한지 검토한다. 합성 자료와 실제 검토 자료를 혼합하지 않는다.

- 동일 Run ID, 공유 Event ID, 동일 canonical raw_ref 객체 또는 동일 Event 집합 digest가 Run 간 발견되면 전체 실행을 거부한다.
- 원본 참조는 실제 원본 구획 및 record locator를 식별해야 한다. 별도 파일마다 동일 locator를 쓰는 경우 출처 구획을 올바르게 관리해야 한다. 충돌을 없애기 위해 ID나 hash를 임의로 바꾸지 않는다.
- 서로 다른 ID/hash는 실제 독립성 또는 같은 정책의 적용을 증명하지 않는다. 서로 다른 파일에 복제한 원본/동일 행위, 시간 범위 중복, 과도한 샘플링, 평가 단위 불일치 등은 외부 검토가 필요하다.
- 특정 Run에서 증거가 부족하면 독립 검토의 excluded 행 또는 별도 실패 기록으로 관리한다. 실패한 Run을 무단으로 생략하지 않는다. CLI에 유효 Run만 전달할 수 있으며 실패/미수집 Run 전체 목록은 별도로 보고한다.

## 3. 비공개 파일 bundle

기존 private-run 디렉터리에 bundle.json을 두고 실제 경로를 작성한다. 예시는 경로 구조만 나타내며 실측 자료가 아니다.

```json
{
  "events": [
    "reviewed/events-nginx.jsonl",
    "reviewed/events-suricata.jsonl",
    "reviewed/events-auditd.jsonl"
  ],
  "review": "reviewed/review.json",
  "report": "reports/scenario-b-preview.json",
  "receipt": "reports/replay-receipt.json",
  "labels": "labels/independent-opportunities.json"
}
```

경로는 bundle.json 기준 상대 경로 또는 승인된 절대 경로. 정확히 다섯 키만 허용한다. 입력은 실행자가 신뢰하고 승인한 private 파일이어야 한다. 이 CLI는 파일 경로 sandbox가 아니며 파일 전체를 메모리에 읽는다. 임의 외부 bundle 실행, 대규모 데이터 처리에는 사용하지 않는다.

```bash
umask 077
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_multi_run \
  --run "${RUN_A_DIR:?}/bundle.json" \
  --run "${RUN_B_DIR:?}/bundle.json"
```

project root, 필요한 의존성이 설치된 격리 환경 및 #113 구현 브랜치에서 실행한다. 추가 Run은 --run 반복. 모든 입력은 Git 밖의 승인된 비공개 저장소에 있어야 한다. 성공 시 stdout JSON, 오류 시 종료코드 2 및 일반 오류. 기존 파일을 수정하거나 DB에 저장하지 않는다. 결과 저장 시 기존 파일을 덮어쓰지 않는다.

## 4. 집계 정책

각 대상별 TP/FP/TN/FN을 모든 유효 Run에서 합산하고 같은 계산 함수로 Precision/Recall/F1/FPR/FNR을 계산한다. Run별 지표의 산술 평균이 아니다. 대상 간 지표를 합산하지 않는다.

합성 산술 예시: Run A의 TP=2, FP=0, Run B의 TP=0, FP=3이면 pooled Precision은 2/(2+3)=0.4다. 각 Run Precision 1과 0의 단순 평균 0.5와 다르다. 이 값은 테스트 예시이며 프로젝트 성능이 아니다.

- 제외 건수와 이유, emitted/unmatched/matched_excluded를 합산한다.
- 어떤 Run에서라도 해당 대상의 emitted prediction이 대응되지 않으면 coverage_blocked_runs를 기록하고 pooled metrics=null. 다른 Run만 조용히 합산하지 않는다.
- 평가 사례가 없는 대상은 metrics=null. 분모 0인 비율은 null. 평가 표본이 없거나 제외된 Run은 정상(TN)으로 간주하지 않는다.
- 출력의 per_run은 입력 순서에 따른 run_index 및 기존 단일 Run 집계이다. 실제 Run ID, Event ID, case ID, raw_ref, 검토자 또는 원본 값을 출력하지 않는다.
- replay_verified=true, ground_truth_authenticated=false, independence_authenticated=false. 실측 검토와 평가 설계는 외부 책임이다.

## 5. 검증 및 미완료

합성 테스트에서 불균형 표본의 합산, 미대응 결과에 따른 지표 보류, 제외/정의되지 않은 지표, 중복·혼합 Run 거부, receipt 불일치 및 CLI 검증을 수행하도록 작성했다. CI snapshot: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 여러 Run 평가, 대표성·독립성·공통 정책 검토, 실측 성능 보고는 아직 수행하지 않았다. DB/Frontend/기존 Lab 코드 변경 없음.

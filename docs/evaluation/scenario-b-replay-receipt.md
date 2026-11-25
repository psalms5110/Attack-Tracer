# Scenario B — Offline Replay Receipt

2026-11-25 KST / [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) / head `b6a680be611828beda2c21a29c2fd2b8da1ebd5e` / Draft, #108 기반.

## 목적

실제 검토된 Event 및 review 입력으로 생성한 offline preview를 보존한 뒤 다시 계산하여 동일한 결과인지 확인한다. 기존 runner, 규칙, 저장 및 API 계약은 변경하지 않는다. 이 기능은 입력 로그 파싱부터 전체 실측을 수행하는 일괄 실행기가 아니며, 정규화 및 외부 검토를 완료한 자료를 사용한다.

## 실행

승인된 비공개 Linux 분석 환경의 project root에서, #110의 구현 브랜치 및 기존 runner 의존성을 사용한다. RUN_DIR은 repo 외부에 이미 존재하는 접근 제한 작업 폴더를 가리켜야 한다. 실제 파일을 확인하고 [실측 인수 절차](scenario-b-lab-handoff.md)를 따른다.

```bash
umask 077
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_replay \
  --events "${RUN_DIR:?}/reviewed/events-nginx.jsonl" \
  --events "$RUN_DIR/reviewed/events-suricata.jsonl" \
  --events "$RUN_DIR/reviewed/events-auditd.jsonl" \
  --review "$RUN_DIR/reviewed/review.json" \
  --report "$RUN_DIR/reports/scenario-b-preview.json"
```

성공 시 stdout에 receipt JSON, 실패 시 일반 오류와 종료코드 2. 기존 preview는 수정하지 않는다. 최초 결과를 별도 비공개 파일로 보존할 때는 새 파일만 생성하고 종료코드 0을 확인한다. 실패 시 빈/불완전 파일은 유효한 receipt가 아니다. 이후 비교 시 같은 인자에 `--expected-receipt "$RUN_DIR/reports/replay-receipt.json"`을 추가한다. 비교 대상 파일을 임의로 다시 생성하거나 바꿔서 일치시키지 않는다.

## 계약

| 필드 | 의미 |
| --- | --- |
| schema_version | 1.0 (receipt 전용, 평가 JSON과 별개) |
| status | candidate_preview 또는 no_complete_candidate |
| detected_at | 기존 preview의 UTC 생성 시각 |
| event_count / source_counts | 검토된 전체 Run Event 수 및 nginx/suricata/auditd별 수 |
| detection_counts | DET-001–004별 탐지 수 |
| candidate | 완전 후보의 Event/Detection/Reason/Node/Edge 및 observed/inferred edge 수; 없으면 null |
| events_sha256 | Event ID로 정렬한 전체 입력 Event 배열의 canonical JSON SHA-256 |
| review_sha256 | 전체 review 객체의 canonical JSON SHA-256 |
| report_sha256 | 전체 재생성 report의 canonical JSON SHA-256 |
| replay_verified | true (현재 입력 재실행과 일치) |
| external_review_authenticated / database_written | false |

Canonical JSON은 Python json.dumps sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False, UTF-8이다. 원본 파일 바이트 해시와 다르며 객체 키/공백 및 Event 파일 순서 차이는 무시한다. review 배열 및 report 배열 순서는 보존한다. bool과 숫자의 느슨한 Python 비교 대신 canonical byte 비교를 사용한다. 검증기는 검토된 manifest membership 및 기존 schema/gate/replay 검사를 모두 재실행한다. 최초 receipt 없이 재실행하는 경우 결과에 영향을 주지 않는 입력 변경을 과거 입력과 구분할 수 없다. 과거에 별도로 보존한 신뢰할 수 있는 receipt와 비교해야 한다. SHA-256은 서명/원본 진위/검토자 인증/실제 실행 일시 증명 수단이 아니다.

## 검증 및 운영 한계

- 완전 합성 fixture: 8 Events, 5 Detections, 4 Reasons, 9 Nodes, 11 Edges (8 observed / 3 inferred). 실측 결과 아님.
- 불완전 후보도 유효한 실행이며 candidate=null로 유지. 이를 정상이나 개별 게이트 음성으로 자동 변환하지 않는다.
- 원본 값/ID/리뷰 문맥은 stdout receipt에 포함하지 않으나 해시 및 집계도 비공개로 취급한다. raw log/증거 보존 및 exact commit/정책 기록은 별도로 관리한다.
- CLI는 파일을 메모리에 읽으므로 대규모 데이터용 스트리밍/성능 시험은 범위 밖이다. DB readback/persistence, 원본 파일의 해시, CSV 평가 레이블 매칭 자동화는 별도 작업이다.
- 신규 합성 테스트: 완전/불완전 결과, 순서 불변성, 입력/보고서/receipt 불일치, CLI 실패 시 비공개 값 비출력. CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270): in_progress.

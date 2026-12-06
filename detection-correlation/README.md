# Detection / Correlation

> 최종 기능 통합(2026-12-07): main `439b98b`. DET-001~004, 검토 기반 Scenario B 후보 조합, Witness 및 독립 평가 도구, 저장/API/UI 연계가 통합됐다. #200 회귀 797/797 및 AWS 제한 진단 10/10(실행자 보고), #194와 #183 CI 각각 5/5. 실제 전체 Run 및 독립 평가·운영 배포 미검증. [최종 검증 기록](../docs/validation.md). 이하 날짜가 붙은 이전 상태는 역사적 기록이다.

> 2026-12-06 최신 체크포인트: Kali 제한 로컬 Witness 9/9 및 Detection 777/777 PASS(작업자 보고, `4f71b93`); #198 `96b9b72` CI 3/3 성공 및 Detection 병합 `9d0a712`. #199 통합 후보 반영/신규 CI 대기. 실제 동일 Run, 독립 Ground Truth, DB/UI 인수, 운영 배포는 미검증. 패치 bpftrace 및 고정 child 실험에 한정하며 capture completeness, ownership, NAT validity, stock CLI는 미검증. [중간점검](../docs/history/project-status-2026-12-06.md) · [재개 지침](../docs/evaluation/v08-detection-resume-and-handoff.md). 아래 이전 기록은 보존한다.


> 2026-11-28 최신 통합 후보 #159: CI 3종/6 jobs 성공. [설치 및 실행 재현 가이드](../docs/history/reproduction-guide.md)가 최신 코드 기준, 환경, DB 없는 검증 및 격리 CI/현장 실행의 구분을 안내한다. 아래 날짜가 명시된 설명은 기존 시점의 역사적 기록이며 현재 기능 상태는 최신 가이드와 [종합 검증](../docs/evaluation/scenario-b-consolidated-validation-20261128.md)을 우선한다. main 미병합, 실제 Lab 및 운영 승인 별도.

이 디렉터리는 Backend가 생성한 **Common Event v0.1.0**을 해석하여 Detection Result를 생성하고, 서로 다른 로그 소스의 관측 관계를 설명 가능한 후보로 연결하는 구현을 관리한다.

## 검증 상태 (2026-11-25, 역사적 기록)

| 범위 | 검증 | 근거 |
| --- | --- | --- |
| DET-001/002 및 Recon-Web | main 실측 후보 검증 (7 Event, 3 Detection, 1 Correlation, 0 Incident) | [11/19 기록](../docs/progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) |
| DET-003/004 | 합성 CI · Draft | [#87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) / [#88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) |
| Web-Host / Host-Outbound | 검토된 연결·Snapshot·Run 경계 기반 합성 CI · Draft | [#89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) / [#90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) |
| Full Scenario B / Attack Path / Storage Handoff | 합성 CI · Draft | [#91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) / [#92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) / [#93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) |
| PostgreSQL / API / UI | 합성 통합 CI · Draft | [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) / [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) |
| RAW auditd → DET-003 | 독립 합성 CI · Draft | [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) |
| 정량 평가 | 평가 도구 Draft, 실제 Ground Truth 필요 | [#77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) / [평가 계획](../docs/history/evaluation-and-demo-plan.md) |

네 가지 Rule과 세 단계 관계의 초기 구현은 합성 검증됐다. 실제 Host/Outbound 근거, 전체 실측, 정책 승인, 통합 병합은 남아 있다. [상세 상태와 CI](../docs/history/project-status-2026-11-25.md). 아래 표와 주의사항은 11/15 작성 당시의 기록이며 최신 검증 결과와 구별한다.

## 기존 구현 스냅샷 (2026-11-15)

| 구성 | 구현 범위 | 상태 |
| --- | --- | --- |
| DET-001 | Suricata TCP Flow 4개 고유 목적지 포트/60초 후보 | 합성 60개 전체 회귀 테스트 통과(2026-11-12), 실제 RECON-001 미검증 |
| DET-002 | DVWA SQLi 실습 경로에서 GET `id` 파라미터의 작은따옴표 관측 | MVP 구현, WEB-001 정제 로그로 검증 |
| Cross-source Correlation | Nginx·Suricata DET-002 Event의 HTTP 특징·시각 대응 비교 | MVP 후보 생성, `inferred` |
| Recon → Web Correlation Gate | 외부에서 검증된 동일 Run, 네트워크 식별자, 순서 확인 시에만 `inferred` 후보 | 초기 구현, 합성 테스트 26개 통과·실측 미검증 |
| Recon → Web Reason Handoff | Phase 6 후보를 Incident v0.1 Reason과 미영속화 Provenance로 분리·검증 | Phase 7 초기 구현, 합성 18건 중 17 통과·1 Skip (실측·DB 미검증) |
| Reason Provenance Record | 기존 Backend Reason과 구조적 Evidence 메타데이터를 오프라인 객체로 결합·검증 | Phase 5/7 프로토타입, 합성 22건 통과·DB 영속화 미구현 |
| HTTP-only Incident Candidate | Nginx·Suricata의 동일 요청 복수 관측 2 Event를 Incident v0.1.0 `candidate`로 구성 | PR #33 초기 구현, WEB-001 정제 입력 후보 1건 실행 보고, DB 미검증 |
| Incident Path Integration (Preview) | 단일 Verified Run에서 Recon→Web 및 선택적 동일 HTTP 요청 Reason을 한 후보로 결합 | 신규 코드 작성, 부분 체크아웃 합성 84건 OK(1 Skip), GitHub 정확한 Checkout 전체 회귀·실측 미검증 |
| Run Evidence Scope Preflight | 외부 검토 Manifest의 Event/Detection 로드 완전성 및 Run 경계 검사, 기존 Recon→Web 게이트 재실행 | 합성 테스트 17건·전체 Detection CI 통과, 실제 Lab 인증 기능 아님 |
| Full Scenario B Incident Reconstruction | Recon → Web → Host → Outbound 전 단계의 근거 기반 Incident | 미구현 |
| Detection 평가 | Ground Truth 기반 TP/FP/TN/FN, Precision/Recall/F1 | 진행 필요 |

## 코드와 문서

- [실행·테스트 안내](GETTING_STARTED.md)
- [Rule 구현](detection_engine/rules.py) / [Detection CLI](detection_engine/cli.py)
- [Correlation 구현·CLI](detection_engine/correlation.py)
- [DET-001 Network Recon 규칙](detection_engine/recon.py) / [규칙 설명](../docs/detection/recon-det001.md)
- [Recon → Web 증거 검증 게이트](detection_engine/recon_web.py) / [검증 전제와 사용법](../docs/correlation/recon-web-evidence-gate.md)
- [Run 입력 사전 검사](detection_engine/run_preflight.py) / [Lab 인계·사용법](../docs/correlation/run-evidence-preflight.md)
- [Recon → Web Reason 인계 어댑터](detection_engine/recon_web_handoff.py) / [Phase 7 인계 계약·저장 제약](../docs/correlation/recon-web-handoff.md)
- [Reason Provenance Record 프로토타입](detection_engine/reason_provenance.py) / [Phase 5 Correlation Model·저장 제안](../docs/correlation/correlation-model.md)
- [기존 HTTP Incident 후보](detection_engine/incident.py) / [Reason Handoff](detection_engine/handoff.py) / [설계](../docs/correlation/incident-reconstruction.md)
- [Recon-Web + 선택적 HTTP Incident 통합 Preview](detection_engine/incident_integration.py) / [통합·검증 조건](../docs/correlation/incident-integration.md)
- [테스트](tests/)
- [분석 범위](../docs/detection/detection-scope.md)
- [규칙 카탈로그](../docs/detection/event-catalog.md)
- [Correlation MVP 설계](../docs/detection/correlation-mvp.md)
- [WEB-001 실측 검증 기록](../docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md)

## 간단 실행

프로젝트 루트에서:

```bash
python3 -m unittest discover -s detection-correlation/tests -v

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input /PATH/TO/common-events.jsonl
```

입력은 Raw Nginx/Suricata 로그가 아니라 Backend 정규화 결과인 Common Event JSONL이다. 예시와 상세 절차는 `GETTING_STARTED.md`를 따른다.

## 주의사항

- 통합 Preview는 Lab 외부 검증이 완료된 단일 Run이 없으면 실제 사건 연결 근거가 될 수 없다. 기존 별개 RECON-001과 WEB-001은 결합하지 않는다. Preflight는 주장된 입력의 구조를 점검할 뿐 Lab 원본이나 Manifest의 진위를 인증하지 않는다.
- Incident 저장·업데이트와 상세 Reason DB 영속화는 미구현이다. HTTP 후보 중복 선택 및 Reason 구조 검증 코드는 `main`에 병합되었으나, 실제 DB 저장·재조회 및 전체 Incident 중복 정책은 미검증이다.
- Reason Provenance Record의 SHA-256은 내용의 우발적 변형 감지용이다. 원본 증거 인증·서명·DB 저장·API 조회 기능으로 간주하지 않는다.
- Recon→Web Reason Handoff는 `backend_reason` 외 상세 Provenance를 반환하지만 현재 Backend DB/API에 영속화하지 않는다. 보존 계약 합의 전에는 Evidence 상세 조회 완료로 표시하지 않는다.
- Recon→Web 연동은 실제 검증된 단일 Run Manifest가 없으면 `[]`를 반환한다. 별도 실험인 RECON-001과 WEB-001은 연결하지 않는다.
- 현재 탐지는 실습용 제한적 규칙이며 `suspicious_activity`를 침해 성공으로 해석하지 않는다.
- `detected_at`은 판정 생성 시각; Correlation 비교에는 원본 Event의 `timestamp`를 사용한다.
- 비공개 Lab 원본 로그·인증정보·실험 결과 파일은 Git에 올리지 않는다.
- 서로 다른 소스의 Detection 두 건이 실제 사용자 행위 두 번을 뜻하지는 않는다. 동일 요청 관측 관계를 별도로 추론하고 원본 Event ID를 유지한다.

## 상세 설계 및 평가 문서 (Draft 코드 기준, 2026-11-25)

| 모듈 / 기능 | 상세 문서 | 원본 PR |
| --- | --- | --- |
| DET-003 | [Host 실행 탐지](../docs/detection/host-det003.md) | [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) |
| DET-004 | [Outbound 탐지](../docs/detection/outbound-det004.md) | [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) |
| Correlation | [Web → Host](../docs/correlation/web-host-evidence-gate.md) / [Host → Outbound](../docs/correlation/host-outbound-evidence-gate.md) | [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89), [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) |
| Incident | [Full Scenario B 재구성](../docs/correlation/scenario-b-incident-reconstruction.md) | [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) |
| Attack Path | [Recon-Web Builder](../docs/correlation/attack-path-builder.md), [전체 Path 확장](../docs/correlation/scenario-b-attack-path.md) | [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84), [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) |
| Storage Handoff | [Incident-scoped Reason ID](../docs/correlation/scenario-b-storage-handoff.md) | [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) |
| Host 입력 | [auditd RAW 입력 계약](../docs/data/auditd-execution-ingestion.md) | [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) |
| Evaluation | [평가 단위·집계·Offline Report CLI](../docs/evaluation/detection-correlation-evaluation.md) | [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) |

평가 모듈 `evaluation.py`는 검토된 판정 기회별 TP/FP/TN/FN, Precision/Recall/F1, FPR/FNR을 계산한다. 분모 0은 미산정으로 표시한다. #77의 후속 `evaluation_report.py`는 검토자가 작성한 JSON의 평가/제외 상태를 받아 DET-001, DET-002, CORR-RECON-WEB별 결과를 분리하고 원본이나 Case ID를 출력하지 않는다. 이 CLI의 지원 대상은 현재 네 탐지 규칙 전체가 아니며 실측 정량 평가도 미수행이다. 명령과 입력 계약은 위 평가 문서의 9절에서 확인한다.

모든 추가 기능은 원본 PR의 합성 검증 범위에서 읽는다. 현재 main 실행 명령과 구별하며 실제 데이터 수집·통합 실행 전에는 [실측 평가 계획](../docs/history/evaluation-and-demo-plan.md)을 따른다.

## Scenario B Offline Runner (Draft #101)

#100 head 21894d6의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) 모두 성공. [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) (a427a4e)에 검토된 JSONL → DET-001~004 → Scenario B → Attack Path/Storage Handoff 오프라인 실행 경로를 추가했다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. 기능 미병합, DB 쓰기 및 실제 Lab 실측 없음. [입력 계약·실행 절차](../docs/correlation/scenario-b-offline-runner.md). 기존 DET-002 CLI는 변경하지 않았다. 검토된 Run과 Event 집합이 정확히 일치해야 하며 연결 근거가 부족하면 전체 후보를 생성하지 않는다.

## Scenario B 검토 결과 저장 (Draft #102)

#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행. [저장 계약](../docs/data/scenario-b-atomic-persistence.md). 원본 검토 입력으로 보고서를 재생성·비교한 후 완전한 후보만 insert한다. Canonical Reason binding은 아직 DB에 저장하지 않는다.


### 2026-11-25 — 원자적 저장 회귀 수정

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

## Scenario B Provenance readback (Draft #103)

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. [상세 계약](../docs/data/scenario-b-provenance-persistence.md). 원본 검토 입력과 재생성한 binding을 비교한다. 원본 진위·검토자 인증을 대체하지 않으며 기존 Event/Detection 재사용은 다음 단계다.

## Scenario B 기존 Event/Detection 재사용 (Draft #104)

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. Detection 생성시각도 재실행 보고서와 같은 의미의 UTC 시각이어야 한다. 별도 시각의 탐지 결과를 덮어쓰거나 다른 부분 후보를 자동 승격하지 않는다. [상세 계약](../docs/data/scenario-b-verified-record-reuse.md).

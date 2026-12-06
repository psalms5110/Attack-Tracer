# Scenario B v0.5 — 팀 검토 및 시연 Release Candidate

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

> 2026-11-28 후속: #159 exact head CI 3종/6 jobs 성공. [재현 가이드](reproduction-guide.md) · [최종 시연 실행서](../evaluation/scenario-b-demo-runbook.md) 참조. #160 CI: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. 팀 승인·실제 시연/실측 별도.

기준일: 2026-11-26 KST. 팀 승인 전 검토 제안; 배포·병합·실측 성공 기록이 아니다.

## 2026-11-28 — 최신 통합 검토 후보 (현재)

기능 기준 [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) `de23033532d7cc07fbfc69c6f267936d110c4190`. main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함, ahead 66 / behind 0, 190 files (+16872/-255). 정확한 기능 head CI 3종 및 6개 Job 모두 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) · [PG/API/Chromium + benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564). 합성 RAW 및 same-process/direct-child mapping → PostgreSQL → FastAPI → Chromium, 그래프, 탐지·상관·DB/API 성능 비교 검증. 새 단일 검토 브랜치 `release/scenario-b-v05-final-review-20261128`는 이 기능 기준에서 Markdown만 수정/추가한다. 새 PR head의 별도 CI 및 팀 승인 대기. [종합 검증 보고서](../evaluation/scenario-b-consolidated-validation-20261128.md) · [통합 검토 기록](../technical/2026-11-28/scenario-b-final-integration-candidate.md).

이전 #139–158 누적 작업은 개별 병합/종료하지 않는다. #13/#14/#20/#21은 조회 시 모두 open Draft, main과 충돌; 별도 담당자 검토 대상이며 이 후보에 추가 병합하지 않는다. 실제 Witness Collector, 단일 실제 Scenario B, 독립 Ground Truth, 공용 DB migration/복구, 운영 인증·인가·TLS, 최종 시연·병합/배포는 미완료. 실제 실험 없이 합성 시연만 진행할 경우 반드시 합성임을 표시한다.

## 2026-11-27 — 이전 안정화 Release Candidate (역사적 기록)

기능 기준 [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) `ee80a5f26bb983b88cf687a9e42ee529128a364f`, main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 포함(ahead 54 / behind 0, 157 files, +15464/-170). 정확한 기능 head의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) 모두 completed/success. #147 direct-child E2E도 성공. 신규 검토 브랜치 `release/scenario-b-v05-stabilized-20261127`는 위 기준에서 Markdown 문서만 추가/수정하며 기존 코드/SQL/테스트/workflow를 유지한다. #139–148은 누적 이력이며 별도 병합/종료하지 않는다. 최신 main을 다시 확인하고 새 RC head CI 및 팀 승인 후 병합을 결정한다.

[통합 검토 기록 및 승인 Gate](../technical/2026-11-27/scenario-b-stabilized-release-candidate.md). 실제 Witness Collector 및 전체 단일 Scenario B/독립 Ground Truth는 Kali 미사용으로 보류; 별도 과거 probe를 결합하지 않는다. Mapping 증거는 외부 비공개 보존, 기존 경로에 새 정책 강제하지 않음. 운영 사용자 인증/RBAC/audit/TLS 미완료로 폐쇄형 개발 환경만 검토한다. 팀 DB migration/backup/restore 및 실제 배포/병합은 미승인·미수행. #13/#14/#20/#21 독립 Draft PR은 충돌 상태로 담당자 별도 확인 대상이며 이 RC에 독립 변경을 추가 병합하지 않는다.

## 2026-11-27 — 이전 안정화 통합 검토 기준 (#139, 역사적 기록)

`integration/scenario-b-v05-stabilization-20261127`는 #137 `939405b`와 main `75a3382`의 실제 두 부모 merge `bb40da9`를 포함한다. 병합 직전 비교: ahead 43 / behind 2, 139 files; main 독립 변경 2문서, 공통 변경 경로는 progress index 하나. merge 결과 main 대비 ahead 44 / behind 0, 139 files; #137 대비 변경은 Lab 인수 문서와 progress index뿐이다. Lab 문서 blob 동일 검증 완료. 이후 통합 검토 문서만 추가한다. 기능 기준 #135 Detection 및 PG/API/Chromium CI 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790831), [Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790796)); #136–137 문서만 변경. 새 통합 head의 세 CI는 별도 확인해야 한다. [통합·안정화 기록](../technical/2026-11-27/scenario-b-v05-stabilization-integration.md).

이 브랜치를 다음 단일 검토 대상으로 제안한다. 아래 이전 기준과 개별 PR은 역사적 기록이다. 이전 PR의 독립 병합/종료 금지(팀 합의 전). main 직접 병합, 팀 DB migration, 실제 전체 Scenario B 및 eBPF/NAT 수집 미완료. 우선 Mapping evidence→persistence 재검증, Flow 시작/종료·보고 시각의 intake 정책, clock consistency, audit 불완전 기록 처리, 선택적 Mapping CLI를 안정화한다. 신규 기능 범위 확대보다 실제 단일 Run 및 팀 인수 우선.

## 2026-11-26 — 실측 인수 포함 이전 통합 검토 제안 (역사적 기록)

기능 기준 [#122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) `eea0b30ab3be5fb4b69583263196d6302753489d`는 main `3d7b2fe` 대비 ahead 27 / behind 0, 106 files (+10385/-148). #121 동일 합성 RAW→Workflow→DB/API→Chromium CI 최종 성공 ([Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073)). #122 현재 CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) success · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) in_progress (조회 시점). 최신 통합 검토 브랜치 `release/scenario-b-v05-lab-20261126`는 #122 위의 문서 변경만 포함한다. 정확한 신규 head CI 및 담당자 승인 필요. 이전 #120은 역사적 기준이며 별도 독립 병합을 제안하지 않는다. [현장 검증 실행서](../evaluation/scenario-b-field-runbook.md). 실제 Lab, Ground Truth, 팀 DB 적용·병합·배포는 미완료.

## 1. 이전 검토 기준선 (#120)

| 구분 | 값 |
| --- | --- |
| main | `3d7b2fee63600b8c922dcfd960bd5a6f0f25701a` |
| 기능 기준 | [#119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) `e9f496e594f47bf4f14fa4ee4353597d3157ff9b` |
| 팀 검토 브랜치 | `release/scenario-b-v05-20261126` |
| 기능 기준 비교 | ahead 24 / behind 0, 93 files, +9598/-141 |
| 기능 기준 CI | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778) — 모두 completed/success |
| RC 변경 | 문서만 변경; 기능 기준의 코드, 테스트, workflow, migration 유지 |
| #120 exact RC CI | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749448) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749378) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749444) — 모두 completed/success |
| 후속 RAW→Browser CI 및 팀 승인 | 별도 확인 필요 |

기능 기준의 main merge-base가 현재 main과 일치한다. 별도 merge commit이 필요하지 않다. 과거 독립/stacked PR을 개별적으로 병합하거나 종료하지 않는다. 현재 main의 새 커밋 여부는 실제 병합 직전에 재확인한다. 기존 #13/#14/#20/#21 등 Lab/Backend 독립 변경은 포함을 단정하지 않고 담당자가 검토한다.

## 2. 기능별 근거

| 단계 | 검증된 구현 및 근거 | 범위 제한 |
| --- | --- | --- |
| #114 | 최신 main + #113 통합, 3종 CI | 팀 병합 아님 |
| #115 | Incident 계약 호환성, 2종 CI | 일반 chain Reason 정책 별도 |
| #116 | 분석 중단 진단, 2종 CI | 후보 없음의 원인 단정 금지 |
| #117 | 분석·replay·진단·평가 package, 2종 CI | 독립 labels 별도 |
| #118 | RAW 3종→prepare/review→Workflow, 2종 CI | 사전 구획된 단일 Run; 오류 시 차단 |
| #119 | plan/insert/verify 및 DB/API 회귀, 3종 CI | 승인된 로컬 DB, 초기 Incident/Path/binding 조회 |

[개발 기록 색인](../progress/README.md). 합성 기준의 8 Events, 5 Detections, 4 Reasons, 9 Nodes, 11 Edges는 optional Nginx HTTP pair를 포함한 정규화 fixture/UI 경로의 기대값이다. RAW bridge 기본 합성 예시는 optional pair 없이 7 Incident Event를 구성하며 전체 입력 8 Event와 구분한다. 동일 원본 RAW→브라우저 단일 실측은 미검증; 브라우저 seed는 기존 별도 경로다. CI 통과를 실측 정확도, 성능, 침해 성공으로 해석하지 않는다.

## 2.1 후속 연속 합성 회귀

기존 browser seed 경로는 유지한다. 후속 브랜치는 동일 합성 RAW 파일로 prepare/analyze와 persistence plan/insert/verify CLI entrypoint를 실행한 뒤 정확한 Incident ID로 Chromium에서 detail/Timeline/Attack Path를 비교한다. #121 exact head `a243383`의 Quality 및 PG/API/Chromium CI 최종 성공. 실제 Lab 실측은 여전히 미완료다. [검증 기록](../technical/2026-11-26/scenario-b-raw-browser-e2e.md).

## 3. 팀 인수 및 승인 체크리스트

| 담당 | 필수 승인 조건 | 상태 |
| --- | --- | --- |
| Detection / Correlation | rule scope, review membership, replay/receipt, missing/ambiguous candidate, reason/graph 계약, independent labels | 대기 |
| Backend / Data | 실제 스키마 차이, 001 migration, backup/restore 시험, 권한, rollback, local destination, Evidence access | 대기 |
| Frontend / Visualization | live API 선택, mock 구분, Incident 상세/Timeline/Path, observed/inferred, metadata-only Evidence, 민감정보 비노출 | 대기 |
| Telemetry / Lab | 승인 범위, 실제 RAW 단일 Run, UTC/identity mapping, request-process/socket-flow 근거, 독립 판정 기회 | 대기 |
| 전체 팀 | exact RC CI 확인, 데이터 및 migration 정책, 병합/배포 승인 | 대기 |

운영 RBAC는 별도 미완료; 기존 Evidence 임시 접근 게이트를 운영 인증으로 발표하지 않는다. 별도 Dashboard 디자인 변경은 Frontend 담당자 협의 대상이다.

## 4. 실행 순서 및 성공 조건

1. RC PR의 정확한 head와 최신 main 비교, CI 확인. 팀 합의 후 승인된 격리 환경에서 의존성/스키마를 준비한다.
2. [Lab 자료 인수](../evaluation/scenario-b-lab-handoff.md): 원본은 Git 외부 비공개 저장, 각 source ID와 host, 실제 scope와 시간 정렬을 기록한다. 서로 다른 Run을 결합하지 않는다.
3. [RAW workflow](../technical/2026-11-26/scenario-b-raw-workflow.md) prepare. Exit 3이면 오류 집계를 보존하고 분석 중단. 지원 범위 밖 기록은 별도 검토한다. 모든 정규화 Event가 해당 Run 범위인지 사람이 확인한다. wider export는 기존 reviewed JSONL 경로 사용.
4. 독립 review.json과 독립 labels 작성/보존. 검토 플래그를 자동으로 만들지 않는다. RAW analyze 또는 [정규화 Workflow](../technical/2026-11-25/scenario-b-workflow.md)로 실행. 실제 원본 비교와 canonical report/receipt를 확인한다.
5. RAW preparation 사용 시 해당 package의 events를 정확한 JSONL로 비공개 추출하고, 기존 reviewed Event JSONL과 같은 membership을 확인한다. 분석 package의 receipt가 해당 Event snapshot과 일치해야 한다. 추출은 아래 참고.
6. [Persistence Workflow](../technical/2026-11-26/scenario-b-persistence-workflow.md) plan 실행. 완전 후보만 신규 저장 대상. 승인된 로컬 격리 PostgreSQL(필요 migration은 담당자 적용)에서 명시적 insert, 이후 verify. Exit 3/4는 자동 재시도 금지. 실제 팀 DB에는 별도 승인 전 접근/변경하지 않는다.
7. 승인된 API 및 UI에서 해당 Incident ID를 비공개로 대조하고 Timeline 시간순서, Event/Reason 참조, Observed/Inferred 관계, private binding 비노출을 확인한다. 실제 결과에 맞는 개수를 기록한다.
8. 보존된 Workflow package와 독립 labels로 평가한다. [Multi-Run](../evaluation/scenario-b-multi-run-evaluation.md)은 별도 manifest 계약; package의 report/receipt 및 정확한 입력을 추출하여 사용한다. 미대응 예측은 metrics 보류; 합성/실측 혼합 금지.
9. 미완료 Gate, 오류 및 제외 사유를 기록. 전체 후보가 없으면 부분 검증 또는 inconclusive로 발표한다.

### RAW prepare package → reviewed JSONL (승인된 전체 Event 집합에만 적용)

프로젝트 루트, private RUN_DIR 환경변수, 기존 접근 제한 reviewed 디렉터리 필요. 해당 package를 별도 보존하며 원본을 변경하지 않는다. 이 예시는 명령 실행 기록이 아니다.

```bash
umask 077
python - "${RUN_DIR:?}" <<'PY'
import json
import os
from pathlib import Path
import sys
root = Path(sys.argv[1])
data = json.loads((root / "normalized/raw-preparation.json").read_text(encoding="utf-8"))
if data["status"] != "review_required":
    raise SystemExit("Preparation not eligible")
# A single file avoids partial three-file publication. Do not overwrite.
payload = "".join(json.dumps(e, ensure_ascii=False, allow_nan=False) + "\n"
                  for e in data["events"])
target = root / "reviewed/events-all.jsonl"
with target.open("x", encoding="utf-8") as out:
    out.write(payload)
PY
```

위 추출은 독립 검토 또는 무결성 증명을 대신하지 않는다. 기존 CLI에서 --events를 이 단일 파일로 지정할 수 있다. 후속 plan/replay가 receipt와 전체 Event snapshot을 검증해야 한다. 쓰기 도중 실패한 파일은 승인된 담당자가 확인하여 별도 새 파일로 추출한다. Git에 원본·package·receipt·labels를 커밋하지 않는다.

## 5. 시연 및 정량평가 판정

| 항목 | 승인 가능한 결과 | 미충족 시 |
| --- | --- | --- |
| 자료 수집/정규화 | 원본 해시·출처·오류/지원 밖 집계 | 원인 조사/제외 |
| 탐지/연관 | independent review와 실제 관측, 정확한 anchors | 부분 후보/미검증 |
| 저장·조회 | 승인 DB, replay 검증, UI 참조 일치 | 저장 결과 확인 후 조사 |
| 정량 평가 | 독립 labels 및 대상별 coverage, TP/FP/TN/FN | N/A 또는 제외 |
| 발표 | 실측/합성 명시, 증거·한계 설명 | 검증된 범위만 시연 |

실제 성능 수치와 Ground Truth는 확보되지 않았다. 기존 합성 회귀는 대체 실측이 아니다. [기존 Demo 계획](evaluation-and-demo-plan.md). 공식 진행률 스냅샷 및 main의 기존 구현 상태는 변경하지 않는다.

## 6. 병합 기준

최종 RC CI, 담당자 검토, latest main 비교 및 팀의 명시적 합의 후 한 번의 통합 병합을 검토한다. CI 성공만으로 공용 DB migration을 수행하거나 Draft를 일괄 종료하지 않는다. 미병합 기능을 main에 이미 배포된 것으로 표시하지 않는다.

## 2026-11-26 — 실제 개별 센서 관측 검증 후속

[실측 결과](../technical/2026-11-26/scenario-b-real-probe-results.md): #128 정확한 head CI 2종 통과 및 실행자 보고 실제 개별 정상 관측 검증 PASS. 전체 Run, 독립 연결·레이블, 실제 Incident/Path, 팀 DB 및 배포는 미완료. 이전 RC의 범위와 실제 Run 승인 절차는 유지한다.

## CI follow-up — #149

Exact RC head `0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001204445), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203480), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203472) all completed/success. Team approval and actual field work remain pending.

[종합 기술 설계서](../scenario-b-technical-design.md) (기준 #149, 코드 및 계약 변경 없음).

# Recon → Web Correlation Reason 인계 — Phase 7 초기 구현

## 1. 목적 및 적용 범위

이 문서는 Detection 역할 지침서의 Phase 6(설명 가능한 Correlation Reason)과 Phase 7(Incident Reconstruction 준비)에 해당하는 **Recon → Web Reason 인계**의 구현·계약·검증 기준을 정의한다.

- 구현: `detection_engine/recon_web_handoff.py`의 `prepare_recon_web_handoff()`.
- 입력: DET-001 Network Recon과 DET-002 Web 의심 요청으로 생성한 `candidate_recon_precedes_web` 후보, 해당 Common Event·Detection, 외부 검토된 동일 Run Manifest, 호출자가 선정한 Incident 멤버 ID.
- 출력: 기존 Backend Incident v0.1.0의 Reason 3개 필드와, **현재 Backend에 저장되지 않는** 원본 Correlation 메타데이터를 구분한 2개 객체.
- 제외: Incident 생성·확정, DB 영속화, FastAPI/Frontend 조회, 실제 Scenario B 4단계 연계, 원본 증거 수집·무결성 검증.

기존 WEB-001 단일 요청 복수 관측 인계는 [PR #30](https://github.com/psalms5110/2026-fall-semester-capstone/pull/30]()의 `handoff.py`에서 담당한다. 본 어댑터는 [PR #35](https://github.com/psalms5110/2026-fall-semester-capstone/pull/35]()의 Recon→Web 관계 후보(복수 Event)를 대상으로 하며, 두 관계 유형을 혼동하지 않는다.

## 2. 데이터 흐름 및 검증 조건

```text
Common Event + DET-001 / DET-002 Detection
                  │
                  ▼
Recon → Web Correlation 후보 (inferred)
                  │
       Verified Run 외부 검증 자료
                  │
                  ▼
prepare_recon_web_handoff()
  ├── 원본 Event / Detection + Run Manifest로 상관분석 재실행
  ├── 후보의 Reason ID 및 모든 필드가 재생성 결과와 일치하는지 검사
  └── 호출자가 지정한 Incident Event/Detection 멤버에 포함되는지 검사
                  │
                  ├── backend_reason (기존 Incident 계약 필드)
                  └── unpersisted_provenance (메모리 내 미영속화 데이터)
```

사전 조건:

1. `verified_run`은 실제로 외부에서 근거를 확인한 동일 실행 범위여야 한다. `identity_mapping_checked=true`, `clock_alignment_checked=true`는 **검토자의 주장**으로만 취급하고 코드가 원본을 검증했다고 표시하지 않는다.
2. 후보의 `event_ids`·`detection_ids`는 Incident 멤버 목록의 부분집합이어야 한다. 중복, 누락, 비문자 ID는 거부한다. Incident 생성 여부와 추가 멤버 선정은 호출자 책임이다.
3. `correlate_recon_web()`를 다시 실행해 후보 전체와 일치하는 유일한 `reason_id`를 찾는다. 변조된 Reason ID, 관계 유형, 설명, 조건, 관측 Event는 거부한다.
4. `evidence_kind=inferred`만 허용한다. 네트워크 접근 시점과 IP 일치가 인과관계를 확증하지 않는다는 정책을 유지한다.
5. 기존 Common Event / Detection / Incident Schema와 Backend Repository 파일은 변경하지 않는다.

## 3. 인계 객체와 현재 저장 제약

반환 객체는 다음 두 키로 구성된다. 아래는 필드 의미를 설명하는 구조 예시이며, 실제 Lab 결과가 아니다.

```json
{
  "backend_reason": {
    "reason_id": "corr_<deterministic-id>",
    "description": "[inferred] 검증된 동일 실행 범위에서...",
    "event_ids": ["evt_recon_1", "evt_recon_2", "evt_recon_3", "evt_recon_4", "evt_web_1"]
  },
  "unpersisted_provenance": {
    "reason_id": "corr_<same-id>",
    "reason_version": "0.1.0",
    "relation_type": "candidate_recon_precedes_web",
    "evidence_kind": "inferred",
    "detection_ids": ["det_recon", "det_web"],
    "matching_criteria": {
      "observed_gap_seconds": 92.0,
      "window_seconds": 1800.0,
      "verified_run_scope": true,
      "network_endpoints_equal": true
    },
    "limitations": ["synthetic example only"]
  }
}
```

`backend_reason`은 `docs/specs/incident-model.md` 및 `PostgresIncidentRepository._validate_incident()`의 Reason 구조(`reason_id`, `description`, `event_ids`)를 따른다. `[inferred]`는 사람이 참고하는 설명일 뿐 기계 판독 가능한 Evidence Kind를 대체하지 못한다.

`unpersisted_provenance`는 **함수 반환값으로만 존재**한다. 현재 Backend Incident Repository/API는 이 객체를 저장하거나 반환하지 않는다. 호출자가 이를 버리면 `relation_type`, 상세 매칭 조건, 한계는 유실된다. `matching_criteria`에 민감한 원본 IP/URL 및 검증 자료 참조를 새로 넣지 않는다.

## 4. Backend와 협의할 후속 정책 (미확정)

변경 후보는 기존 계약과 분리해서 검토한다.

- 상관관계 메타데이터를 `reason_id` 기준으로 별도 구조에 영속화할지, 기존 Reason 계약을 새 버전으로 확장할지 결정한다.
- 최소 필드 후보: `reason_version`, `relation_type`, `evidence_kind`, `detection_ids`, `matching_criteria`, `limitations`; Raw Evidence 참조 정책과 마스킹·접근 통제를 별도로 검토한다.
- 변경이 확정되면 `docs/specs/incident-model.md`, JSON Schema, Backend Repository와 API Contract, Frontend 표현 규칙, 통합 테스트를 **같은 변경 단위로** 개정한다.
- `AttackPathEdge.evidence_kind`를 Reason 설명 문자열에서 자동 추출하지 않는다. 구조적 근거가 영속화·검증되기 전에는 실제 Attack Path 완성으로 표시하지 않는다.

현재 단계에서 공통 계약 변경이나 저장 정책은 **확정하지 않았다**.

## 5. 실행·검증

전체 저장소 체크아웃의 루트에서:

```bash
python3 -m unittest discover \
  -s detection-correlation/tests \
  -p 'test_recon_web_handoff.py' -v

python3 -m unittest discover \
  -s detection-correlation/tests -v
```

합성 테스트는 정상 인계, 원본 참조 무결성, 매칭 조건 변조, 승인 누락, 멤버 참조 누락·중복, 민감정보 비노출, 입력 불변성, 기존 Backend 구조 수용 여부를 점검한다. 실제 PostgreSQL 저장과 API 조회는 이 테스트의 목적이 아니다.

별도 실험인 RECON-001과 WEB-001을 하나의 Run으로 표시한 허위 Manifest를 만들어 테스트 통과를 실측 결과로 제출하지 않는다.

## 6. 남은 검증

- 실제 EVE Flow·HTTP 로그가 속한 **동일 Lab Run** 원본 및 독립된 Ground Truth 검증
- 원본 보존 경로·SHA-256·Record Locator와 익명화 식별자 일관성 확인
- Backend 실제 저장·조회에서 `evidence_kind` 및 상세 Reason 근거의 보존 정책 결정
- Incident 생성/Timeline/Attack Path의 원본 Event 역추적 및 정상·잡음 반례 검증

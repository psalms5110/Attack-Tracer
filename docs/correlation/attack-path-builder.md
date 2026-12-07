# Attack Path Builder v0.1 — 개발 검토안

> **문서 통합 주석 (2026-11-25 KST):** [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6463d76d5bc50824dc588d0a18b3dcc505b49fd6/docs/correlation/attack-path-builder.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45382558450)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 후속 #86에서 합성 Recon-Web DB/API/Chromium 검증, #92에서 Host/Outbound 확장이 이루어졌다. 해당 변경 역시 미병합이다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


작성일: 2026-11-24 / 상태: 독립 생성 함수, 합성 테스트. 실제 DB 저장 및 Lab 미검증.

## 범위

`detection_engine.attack_path.build_attack_path`는 Common Event, Detection, Incident v0.1.0을 기존 Backend Attack Path 계약 `{incident_id,nodes,edges}`로 투영한다. DB/네트워크/원본 파일에 접근하지 않는다. 기존 Incident를 수정하거나 승격하지 않는다.

- 지원 관측: Suricata network/flow, Nginx·Suricata web/http_request. 각 관측을 activity node로, 실제 src/dst IP를 incident-local IP node로 표현하고 recorded_source/recorded_destination observed edge를 생성한다. Flow는 기록된 방향의 관측이며 연결 성공을 뜻하지 않는다.
- IP가 null이면 해당 방향의 edge를 만들지 않는다. Nginx 목적지 추정 금지. 실제 관측이 없는 Host·Outbound 단계는 생성하지 않는다. 일반 Flow는 outbound 판정이 아니다.
- Recon→Web: 기존 미영속화 Reason Provenance Record를 검증하고, 외부 검토 Run 전체의 Event/Detection으로 기존 correlation과 handoff를 다시 실행한다. 일치할 때만 DET-001 Flow group activity → Suricata HTTP activity의 inferred edge를 생성하며 정확한 Reason/Event를 인용한다. 겹치는 group은 거부한다.
- Sidecar가 없으면 observed-only. 주어진 sidecar가 틀리거나 Run/참조가 누락되면 오류. 동일 HTTP 요청의 Reason은 v0.1에서 별도 inferred edge로 만들지 않는다. Nginx와 Suricata의 두 관측은 두 공격이 아니다.
- 입력 전체가 검토된 Run의 완전한 자료인지, Ground Truth나 해시의 출처가 실제인지 독립 인증하지 않는다. 전체 탐지 결과를 공급할 책임은 호출자에게 있다.
- Node ID와 Edge ID는 동일 입력에서 결정적인 incident-local 순번. IP 주소·원문·자유 텍스트를 직접 내보내지 않는다. 순번은 입력 변화로 바뀔 수 있으며 영구 Entity 식별자나 익명화 보증이 아니다. Event/Reason/Incident ID는 기존 참조이며 비밀정보를 넣어서는 안 된다.
- activity 타입은 기존 Backend의 자유 문자열 계약과 맞지만 PR #79 Frontend 허용 목록에는 아직 없으므로 현재 UI에서 generic entity로 보인다. UI 타입/안전한 label 표시 정책은 별도 팀 협의.
- 지원되는 관측이 없으면 None을 반환한다. 저장할 Path가 없는 상태와 구분한다. 관측 node만 있고 연결할 IP가 없으면 edges=[] 가능.

## 호출 예시 (실험 데이터는 비공개)

```python
path = build_attack_path(
    incident,
    events=all_reviewed_events,
    detections=all_reviewed_detections,
    provenance_records=[unpersisted_provenance_record],
    verified_run=reviewed_manifest,
)
# path is None or the existing Attack Path payload.
# Do not automatically save or overwrite an existing Incident/Path.
```

## 검증과 후속 작업

합성 fixture로 기존 Detection → Incident 생성 → Path 생성, Backend `PostgresAttackPathRepository._validate` 형태 검사, Event/Reason membership, deterministic output, null 목적지, 잘못된 provenance·다른 Run·누락 증거 거부를 테스트한다. 이는 실제 PostgreSQL 저장이나 UI 렌더링을 검증하는 것이 아니다.

Backend 담당자와 다음 단계에서 reason-event subset 검증(모든 non-null reason_id), insert/update 정책, sidecar 보존, Path 생성 시점과 트랜잭션을 합의한다. 그 후 일회용 PostgreSQL/API 계약 테스트 및 Frontend activity graph 표시를 연결한다. 실제 Scenario B의 Host/Outbound 규칙·관측과 전체 인과관계 검증은 별도다.

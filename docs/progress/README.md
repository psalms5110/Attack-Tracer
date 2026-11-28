# Development Progress

침해사고 로그 분석 및 공격 추적 플랫폼의 개발 진행 기록을 관리한다.

이 디렉터리는 팀 전체의 작업 이력(Development History)을 남기기 위한 곳이다. 서버 구성·실험 절차·구현 사양에 관한 상세 기술 문서를 대체하지 않으며, **언제, 누가, 무엇을 수행했고, 무엇을 검증했는지**를 기록하고 해당 결과물에 연결한다.

## Development Log Index

| Date | Work Area | Task | Author | Status | Log |
| --- | --- | --- | --- | --- | --- |
| 2026-11-29 | Detection / Correlation | v0.6 Phase 05: DET-004 Flow ID·식별자 경계 — 양의 uint64 범위를 정수 및 ASCII 십진 문자열에 적용한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-29/v06-det004-flow-boundary.md) · [PR #168](https://github.com/psalms5110/2026-fall-semester-capstone/pull/168) |
| 2026-11-29 | Detection / Correlation | v0.6 Phase 04: DET-003 식별자 문자열 검증 — 기존 성공한 execve/execveat, exact shell, non-root EUID 정책을 유지하고 NUL/고립 surrogate를 거부한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-29/v06-det003-identity-text.md) · [PR #167](https://github.com/psalms5110/2026-fall-semester-capstone/pull/167) |
| 2026-11-28 | Detection / Correlation | v0.6 Phase 03: DET-002 입력 경계 안정화 — 비문자열 source_type을 제외하고 요청 대상 원문의 ASCII 제어문자/공백을 먼저 검사한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-28/v06-det002-input-boundary.md) · [PR #166](https://github.com/psalms5110/2026-fall-semester-capstone/pull/166) |
| 2026-11-28 | Detection / Shared Integration | v0.6 Phase 02: main 동기화 및 DET-001 추적 가능성 — 두 부모 merge와 Lab blob 일치를 확인한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-28/v06-main-sync-det001-traceability.md) · [PR #165](https://github.com/psalms5110/2026-fall-semester-capstone/pull/165) |
| 2026-11-28 | Shared Integration / Documentation | v0.6 중간 개발 현황 및 검증 스냅샷 — #162의 정확한 head CI, 과거 paired 성능, 실제 독립 Run, 영역별 인수 조건을 구분해 중간 보고서와 문서 색인을 갱신했다. | L_kkkxn | Completed (문서 작성; 별도 PR CI 기록 없음·팀 검토 대기) | [View log](2026-11-28/v06-interim-development-checkpoint.md) · [PR #163](https://github.com/psalms5110/2026-fall-semester-capstone/pull/163) |
| 2026-11-28 | Detection / Evaluation | v0.6 Phase 01: 평가 Case ID 무결성 — 빈 값·경계 공백·NUL을 거부하고 정상 opaque ID, 내부 공백, 대소문자와 target 간 재사용을 보존한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-28/evaluation-case-id-integrity.md) · [PR #162](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162) |
| 2026-11-28 | Shared Integration / Documentation | 안정화 Phase 07-J: 최종 시연 실행서 — 후보 SHA, 격리 DB/API/UI, 합성·부분 실측·실제 전체 Run의 구분과 증거 부족 시 대체 시연 기준을 기록했다. | L_kkkxn | Completed (문서 작성; 별도 PR CI 기록 없음·팀 검토 대기) | [View log](2026-11-28/scenario-b-demo-preparation.md) · [PR #161](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161) |
| 2026-11-28 | Shared Integration / Documentation | 안정화 Phase 07-I: 설치·실행 재현성 검토 — 설치 의존성, 환경 설정, 계약·단위·CI 검증, 운영/공용 DB와의 분리 조건을 문서화했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-28/scenario-b-reproduction-guide.md) · [PR #160](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160) |
| 2026-11-28 | Shared Integration / Documentation | 안정화 Phase 07-H: 최종 통합 검토 후보 — 기능 blob을 보존한 문서 중심 후보로 검증 매트릭스·paired 성능·현장 게이트를 통합했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-28/scenario-b-final-integration-candidate.md) · [PR #159](https://github.com/psalms5110/2026-fall-semester-capstone/pull/159) |
| 2026-11-28 | Backend / Shared Integration / Performance | 안정화 Phase 07-G4: batch detail and timeline reads — Reason Event 링크 일괄 조회와 Timeline 네 열 projection을 적용하고 같은 DB의 참조 구현과 paired 비교했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-28/scenario-b-batch-detail-optimization.md) · [PR #158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) |
| 2026-11-28 | Backend / Shared Integration / Performance | 안정화 Phase 07-G3: batch result pages — 관계 참조를 batch 처리하고 동일 PostgreSQL에서 기존/신규 SQL 실행 수, 응답 및 paired P50/P95를 비교했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-28/scenario-b-batch-page-optimization.md) · [PR #157](https://github.com/psalms5110/2026-fall-semester-capstone/pull/157) |
| 2026-11-28 | Backend / Shared Integration / Performance | 안정화 Phase 07-G2: disposable DB/API benchmark — 합성 규모별 저장·조회 시간과 API 응답·SQL 관측을 분리한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-28/scenario-b-db-api-performance.md) · [PR #156](https://github.com/psalms5110/2026-fall-semester-capstone/pull/156) |
| 2026-11-27 | Frontend / Shared Integration | 안정화 Phase 07-G: stored relationship graph — 기존 API projection을 유지하면서 결정적인 원형 SVG 배치, 관측/추론 선 구분, 노드·간선 선택, 키보드 조작과 제한된 확대를 구현했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-attack-path-graph.md) · [PR #155](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155) |
| 2026-11-27 | Detection / Correlation / Performance | 안정화 Phase 07-F3: lazy DET-001 bound — 첫 greedy 실패 후 남은 suffix에만 필요조건 bound를 한 번 계산한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-det001-lazy-bound.md) · [PR #154](https://github.com/psalms5110/2026-fall-semester-capstone/pull/154) |
| 2026-11-27 | Detection / Correlation / Performance | 안정화 Phase 07-F2: indexed Recon-Web — endpoint별 정렬된 시각 배열 및 구간 degree 계산을 적용해 기존 one-to-one 조건과 선택 결과를 보존했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-recon-web-index-optimization.md) · [PR #153](https://github.com/psalms5110/2026-fall-semester-capstone/pull/153) |
| 2026-11-27 | Detection / Correlation / Performance | 안정화 Phase 07-F: DET-001 window bound — two-pointer로 port/flow 개수의 필요조건을 계산하고 원래 greedy 선택을 유지한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-det001-window-optimization.md) · [PR #152](https://github.com/psalms5110/2026-fall-semester-capstone/pull/152) |
| 2026-11-27 | Detection / Correlation / Performance | 안정화 Phase 07-E: synthetic stage/density baseline — 밀집 단일/다중 포트, 경쟁 Recon-Web, 구획별 입력, RAW 및 두 mapping 실행 비용을 구분한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-stage-performance-baseline.md) · [PR #151](https://github.com/psalms5110/2026-fall-semester-capstone/pull/151) |
| 2026-11-27 | Shared Integration / Documentation | 안정화 Phase 07-D: 종합 기술 설계서 — 아키텍처, 규칙·상관 조건, Witness 시각, replay, 실제 FK 관계, 저장·API·UI 및 평가 수식을 고정 기준선과 연결한다. | L_kkkxn | Completed (문서 작성; 팀 검토·현장 확인 대기) | [View log](2026-11-27/scenario-b-technical-design.md) · [PR #150](https://github.com/psalms5110/2026-fall-semester-capstone/pull/150) |
| 2026-11-27 | Shared Integration / Detection | 안정화 Phase 07-C: consolidated Release Candidate — 누적 #139~148의 기능을 보존하고 현장 수집, 담당자 승인, 공용 DB 및 공개 인증 한계를 명시한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-stabilized-release-candidate.md) · [PR #149](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149) |
| 2026-11-27 | Backend / Security | 안정화 Phase 07-B: API access boundary hardening — 공유 토큰의 제한된 ASCII 문법, 중복 Authorization 거부, bytes 비교, 요청 Evidence ID 일치, 정상·오류 v1 응답 no-store, UTC 변환 overflow 422를 적용했다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-api-boundary-hardening.md) · [PR #148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) |
| 2026-11-27 | Detection / Correlation / Backend / Frontend | 안정화 Phase 07-A: direct-child mapping integration — 독립 합성 direct-child fixture로 부모 anchor·자식 연결을 확인하고 변조·누락·downgrade 및 늦은 PK 제약 실패 rollback을 검사했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-direct-child-integration.md) · [PR #147](https://github.com/psalms5110/2026-fall-semester-capstone/pull/147) |
| 2026-11-27 | Detection / Correlation / Lab | 안정화 Phase 08: witness field verification gates — #145의 DB rollback·Chromium 결과를 정리하고 Tracepoint attach, 독립 시계, 프로세스/소켓 identity, NAT 대응 및 검토 게이트를 문서화했다. | L_kkkxn | Completed (문서 작성; 팀 검토·현장 확인 대기) | [View log](2026-11-27/scenario-b-witness-field-gates.md) · [PR #146](https://github.com/psalms5110/2026-fall-semester-capstone/pull/146) |
| 2026-11-27 | Detection / Correlation / Backend / Frontend | 안정화 Phase 07: mapping CLI PostgreSQL/browser security regression — 별도 합성 same-process SNAT fixture를 기존 회귀 뒤에 실행한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-mapping-integration-regression.md) · [PR #145](https://github.com/psalms5110/2026-fall-semester-capstone/pull/145) |
| 2026-11-27 | Detection / Correlation / Backend | 안정화 Phase 06: private Mapping Workflow CLI — 7개 실행 모드, 고정 private workspace, 엄격한 bounded JSON, owner-only/no-overwrite 산출물, 명시적 lineage 및 별도 승인, offline plan 이후 격리 DB insert와 별도 verify를 연결했다. | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-mapping-workflow-cli.md) · [PR #144](https://github.com/psalms5110/2026-fall-semester-capstone/pull/144) |
| 2026-11-27 | Detection / Correlation / Lab | 안정화 Phase 05: audit socket classification and strict gate — 성공·실패·진행 중 connect 및 SOCKADDR 누락·고아 그룹을 구분한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-audit-parser-stabilization.md) · [PR #143](https://github.com/psalms5110/2026-fall-semester-capstone/pull/143) |
| 2026-11-27 | Detection / Correlation | 안정화 Phase 04: witness clock consistency — UTC/monotonic offset spread 100ms, audit/monotonic 250ms의 보수적 경계를 공급된 전체 Witness에 적용하고 creation 관측도 포함한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-clock-consistency.md) · [PR #142](https://github.com/psalms5110/2026-fall-semester-capstone/pull/142) |
| 2026-11-27 | Detection / Correlation / Lab | 안정화 Phase 03: Flow interval and report capture scope — intake schema 1.1에서 Flow 시작·종료를 Run 구간에 포함시키고 명시적 capture-end까지 지연 보고를 허용한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-flow-intake-window.md) · [PR #141](https://github.com/psalms5110/2026-fall-semester-capstone/pull/141) |
| 2026-11-27 | Detection / Correlation / Backend | 안정화 Phase 02: mapping-aware persistence replay — opt-in plan/insert/verify가 원본 mapping wrapper를 재구성하고 완전하고 차단되지 않은 후보만 기존 atomic persistence에 전달하도록 구성했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-mapping-persistence.md) · [PR #140](https://github.com/psalms5110/2026-fall-semester-capstone/pull/140) |
| 2026-11-27 | Shared Integration / Detection | v0.5 통합 안정화 Phase 01: main + #137 — 실제 두 부모 merge bb40da9를 생성하고 Lab 기록 blob을 보존했다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-27/scenario-b-v05-stabilization-integration.md) · [PR #139](https://github.com/psalms5110/2026-fall-semester-capstone/pull/139) · [PR #137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137) |
| 2026-11-27 | Telemetry / Lab | EC2 텔레메트리·시간 동기화 1차 점검, 계약/Preflight 테스트 재실행 및 Scenario B 인수 준비 — Lab 담당자가 기록한 UTC/NTP, 디스크, 서비스 및 로그 관측과 75a3382 기준 계약 테스트 결과를 정리한다 | kimmi | In Progress (EC2·계약 검증; 실측 인수 대기) | [View log](2026-11-27/telemetry-lab-readiness-and-handoff.md) · [PR #164](https://github.com/psalms5110/2026-fall-semester-capstone/pull/164) · main @ `be53779` (문서 병합) |
| 2026-11-26 | Detection / Correlation / Lab | Process–Socket–Flow Phase 6a: witness capability inventory — read-only 메타데이터 inventory와 합성 테스트를 작성하고, #136/#137의 운영자 보고 기반 커널·BTF·tracefs·conntrack 및 13/13 tracepoint 형식 조회를 기록했다. | L_kkkxn | In Progress (CI 및 운영자 보고 inventory 확인; 실제 수집 대기) | [View log](2026-11-26/scenario-b-witness-collector-preflight.md) · [PR #135](https://github.com/psalms5110/2026-fall-semester-capstone/pull/135) · [PR #136](https://github.com/psalms5110/2026-fall-semester-capstone/pull/136) · [PR #137](https://github.com/psalms5110/2026-fall-semester-capstone/pull/137) |
| 2026-11-26 | Detection / Correlation | Process–Socket–Flow Phase 5: direct child creation witness — 자식이 소유한 phase 3 후보를 재실행하고 독립 creation Witness의 boot·namespace·lifetime·PPID·시각 및 경쟁 후보를 검증한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-child-flow-mapping.md) · [PR #134](https://github.com/psalms5110/2026-fall-semester-capstone/pull/134) |
| 2026-11-26 | Detection / Correlation | Process–Socket–Flow Phase 4: RAW mapping review bridge — 원본 RAW snapshot 재수집이 아닌 재-ingest 및 mapping replay로 audit serial/EVE line과 regenerated Event, DET-003/004를 대응시킨다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-mapping-review-bridge.md) · [PR #133](https://github.com/psalms5110/2026-fall-semester-capstone/pull/133) |
| 2026-11-26 | Detection / Correlation | Process–Socket–Flow Phase 3: socket tuple / SNAT / Flow witness comparison — audit/process Witness/EVE digest를 확인하고 direction·IPv4 TCP tuple·NAT original/reply·유효 구간·Flow 시작 시각 및 경쟁 관측을 검사한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-socket-flow-mapping.md) · [PR #132](https://github.com/psalms5110/2026-fall-semester-capstone/pull/132) |
| 2026-11-26 | Detection / Correlation | Process–Socket–Flow Phase 2: independent witness comparison — 원본 audit bytes 및 정확한 관측 membership을 기반으로 boot·PID/network namespace·start ticks·cookie/FD·순서·경쟁 후보를 검사한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-process-socket-mapping.md) · [PR #131](https://github.com/psalms5110/2026-fall-semester-capstone/pull/131) |
| 2026-11-26 | Detection / Correlation | Process–Socket–Flow Phase 1: private audit observations — SYSCALL/SOCKADDR 그룹, PID/PPID/EUID/exe, IPv4 socket/connect 및 EINPROGRESS를 제한적으로 해석한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-audit-socket-evidence.md) · [PR #130](https://github.com/psalms5110/2026-fall-semester-capstone/pull/130) |
| 2026-11-26 | Detection / Correlation | 실제 개별 센서 자료 정규화 및 탐지 실측 — #128 기준 운영자 실행 결과를 정리했다 | L_kkkxn | Completed (운영자 보고 정상 probe; 전체 Run 미검증) | [View log](2026-11-26/scenario-b-real-probe-results.md) · [PR #129](https://github.com/psalms5110/2026-fall-semester-capstone/pull/129) |
| 2026-11-26 | Detection / Correlation | 비공개 정상 관측 5파일 개별 검증 CLI — 고정된 5개 파일의 digest/정규화/규칙 결과를 제한적으로 집계하는 도구를 추가했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-private-probe-validation.md) · [PR #128](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128) |
| 2026-11-26 | Backend / Detection | native auditd ENRICHED 실행 투영 호환성 — 검증된 ASCII group separator 하나와 불투명 enrichment를 구분하고 RAW 필드만 실행 projection에 사용한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-auditd-enriched-compatibility.md) · [PR #127](https://github.com/psalms5110/2026-fall-semester-capstone/pull/127) |
| 2026-11-26 | Detection / Correlation | 실측 센서 관측 및 Host–Outbound Flow 시작 시각 처리 — 검증된 원본 Flow interval이 있을 때 시작 시각을 시간 조건에 사용한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-flow-time-semantics.md) · [PR #126](https://github.com/psalms5110/2026-fall-semester-capstone/pull/126) |
| 2026-11-26 | Detection / Correlation | 안정화 Phase 02: bounded synthetic benchmark — 완전 후보와 정상 HTTP/관련 없는 UDP를 결합한 결정적 fixture에서 여섯 분석·replay·workflow 작업을 반복 측정한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-performance-benchmark.md) · [PR #125](https://github.com/psalms5110/2026-fall-semester-capstone/pull/125) |
| 2026-11-26 | Detection / Correlation | 안정화 Phase 01: 동일 호출의 중복 replay 제거 — 공개 replay 검증 entrypoint와 내부 동일 호출 consumer를 구분한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-workflow-replay-refinement.md) · [PR #124](https://github.com/psalms5110/2026-fall-semester-capstone/pull/124) |
| 2026-11-26 | Shared Integration / Detection | 실제 Lab 현장 점검 및 최신 통합 검토 후보 — #121의 RAW→Browser 회귀와 #122의 읽기 전용 intake를 포함해 현장 확인, 원본 보존, 독립 labels, offline 분석 및 격리 DB/UI 승인 조건을 문서화했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-field-readiness.md) · [PR #123](https://github.com/psalms5110/2026-fall-semester-capstone/pull/123) |
| 2026-11-26 | Detection / Correlation / Telemetry handoff | RAW 자료 인수 읽기 전용 preflight — POSIX private workspace, 고정된 세 RAW 파일, 서로 다른 source ID, UTC 범위 및 정규화/관측 구조 집계 검사를 수행하는 읽기 전용 도구와 여섯 합성 회귀를 추가했다. | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-lab-intake-preflight.md) · [PR #122](https://github.com/psalms5110/2026-fall-semester-capstone/pull/122) |
| 2026-11-26 | Shared Integration / Detection | 동일 RAW→Workflow→DB/API→Chromium 연속 회귀 — 기존 브라우저 회귀 후 별도 RAW 후보를 추가하고 실제 prepare/analyze/plan/insert/verify entrypoint를 호출한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-raw-browser-e2e.md) · [PR #121](https://github.com/psalms5110/2026-fall-semester-capstone/pull/121) |
| 2026-11-26 | Shared Integration / Detection | v0.5 단일 RC 및 팀 인수 기준 — main ancestry를 비교하고 기존 누적 기능을 보존한 문서 중심 후보로 검증 기준·릴리스 게이트·실행/시연 체크리스트를 기록했다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-v05-release-candidate.md) · [PR #120](https://github.com/psalms5110/2026-fall-semester-capstone/pull/120) |
| 2026-11-26 | Detection / Correlation / Backend | Workflow → PostgreSQL 저장·재조회 — offline plan, 명시적 insert-only, 읽기 전용 verify 모드를 추가하고 기존 atomic persistence/replay를 재사용한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-persistence-workflow.md) · [PR #119](https://github.com/psalms5110/2026-fall-semester-capstone/pull/119) |
| 2026-11-26 | Detection / Correlation / Backend | RAW → 검토 → Workflow — 원본 snapshot, prepare 산출물과 독립 review를 검증한 뒤 기존 분석/평가 계약에 연결한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-26/scenario-b-raw-workflow.md) · [PR #118](https://github.com/psalms5110/2026-fall-semester-capstone/pull/118) |
| 2026-11-25 | Detection / Correlation | 통합 분석·평가 실행 CLI — 기존 offline 분석과 composition diagnostics, 독립 기회 평가 및 replay 검증을 하나의 실행 흐름으로 연결했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-workflow.md) · [PR #117](https://github.com/psalms5110/2026-fall-semester-capstone/pull/117) |
| 2026-11-25 | Detection / Correlation | Scenario B 구성 실패 진단 — 재실행 검증된 분석 결과에서 단계별 구성 상태와 관계 부족·차단 사유를 집계하고 기존 후보를 변경하지 않는 진단을 추가했다. | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-diagnostics.md) · [PR #116](https://github.com/psalms5110/2026-fall-semester-capstone/pull/116) |
| 2026-11-25 | Detection / Correlation | Incident 계약 매퍼 보강 — 빈 Event 집합, UTC 계약 위반, 중복 정규화 Reason ID, 잘못된 상태·심각도, Incident 범위 밖 Detection 참조를 거부한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/incident-mapper-compatibility.md) · [PR #115](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115) |
| 2026-11-25 | Shared Integration / Detection | 최신 main과 #113 누적 통합 — 누적 구현, 현재 main의 팀원 변경 및 개발 기록을 통합했다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-v05-integration.md) · [PR #114](https://github.com/psalms5110/2026-fall-semester-capstone/pull/114) |
| 2026-11-25 | Detection / Correlation | 독립 Run 재실행 및 평가 합산 — Run별 분석·예측·labels의 정확한 대응과 중복/충돌 경계를 검증하고 합산 가능한 평가 집계를 구성한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-multi-run-evaluation.md) · [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) |
| 2026-11-25 | Detection / Correlation | 독립 Ground Truth 및 엔진 예측의 정확한 기회별 대조 — Run 및 target별 정확한 기회 참조, 재실행 검증 및 중복·누락·불일치 입력 거부로 예측을 매핑한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-prediction-matching.md) · [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) |
| 2026-11-25 | Detection / Correlation | 저장된 분석 결과 재실행 검증 및 snapshot receipt — 입력 snapshot receipt와 기존 detector/correlation/incident/path 재실행을 비교해 변경·누락·변조된 결과를 거부한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-replay-receipt.md) · [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) |
| 2026-11-25 | Detection / Correlation | 검토 CSV 직접 평가 및 기존 Lab 자료 재사용 검토 — 엄격한 CSV 입력 검증, case/target별 평가 구조 및 제외 처리, 기존 지표 함수 재사용을 제공한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/reviewed-evaluation-csv.md) · [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108) |
| 2026-11-25 | Detection / Correlation | 평가 대상 확장 및 실측 인수 절차 — 기존 평가 대상과 호환되는 versioned full Scenario B 평가 계약 및 실제 인수 절차를 정리했다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-evaluation-preparation.md) · [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) |
| 2026-11-25 | Shared Integration / Detection | #105 최종 CI 성공 및 단일 기능 검토 후보 통합 — 정확한 기존 CI의 결과, 통합 대상과 보류 범위, 실측/평가 및 DB 승인 게이트를 한 후보에 연결했다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-final-review.md) · [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) |
| 2026-11-25 | Telemetry / Lab | Incident v0.1.0 계약 매퍼 점검 및 계약·Preflight 검증 실행 — 계약 5개 예제·RAW→Incident 6건·Preflight 43건 확인 | kimmi | In Progress (담당자 로컬 검증; 실측 대기) | [View log](2026-11-25/telemetry-lab-contract-and-preflight-check.md) · [후속 Lab 기록](2026-11-27/telemetry-lab-readiness-and-handoff.md) |
| 2026-11-25 | Backend / Detection · Shared Integration | #104 CI 통과 및 기존 9테이블 SQL 마이그레이션 검증 — 일회용 PostgreSQL의 기존 populated schema에서 실제 migration과 기존 데이터 보존, 추가 참조 계약 및 재검증을 수행하는 회귀를 추가했다. | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-migration-validation.md) · [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) |
| 2026-11-25 | Backend / Detection · Shared Integration | #103 CI 통과 및 검증 기반 Event/Detection 재사용 — 기존 저장과 검토된 reuse 경로를 구분하고 식별자·내용·membership 불일치와 충돌 조건을 검증한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-verified-record-reuse.md) · [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) |
| 2026-11-25 | Backend / Detection · Shared Integration | #102 CI 통과 및 Scenario B Provenance 영속화 — 검토된 Reason provenance와 기존 관계 참조를 트랜잭션에 포함하고 저장 전 무결성 및 재조회 계약을 검증한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-provenance-persistence.md) · [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) |
| 2026-11-25 | Backend / Detection · Shared Integration | #101 CI 성공 및 Scenario B 단일 트랜잭션 저장 — 기존 Incident 및 Attack Path 저장 계약과 관계 참조의 사전 검증을 재사용하고, PostgreSQL의 단일 트랜잭션에서 결과를 저장한다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-atomic-persistence.md) · [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) |
| 2026-11-25 | Detection / Correlation · Shared Integration | #100 CI 완료 및 Scenario B Offline Runner — 기존 분석 모듈을 입력·review·출력 계약과 연결하고, 합성 RAW가 아닌 준비된 normalized 입력 기준의 실행 및 오류 경계를 검증한다 | L_kkkxn | Completed (해당 head CI 2종 Passed; main 미병합) | [View log](2026-11-25/scenario-b-offline-runner.md) · [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) |
| 2026-11-25 | Backend / Detection · Shared Integration | #99 전체 통합 CI 성공 및 선택적 auditd CLI 연결 — 기존 RAW auditd ingest 경로를 CLI 및 준비된 실행 입력으로 연결하고 parser/normalizer, host identity, schema, 원본 참조 및 누락 처리의 회귀를 구성한다. | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/auditd-ingestion-cli-integration.md) · [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) |
| 2026-11-25 | Shared Integration / Detection | 최신 main 기반 Scenario B 통합 후보, Evidence 계약·테스트 조정 — Evidence 접근 경계와 최신 팀원 변경을 보존하고 기존 Detection/Correlation 및 저장·API·UI 검증 흐름의 계약을 조정했다 | L_kkkxn | Completed (해당 head CI 3종 Passed; main 미병합) | [View log](2026-11-25/team-scenario-b-release-candidate.md) · [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) |
| 2026-11-25 | Backend / Data | Evidence API 임시 접근 게이트 및 메타데이터 API 구현·로컬 테스트 | somm3122 | Completed (임시 접근 경계; 운영 인증·인가 및 실제 Scenario B 미완료) | [View log](2026-11-25/backend-data-evidence-access-boundary.md) |
| 2026-11-25 | Shared Integration · Backend / Frontend | Ephemeral PostgreSQL → FastAPI → Chromium E2E CI 재검증 (Run #54) | somm3122 | Completed (CI 통합 검증; 합성 데이터) | [View log](2026-11-25/ephemeral-postgres-api-ci-verification.md) · [Run #54](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45516564645) |
| 2026-11-25 | Shared Documentation | 이전 Draft 기술 문서·상세 검증 기록 통합 | Documentation update | Documentation-only; 기능 미병합 | [View log](2026-11-25/team-technical-document-reconciliation.md) · [기술 문서 색인](../technical-document-index.md) |
| 2026-11-25 | Shared Documentation / Detection | 최신 검증 기준선, PR 통합 및 실측 평가·Demo 계획 문서화 | Documentation draft (team review pending) | Documentation merged (#97); code / real Lab pending | [View log](2026-11-25/team-documentation-release-readiness.md) |
| 2026-11-25 | Detection / Correlation · Backend | RAW auditd Parser·Normalizer 및 DET-003 연동 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-25/auditd-raw-ingestion-and-det003-verification.md) · [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) |
| 2026-11-25 | Shared Integration · Frontend / Detection | Full Scenario B Chromium 브라우저 검증 및 비교 오류 수정 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-25/full-scenario-b-browser-verification-summary.md) · [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) · [상세 Browser 기록](2026-11-25/scenario-b-browser-roundtrip.md) |
| 2026-11-24 | Shared Integration · Backend / Detection | Scenario B PostgreSQL·FastAPI 통합 및 UTC 오류 수정 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-24/full-scenario-b-backend-verification-summary.md) · [PR #94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) · [상세 DB/API 기록](2026-11-24/scenario-b-postgres-api-roundtrip.md) |
| 2026-11-24 | Detection / Correlation · Backend | Full Scenario B 사건 재구성·Attack Path·저장 인계 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-24/scenario-b-reconstruction-path-and-storage-handoff.md) · [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91), [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92), [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) |
| 2026-11-24 | Detection / Correlation | Web-Host 및 Host-Outbound 증거 기반 상관분석 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-24/web-host-outbound-correlation-gates.md) · [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89), [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) |
| 2026-11-24 | Detection / Correlation | DET-003 Host 실행 및 DET-004 Outbound 탐지 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-24/detection-host-and-outbound-rules.md) · [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87), [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) |
| 2026-11-24 | Detection / Correlation · Backend · Frontend | Recon-Web Attack Path 생성 및 저장·브라우저 검증 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-24/recon-web-attack-path-integration.md) · [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84), [PR #85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85), [PR #86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) · [무결성 기록](2026-11-24/attack-path-reason-event-integrity.md) · [상세 DB/Browser 기록](2026-11-24/attack-path-postgres-api-roundtrip.md) |
| 2026-11-23 | Shared Integration · Frontend / Backend | Local Incident·Event 상세 및 Evidence 보안 경계 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-23/local-results-and-evidence-security-integration.md) · [PR #76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76), [PR #79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79), [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80), [PR #81](https://github.com/psalms5110/2026-fall-semester-capstone/pull/81), [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) · [당시 통합 계획](2026-11-23/merge-review-and-demo-checklist.md) |
| 2026-11-23 | Detection / Correlation · Backend | Recon-Web 저장 계약 및 평가 기반 구축 | L_kkkxn | Draft CI passed (synthetic; 미병합) | [View log](2026-11-23/detection-backend-contract-and-evaluation.md) · [PR #75](https://github.com/psalms5110/2026-fall-semester-capstone/pull/75), [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77), [PR #78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) · [상세 DB/API 기록](2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md) |
| 2026-11-24 | Backend / Data | Phase 11 — 파이프라인 통합 Backend 독립 검증 및 Common Event 정규화 계약 테스트 보강 | somm3122 | In Progress (Backend 독립 검증 완료; 실제 Scenario B 원본 로그 및 Frontend 연동 미완료) | [View log](2026-11-20/backend-data-phase11-integration.md) |
| 2026-11-24 | Backend / Data | Backend API 오류 응답 및 Event Repository 페이지네이션 경계 테스트 보강 | somm3122 | Completed | [View log](2026-11-24/backend-data-api-repository-test-hardening.md) |
| 2026-11-24 | Backend / Data | Phase 12 데이터 품질 및 성능 검증 | somm3122 | Completed | [View log](2026-11-24/backend-data-phase12-data-quality-performance.md) |
| 2026-11-20 | Frontend / Visualization | Phase 4 리뷰 피드백 반영(screen-flow·wireframes 문서, Severity 배지 라벨·5단계 문서화, Evidence 일괄 마스킹) 및 Phase 5~6 라우팅 기반 Event·Detection·Incident 목록/상세 화면 구현 | nagyeong-lee | Completed (Mock 데이터 기준; 로컬 test·lint·build 통과; GitHub Actions spending limit으로 CI 미실행; Timeline·Attack Path·API 연동 미완료) | [View log](2026-11-20/frontend-phase4-6-review-fixes.md) |
| 2026-11-19 | Detection / Correlation · Telemetry / Lab | 단일 RECON-WEB 실측 Run: 원본/Binding 7건·Event 7건·DET-001 1건·DET-002 2건·`inferred` Correlation 후보 1건 검증 | L_kkkxn | Completed (Recon→Web 후보; Incident/DB/API/UI 및 Scenario B 미검증) | [View log](2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) |
| 2026-11-18 | Detection / Correlation | RECON-001 원본 증거 6/6·Common Event 6건·DET-001 실측 후보 1건 보존 및 재현 검증 | L_kkkxn | Completed (RECON-001 단독; DB/API 및 Recon→Web 미검증) | [View log](2026-11-18/detection-correlation-recon001-real-evidence-validation.md) |
| 2026-11-17 | Shared — Frontend · Backend Integration | Local Detection·Incident·Timeline 선택적 API Preview 구현 및 합성 브라우저 통합 검증 | L_kkkxn | Completed (WEB-001 Incident·Timeline 실측 UI 확인; 전체 Scenario B 미완료) | [View log](2026-11-17/team-frontend-local-results-api-preview.md) |
| 2026-11-17 | Detection / Correlation · Shared Backend Integration | WEB-001 Detection 2건·Incident 후보 1건의 PostgreSQL 저장/조회 및 FastAPI Detection·Incident·Timeline 실측 검증 | L_kkkxn | Completed (실측 HTTP 단일 요청 후보 통합; 전체 Scenario B 미완료) | [View log](2026-11-17/detection-correlation-web001-result-api-integration.md) |
| 2026-11-16 | Shared — Detection / Correlation · Backend Evidence | WEB-001 원본 참조 불일치 원인 분석·복구 및 Archive→Common Event→PostgreSQL→FastAPI 검증 경로 문서화 | L_kkkxn | Completed (문제 분석·실측 참조 검증; 전체 Scenario B 미완료) | [View log](2026-11-16/shared-web001-evidence-provenance-recovery.md) |
| 2026-11-16 | Detection / Correlation · Evidence | WEB-001 원본 Archive·정제 Event·임시 PostgreSQL·FastAPI Evidence 참조 6/6 통합 검증 | L_kkkxn | Completed (실측 Event 참조 검증 범위; 전체 Scenario B 미완료) | [View log](2026-11-16/web001-raw-origin-audit.md) |
| 2026-11-15 | Team Integration / Frontend·Backend | Chromium·Vite·FastAPI·일회용 PostgreSQL 브라우저 E2E 검증 (PR #53) | L_kkkxn | Completed (CI browser E2E) | [View log](2026-11-15/team-browser-e2e-postgres-api.md) |
| 2026-11-15 | Team Integration / Backend API | 임시 PostgreSQL→Repository→FastAPI 실제 쿼리 통합 테스트 6건·CI 추가 (PR #52) | L_kkkxn | Completed (ephemeral CI) | [View log](2026-11-15/team-backend-postgres-api-ci-integration.md) |
| 2026-11-15 | Team Integration / Frontend | 기존 EventFilter의 Local API 적용·Previous/Next 페이지 및 Query 경합 보호 (PR #50) | L_kkkxn | Completed (unit/contract CI) | [View log](2026-11-15/team-frontend-events-api-filter-pagination.md) |
| 2026-11-15 | Team Integration / Frontend | 기존 Mock 유지하는 로컬 Events API 선택적 연결 및 응답 계약 테스트 (PR #49) | L_kkkxn | Completed (contract tests) | [View log](2026-11-15/team-frontend-events-api-preview.md) |
| 2026-11-15 | Frontend / Team QA | Evidence 민감값 표시 마스킹 보완 및 합성 테스트 5개 (PR #48) | L_kkkxn | Completed (CI only) | [View log](2026-11-15/team-frontend-evidence-masking.md) |
| 2026-11-15 | Team Integration / Frontend / Backend | 심각도 5단계 수정 및 Frontend·Backend API 자동 CI 검증 (PR #47) | L_kkkxn | Completed (CI only) | [View log](2026-11-15/team-frontend-backend-qa.md) |
| 2026-11-15 | Detection / Correlation | 단일 Run 증거 범위 사전검사 CLI·합성 테스트 및 Lab 인계 계약 (PR #46) | L_kkkxn | Completed (synthetic) | [View log](2026-11-15/detection-run-evidence-preflight.md) |
| 2026-11-14 | Detection / Correlation | PR 자동 회귀 및 Incident 계약 CI 구성 | L_kkkxn | Completed | [View log](2026-11-14/detection-correlation-ci-contract-validation.md) |
| 2026-11-14 | Detection / Correlation | Phase 7 — HTTP 관측·Recon-Web Incident 후보 통합 Preview | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-incident-path-integration.md) |
| 2026-11-14 | Detection / Correlation | Phase 5/7 — Correlation Model 및 Reason Provenance 보존 프로토타입 | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-reason-provenance-prototype.md) |
| 2026-11-14 | Detection / Correlation | Phase 7 — Recon → Web Reason Backend 인계 및 Evidence 보존 경계 검증 | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-phase7-recon-web-handoff.md) |
| 2026-11-14 | Detection / Correlation | Phase 5~6 — Recon → Web Verified-Run Correlation Gate | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-recon-web-gate.md) |
| 2026-11-12 | Detection / Correlation | Phase 7 — WEB-001 Incident 후보 생성 및 전체 테스트 검증 | L_kkkxn | In Progress | [View log](2026-11-12/detection-correlation-phase7-incident-candidate-validation.md) |
| 2026-11-12 | Detection / Correlation | DET-001 Suricata Recon 후보 구현 (Phase 3~4, Phase 5~6 선행) | L_kkkxn | In Progress | [View log](2026-11-12/detection-correlation-det001-recon-initial.md) |
| 2026-11-10 | Backend / Data | Phase 9 — Evidence Traceability 개선 및 검증 | somm3122 | In Progress | [View log](2026-11-10/backend-data-phase9-evidence-traceability.md) |
| 2026-11-09 | Backend / Data | Phase 8 — FastAPI Read-only API 구현 및 검증 | somm3122 | In Progress | [View log](2026-11-09/backend-data-phase8-fastapi-api.md) |
| 2026-11-05 | Backend / Data | Phase 7 — Result Repository 구현 및 검증 | somm3122 | Completed |[View log](2026-11-05/backend-data-phase7-result-repository.md) |
| 2026-11-04 | Detection / Correlation | DET-002 및 WEB-001 실제 로그 Correlation 검증 | L_kkkxn | Completed (MVP) | [View log](2026-11-04/detection-correlation-det002-web001-validation.md) |
| 2026-11-04 | Backend / Data | Phase 6 — PostgreSQL Repository | somm3122 | Completed | [View log](2026-11-04/backend-data-phase6-postgres-repository.md) |
| 2026-11-02 | Backend / Data | Phase 4 — Common Event Normalization | somm3122 | Completed | [View log](2026-11-02/backend-data-phase4-normalization.md) |
| 2026-11-02 | Telemetry / Lab | Phase 7 — auditd 최소 감사 규칙 설계 및 Host Telemetry 검증 | kimmi | Completed | [View log](2026-11-02/telemetry-lab-auditd-validation.md) |
| 2026-11-01 | Frontend / Visualization | Phase 4 — 공통 UI 구조 구현 (Layout, 공통 Component, UI Naming 기준) | nagyeong-lee | Completed | [View log](2026-11-01/frontend-visualization-common-ui.md) |
| 2026-10-31 | Frontend / Visualization | Phase 1~3 — 화면 흐름, 정보 구조, Wireframe 및 Mock Data | nagyeong-lee | Completed | [View log](2026-10-31/frontend-visualization-screen-flow-and-mock.md) |
| 2026-10-25 | Telemetry / Lab | Kali 실습 결과 정리 및 후속 작업 인계 문서 작성 | L_kkkxn | Completed | [View log](2026-10-25/telemetry-lab-kali-handoff.md) |
| 2026-10-25 | Telemetry / Lab | NOISE-001 · RECON-001 · WEB-001 · WEB-002 · OUTBOUND-001 — Kali 개별 실험 및 로그 관측 | L_kkkxn | Completed | [View log](2026-10-25/telemetry-lab-kali-scenario-execution.md) |
| 2026-10-14 | Telemetry / Lab | BASE-001 — Normal Traffic Baseline | L_kkkxn | Completed | [View log](2026-10-14/telemetry-lab-baseline.md) |

> 2026-10-25 기록의 `Completed`는 **문서 작성과 Kali 개별 실험·확인된 로그 관측 범위**에만 적용한다. 익명화 샘플, 요청별 Ground Truth, auditd 검증, Scenario B 연속 재현 및 통합 검증은 별도 후속 작업이다.

2026-11-16의 [원본 감사 기록](2026-11-16/web001-raw-origin-audit.md)은 Archive 식별·검증 도구 개발과 당시 검증 상태를 순차적으로 남긴 이력이다. 같은 날의 [문제 원인 분석·복구 기록](2026-11-16/shared-web001-evidence-provenance-recovery.md)은 원본 파일명 불일치와 레거시 Locator 검증 오류의 진단, 복구 과정의 실제 코드·명령, 격리 PostgreSQL 및 Evidence API 6/6 실측 결과를 한 문서에서 재구성한다. 두 기록의 `Completed`는 해당 WEB-001 Event 참조 검증 범위에 한정된다.

2026-11-19의 [단일 RECON-WEB 실측 검증 기록](2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md)은 기존 RECON-001/WEB-001과 별도로 새 Run을 실행한 후 Nginx·Suricata 원본 증거·익명화 Source Binding·실제 탐지 재생성 및 `inferred` 상관분석 후보 1건을 검증한 이력이다. 검토·승인은 Lab 담당자의 원본 대조에 근거하며, Incident 생성·DB/API/UI와 전체 Scenario B 검증까지 완료했다는 뜻은 아니다.

새 기록을 작성한 사람은 이 표에도 한 행을 추가한다. 날짜가 같아도 서로 다른 작업이라면 각각 별도의 행을 사용한다. 가장 최근 작업이 위에 오도록 정렬한다.

## Directory Structure

```text
docs/progress/
├── README.md
├── TEMPLATE.md
├── 2026-10-14/
│   └── telemetry-lab-baseline.md
├── 2026-10-25/
│   ├── telemetry-lab-kali-scenario-execution.md
│   └── telemetry-lab-kali-handoff.md
├── 2026-10-31/
│   └── frontend-visualization-screen-flow-and-mock.md
├── 2026-11-01/
│   └── frontend-visualization-common-ui.md
├── 2026-11-02/
│   ├── backend-data-phase4-normalization.md
│   └── telemetry-lab-auditd-validation.md
├── 2026-11-04/
│   ├── backend-data-phase6-postgres-repository.md
│   └── detection-correlation-det002-web001-validation.md
└── 2026-11-05/
    └── backend-data-phase7-result-repository.md
```

향후 기록은 작업한 날짜에 해당하는 디렉터리 아래 추가한다.

```text
docs/progress/YYYY-MM-DD/<work-area>-<task>.md
```

파일 이름의 `work-area`는 아래 표의 식별자 중 하나를 사용한다.

| Work Area | File prefix | Examples |
| --- | --- | --- |
| Telemetry / Lab | `telemetry-lab` | `telemetry-lab-network-recon.md` |
| Backend / Data | `backend-data` | `backend-data-nginx-parser.md` |
| Detection / Correlation | `detection-correlation` | `detection-correlation-det-001.md` |
| Frontend / Visualization | `frontend-visualization` | `frontend-visualization-timeline.md` |
| 공통 작업 | `shared` | `shared-event-schema.md` |

같은 날짜·영역에 여러 작업이 있으면 구체적인 `task` 이름으로 구분한다. 날짜 디렉터리는 실제 기록이 있을 때만 생성한다.

## Recording Rules

1. [TEMPLATE.md](TEMPLATE.md)를 복사하여 동일한 항목과 상태값을 사용한다.
2. `Author`에는 실제 작업자의 GitHub 닉네임만 기입한다. 직책이나 역할을 덧붙이지 않으며, 담당 영역은 `Work Area`에 따로 기록한다. 담당 영역과 실제 작업자가 다를 수 있으므로 둘을 구분한다.
3. `Work Area`는 작업 내용의 성격을 기준으로 선택한다. 단순히 작성자의 고정 담당 역할로 결정하지 않는다.
4. `Status`는 `Completed`, `In Progress`, `Blocked` 중 하나를 사용한다. 계획 단계의 작업은 실제 작업 기록으로 등록하지 않는다.
5. 수행 내용과 검증 결과를 구별한다. 실제로 확인하지 않은 성공·탐지·공격 성립 여부를 완료했다고 기재하지 않는다.
6. 작업 결과물의 저장소 상대 경로 및 관련 Issue / Commit / PR 링크를 가능한 범위에서 연결한다. 링크가 아직 없다면 `N/A`로 표시한다.
7. 오류, 해결 내용, 미해결 한계와 후속 검증 조건을 기록한다. 별다른 문제가 없었다면 `특이사항 없음`이라고 기입한다.
8. 문서는 외부 기술 검토자도 독립적으로 이해할 수 있도록 문제 정의, 기술적 판단, 실제 변경 사항, 재현 명령, 검증 결과와 한계를 중심으로 구성한다. 특정 인원에게 전달하거나 작업을 요청하는 내부 인계·지시 문구보다 검증 가능한 기술적 사실과 기준을 서술한다.
9. 명령어·코드·예상 결과는 현재 저장소에 존재하는 실제 경로와 계약을 기준으로 작성하고, 과거 실행 결과·합성 데이터·실측 검증·아직 수행하지 않은 절차를 명확히 구분한다.
10. 의미 있는 작업 단위로 기록한다. 매일 반드시 하나씩 만들 필요는 없다.
11. 작업에 대응하는 코드·데이터·기술 문서가 있으면 가능한 한 동일한 PR에 개발 기록과 Index 변경을 포함한다. 이미 병합된 작업은 기록만 별도 PR로 추가할 수 있다.
12. 비밀번호, 개인키, 토큰, 실제 세션 ID, 비익명화된 민감 로그를 개발 기록에 포함하거나 커밋하지 않는다.

## Documentation Responsibilities

| Location | Purpose |
| --- | --- |
| Repository [`README.md`](../../README.md) | 프로젝트 개요와 핵심 문서 안내 |
| [`docs/infrastructure/`](../infrastructure/) | AWS 및 팀 실습 환경의 구축·검증 문서 |
| [`docs/roles/`](../roles/) | 영역별 책임과 개발 가이드 |
| `docs/progress/` | 날짜·작업·실제 수행자 기준의 개발 이력 |
| [`lab/scenarios/`](../../lab/scenarios/) | 시나리오별 실험 절차·Ground Truth |
| [`lab/samples/`](../../lab/samples/) | 공유 가능한 익명화 로그 샘플 |

## Initial Milestone

기존 AWS Lab 환경 구성과 기본 검증은 [`docs/infrastructure/aws-lab-server-validation.md`](../infrastructure/aws-lab-server-validation.md)에 기록되어 있다.

2026-10-14의 BASE-001은 인프라 준비 이후 정상 HTTP 트래픽을 직접 생성하여 Nginx와 Suricata의 대응 기록을 검증하고, 공유용 데이터셋으로 병합한 첫 번째 데이터 수집 마일스톤이다. 상세 실험 절차 및 한계는 [BASE-001 시나리오 문서](../../lab/scenarios/baseline/README.md)를 기준으로 한다.

## Additional Milestone — Kali Scenario Validation (2026-10-25)

2026-10-25의 작업 기록은 Kali를 사용해 NOISE-001(반복 정상 HTTP 요청), RECON-001(제한적 포트 조사), WEB-001(SQL Injection 시험), WEB-002(Command Injection 시험), OUTBOUND-001(DVWA에서 Kali로 HTTP 통신) 등 **5개 개별 실험**을 진행하고, Nginx·Suricata에서 대응하는 이벤트를 확인한 내용을 정리한 것이다.

- [Kali 실습 실행 및 검증 기록](2026-10-25/telemetry-lab-kali-scenario-execution.md): 실행 시각·명령·관측 결과·실패 및 해결 과정.
- [Lab 인계 및 후속 작업](2026-10-25/telemetry-lab-kali-handoff.md): 원본 보존, 익명화·Ground Truth, auditd 및 통합 검증의 미완료 사항.
- [실험 재현 및 관측 문서](../../lab/scenarios/kali-validation-2026-10-25/README.md): 개별 시나리오 절차와 검증 범위.
- [관측 요약 CSV](../../lab/scenarios/kali-validation-2026-10-25/observation-summary.csv): 관측 이벤트 집계이며, 요청별 정답을 확정한 Ground Truth CSV가 아니다.

이번 기록으로 **Scenario B 전체 Incident Reconstruction이 완료된 것은 아니다.** 이후 2026-11-02 호스트 auditd 최소 규칙 검증과 2026-11-04 WEB-001 비공개 정제 후보를 이용한 초기 Detection/Correlation 검증이 추가됐으나, **DVWA 공격과 Host Evidence의 직접 연결**, 최종 요청별 Ground Truth, 하나의 연속된 Scenario B 재현 및 기능별 통합 검증은 계속 진행해야 한다.

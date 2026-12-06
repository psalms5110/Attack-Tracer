# Incident Log Analysis & Attack Trace Platform

> v0.7 후속 작업: [통합 개발 및 담당자별 Phase 지침서](docs/roles/v07-followup/README.md). 문서 공유이며 기능 병합·실제 Run 완료를 의미하지 않는다.

침해사고 로그 분석 및 공격 추적 플랫폼

> 2026 Fall Semester Capstone Design · 4인 팀 프로젝트  
> 현재 단계(2026-12-07 KST): 제출용 단일 통합 후보 [#194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194). #200 Child Launch 호환성 수정 병합 완료(`14ea99e`, 검증된 `eb1bc06`과 동일 소스 트리). Kali Detection 회귀 797/797, #200 CI 3/3, AWS 제한 Witness 10/10 및 Tailscale Host Outbound HTTP/Flow 대응 PASS(작업자 보고). 최종 시연은 격리 PostgreSQL/FastAPI/React 합성 데이터로 진행한다. 실제 동일 Run, 독립 Ground Truth·정량 탐지 정확도, 실제 DB/UI 인수 및 운영 배포는 후속 검증 대상이다. [제출 준비 현황 및 검증 근거](docs/project-status-2026-12-07.md). 최종 후보 CI와 팀 병합 승인은 별도 확인한다.
> 공식 진행률 스냅샷 기준일: 2026-11-15 (KST), 역사적 기록 유지. 최신 상태는 [2026-12-07 Project Status](docs/project-status-2026-12-07.md), 이전 별도 로컬 작업 집계는 [2026-12-06 Project Status](docs/project-status-2026-12-06.md) 참조. 실측 완성도나 팀 공식 합의 수치로 환산하지 않는다.

## 팀 개발 기준 (v0.7)

공통 개발 브랜치는 `develop/v0.7`이며 담당자별 작업 브랜치와 인수 조건은 [v0.7 팀 작업 요청서](docs/roles/v07-team-handoff-20261130.md)를 따른다. 공통 기준의 신규 CI 및 팀장 확인 전에는 변경 작업을 시작하지 않는다. 기존 Draft PR은 이력으로 보존하며 독립 병합하지 않는다.

## Local Demo (독립 합성 시연)

처음 실행하는 팀원은 [v0.7 사용자 가이드](docs/user-guide-v07.md)를 사용한다. 승인된 정확한 head를 사용하며 #194는 아직 검토 후보이다.

AWS나 공유 DB 없이 개인 PC에서 전체 합성 시연을 실행할 수 있는 [Docker Compose 가이드](demo/README.md)를 제공한다. 실제 PostgreSQL/FastAPI/React를 사용하되 데이터와 검토 근거는 합성이다. `develop/v0.7`의 614acd1에서 Local Demo CI 성공을 확인했다. 기대 기준은 Events 8 / Detections 5 / Incidents 1, Rule 분포 1/2/1/1, Reasons 4, Timeline 8, Attack Path 9 Nodes / 11 Edges다. 기존 #181 Kali 기동 기록과 별도 #188 UI 검증을 보존하되 새로운 통합 head 및 팀 리허설은 별도 확인한다. 실제 공격 성공·탐지 정확도·운영 인증을 의미하지 않는다. 실행 전 가이드의 승인 SHA, 로컬 Docker context 및 격리 조건을 확인한다.

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
```

준비 후 http://127.0.0.1:18080/?source=local 에 접속한다. 종료 시 합성 DB가 사라진다. 실행 전 가이드에서 로컬 Docker context 및 격리 조건을 확인한다.

## Overview

실제 침해사고의 흔적은 하나의 로그에 모두 기록되지 않는다. 네트워크 정찰은 IDS 로그에, 웹 공격 시도는 웹 서버 로그에, 프로세스 실행은 호스트 로그에 각각 남을 수 있다. 개별 로그만 조회하면 서로 연관된 행동을 하나의 공격 흐름으로 파악하기 어렵다.

본 프로젝트는 서로 다른 보안 로그를 공통 이벤트 구조로 정규화하고, 규칙 기반 탐지(Rule-based Detection)와 이벤트 연관 분석(Event Correlation)을 통해 침해사고(Incident)를 재구성하는 플랫폼을 개발한다. 분석 결과는 공격 타임라인(Attack Timeline), 추정 공격 경로(Reconstructed Attack Path), 관련 원본 증거(Evidence) 형태로 제공하는 것을 목표로 한다.

```text
Nginx / Suricata / auditd / Linux Logs
                  │
                  ▼
       Collection & Parsing
                  │
                  ▼
             Normalization
                  │
                  ▼
         Event Storage (DB)
                  │
                  ▼
        Rule-based Detection
                  │
                  ▼
          Event Correlation
                  │
                  ▼
        Incident Reconstruction
                  │
                  ▼
     FastAPI → React Visualization
              ├─ Event / Evidence Viewer
              ├─ Detection / Incident Detail
              ├─ Attack Timeline
              └─ Reconstructed Attack Path
```

핵심 원칙은 관측된 사실(Observed)과 분석으로 추론한 관계(Inferred)를 구분하는 것이다. 단순히 IP나 시간이 같다는 이유만으로 공격의 인과관계를 확정하지 않으며, 탐지 규칙과 연관 분석 근거(`correlation_reason`), 신뢰 수준(`confidence`), 원본 증거 참조를 추적할 수 있도록 설계한다.

## MVP Scope

| 영역 | 구현 목표 |
| --- | --- |
| Log Collection | Web·Network·Host 영역의 로그 확보 |
| Parsing & Normalization | 서로 다른 원본 로그를 Common Event Schema로 변환 |
| Detection | Port Scan, Web Attack Attempt, Suspicious Host Activity, Outbound Network Event 등의 규칙 기반 분석 |
| Correlation | 시간, IP, Host, Process, Flow, Event Sequence 등의 복합 조건으로 이벤트 연결 |
| Incident | Detection 및 Evidence를 연결하여 하나의 Incident 구성 |
| Visualization | Event 조회, 탐지 결과, Incident 상세, Timeline, Attack Path 표시 |
| Evaluation | 정상·공격 데이터의 Ground Truth를 이용해 탐지 및 연관 분석 결과 검증 |

본 프로젝트는 Enterprise SIEM 전체 기능을 구현하는 것이 아니라, 실제 로그를 입력으로 받아 근거를 설명할 수 있는 하나의 Incident까지 재구성하는 End-to-End MVP를 우선한다.

## Main Validation Scenario

대표 검증 대상은 Scenario B — Web-to-Host Activity다.

```text
Network Recon / Port Scan      [Suricata]
             ↓
Web Attack Attempt             [Nginx / Suricata]
             ↓
Suspicious Host Activity       [auditd 등 Host Evidence]
             ↓
Outbound Network Event         [Suricata / Network Evidence]
             ↓
Incident Reconstruction
             ↓
Attack Timeline / Attack Path
```

정상 요청과 무관한 Noise Event를 함께 사용하여 오탐(False Positive)과 잘못된 이벤트 연결(False Correlation)도 점검한다. SSH 인증 공격을 중심으로 하는 Scenario A — Authentication Attack은 후속 검증·확장 후보로 유지한다.

> 현재 저장소의 RECON·WEB·OUTBOUND 실험은 단계별 개별 실행 기록이다. 해당 기록들을 하나의 연속된 Scenario B Incident로 재현하거나, 전체 Correlation Pipeline이 검증됐다는 의미는 아니다.

## Lab Environment

팀 공용 실습 환경은 AWS EC2 기반으로 구축했다. 팀원은 Tailscale 사설 네트워크와 개인 SSH Key를 사용하여 접근한다.

```text
Team PC / Kali Linux
        │
        │ Tailscale (Private Network)
        ▼
AWS EC2 · Ubuntu Lab Server
        │
        ├─ Nginx Reverse Proxy :80
        │      └─ 127.0.0.1:8000 → DVWA (Docker) → MariaDB
        ├─ Suricata (Network / IDS Evidence)
        ├─ auditd (Host Evidence)
        └─ Tailscale / SSH
```

DVWA는 공격 및 정상 트래픽을 재현하기 위한 의도적으로 취약한 실습 대상이며, 이 프로젝트에서 개발하는 최종 웹 플랫폼이 아니다. DVWA와 데이터베이스를 공개 인터넷에 직접 노출하지 않는 것을 원칙으로 한다.

| Telemetry Source | 관찰 대상 | 주요 로그 |
| --- | --- | --- |
| Nginx | HTTP Method, URI, Status, Client IP 등 웹 요청 | `/var/log/nginx/access.log` |
| Suricata | Network Flow, HTTP, Alert 등 네트워크 이벤트 | `/var/log/suricata/eve.json` |
| auditd | Process, Command, File 등 호스트 활동 | `/var/log/audit/audit.log` |
| Authentication / System Logs | SSH, sudo, 서비스 및 시스템 이벤트 | 환경별 시스템 로그 |

Nginx·Suricata에서 일부 동일 HTTP 요청의 대응 기록을 확인했으며, auditd 서비스의 기본 기록 기능도 확인했다. 다만 Docker 내부의 특정 공격 행위가 auditd의 어떤 Host Event로 기록되는지는 추가 검증 대상이다.

## Current Progress

### 2026-12-07 제출 준비 (최신)

- #200 수정 커밋 `eb1bc06`의 797개 회귀 및 CI 3종 성공, AWS 기본 bpftrace 0.25.0에서 FD/TCP/Same-child/Coordinated 검증 성공. 통합 후보에 병합했다.
- Tailscale Host Outbound HTTP와 Flow의 동일 Flow ID를 확인했다. `ens5` 및 Docker 직접 Outbound, NAT 유효성은 미검증이다.
- 제출 경로는 실제 개별 관측 근거 + 격리 합성 E2E 시연으로 동결한다. 실제 단일 Scenario B와 독립 평가를 완료했다고 주장하지 않는다. 최종 후보의 정확한 CI/리허설 및 팀 승인 후 공통 브랜치 병합을 검토한다.
- [최종 체크리스트](docs/project-status-2026-12-07.md). 이하 이전 기록의 PR 대기 상태와 작업률은 당시의 역사적 기록이다.

### 2026-12-03 통합 준비 현황

- 공통 develop `614acd1` CI 4종 성공. Backend 담당자의 Phase 13–15 검토 및 성능 기록 병합 완료.
- Detection #184: 별도 CI 성공, 실제 Conntrack Lifecycle/U1 진단 성공. S1 및 동일 child 실측 미완료. [Kali 재개 체크포인트](docs/evaluation/v08-detection-resume-and-handoff.md#7-kali-pause-checkpoint--2026-12-03-kst).
- Backend #187: 합성 PostgreSQL logical restore 10개 테이블/247행/21 API 응답 일치. Frontend #188: Reason 링크, 오류 복구, 키보드·그래프 규모 합성 검증 성공. 두 지원 PR은 미병합 상태에서 통합 후보로만 결합했다.
- [통합 검증 후보](docs/evaluation/v07-integrated-validation.md): 개별 PR의 정확한 소스와 병합 부모 및 검증 범위. 새 통합 후보 CI·팀 승인·리허설은 미확정. 기존 공식 진행률 스냅샷은 갱신하지 않는다.

### 최신 검증 요약 (2026-11-29, KST)

- [Development Log Index](docs/progress/README.md): 2026-11-23~29의 날짜별 통합 기록과 팀원 기록을 유지하고 79개 세부 기술 기록은 [Technical Record Archive](docs/technical/README.md)로 분리. 원본 기술 내용과 PR/CI 근거를 보존한다. 문서 정리 자체는 기능 코드 변경이나 main 병합이 아니다.

- v0.6 Phase 05: #168 정확한 head의 Detection 및 PG/API/Chromium CI 모두 성공(619 + 11 + 8 tests OK; 신규 회귀 3개 통과). DET-004 Flow ID uint64 검증 및 DET-003/004 문자열 검증 공통화. 실제 전체 Scenario B·독립 평가·팀 승인 대기. [개발 기록](docs/technical/2026-11-29/v06-det004-flow-boundary.md).

- v0.6 Phase 04: #166 exact head CI 2종 성공 및 DET-002 회귀 3개 통과(613 + 11 + 8 tests OK). DET-003 식별자 및 원본 참조의 NUL/고립 surrogate 검증 강화와 합성 회귀 3개 추가. 해당 후속 CI는 [개발 이력](docs/progress/README.md) 참조. [개발 기록](docs/technical/2026-11-29/v06-det003-identity-text.md).

- v0.6 Phase 03: #165 정확한 head 3개 CI 성공 및 DET-001 신규 회귀 통과 확인(610 + 11 + 8 tests OK). DET-002의 비문자열 source_type과 요청 대상 원문 ASCII 제어문자/공백 처리 보완, 합성 회귀 3개 추가. 해당 후속 CI는 [개발 이력](docs/progress/README.md) 참조. [개발 기록](docs/technical/2026-11-28/v06-det002-input-boundary.md).

- v0.6 Phase 02: #164 Lab 재점검 기록이 반영된 main `be53779`를 #163 후속 후보에 실제 두 부모 merge로 통합. DET-001의 누락/공백/비문자열 record_locator Flow 제외 및 회귀 추가. 해당 후속 CI는 [개발 이력](docs/progress/README.md) 참조, 실제 Witness/Run·Ground Truth·팀 인수 미완료. [통합·규칙 안정화 기록](docs/technical/2026-11-28/v06-main-sync-det001-traceability.md).

- [v0.6 중간 개발 현황 및 통합 검증 보고서](docs/project-status-2026-11-28.md): #162 exact head CI 2종/4 jobs 성공, 신규 회귀 통과 확인. 구현·검증·실측·인수 상태 및 잔여 우선순위 정리. 공식 진행률과 main 병합 상태는 변경하지 않음.

- v0.6 Phase 01: 평가 Case ID 검증을 직접 평가기·JSON v1.0/v1.1·CSV에 통일. 경계 공백/NUL을 거부하여 모호한 중복 집계를 방지; 기존 유효 입력의 지표 및 출력 계약 유지. 합성 회귀 및 #162 CI 성공; 실제 Ground Truth 검증 별도. [개발 기록](docs/technical/2026-11-28/evaluation-case-id-integrity.md).

- 안정화 Phase 07-J: [최종 시연 실행서](docs/evaluation/scenario-b-demo-runbook.md) 작성. 10분 발표 제안, 실제 UI 경로/기대값, no-DB synthetic 회귀, CI 통합 근거, 별개 실제 부분 관측, 실패 시 대체 및 리허설 기록. #160 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. 실제 리허설·시연 DB·전체 실측·팀 승인 대기.

- 안정화 Phase 07-I: #159 최종 통합 후보 CI 3종/6 jobs 성공. [설치·실행 재현 가이드](docs/reproduction-guide.md) 작성(Sample / DB 없는 회귀 / CI E2E / 승인된 실제 DB 분리). Node 24.22.3, Python 3.11.18, PostgreSQL 16.16 실측 버전과 경고 기록. 로컬/Windows/Codespaces 재현 미확인. 신규 문서 CI 및 팀 승인 별도.

- 안정화 Phase 07-H: #158 CI 3종/6개 Job 성공, Timeline 10.452→5.561ms(14→6 SQL). 종합 검증 및 인수 조건 정리, Markdown-only 최신 통합 후보 제안. [종합 검증 보고서](docs/evaluation/scenario-b-consolidated-validation-20261128.md) · [통합 기록](docs/technical/2026-11-28/scenario-b-final-integration-candidate.md).

- 안정화 Phase 07-G4: #157 CI 3종 성공, Detection100 129.859→16.580ms(202→3 SQL), Incident32 106.073→19.169ms(226→6 SQL). Incident Reason 참조 및 Timeline 4-column batch 조회 추가, 상세/Timeline/Path 동일 DB paired 비교 및 오류 검증. 신규 CI/Backend 검토 대기. [상세 조회 설계](docs/technical/2026-11-28/scenario-b-batch-detail-optimization.md).

- 안정화 Phase 07-G3: 수정 #156 성능 job 성공, Detection page100 202회/209.906ms, Incident page100(32 반환) 226회/170.857ms. Batch Loading 목록 구현 및 동일 DB paired 응답/SQL 비교 추가. 기존 상세·Timeline·API 계약 유지, 신규 CI/Backend 검토 대기. [Batch 설계](docs/technical/2026-11-28/scenario-b-batch-page-optimization.md).

- #156 최초 Quality·기존 격리 DB/API·Chromium 성공, 성능 전용 job의 응답 검사 실패. `raw_ref` 부분문자열이 허용된 `has_raw_reference` Boolean에도 일치하는 오류 확인. Benchmark guard만 정확한 중첩 key 검사 및 metadata 형식 확인으로 수정, 4개 회귀 테스트 추가. 수정 CI 및 실측 대기. [오류·수정 기록](docs/technical/2026-11-28/scenario-b-db-api-performance.md#initial-ci-failure-and-guard-correction--156).

- 안정화 Phase 07-G2: #155 Quality/PG/API/Chromium 성공, 실제 저장 그래프 자동 검증. 전용 격리 CI DB 1/8/32 Incident의 mapping 저장·readback, Repository/ASGI 읽기 18종, SQL 실행 수 및 latency 측정 추가. 신규 CI 대기, 운영/공용 DB 미변경. [DB/API 성능 설계](docs/technical/2026-11-28/scenario-b-db-api-performance.md).

- 안정화 Phase 07-G: #154 CI 2종/608개 단위 테스트 및 3자 성능 비교 성공. [합성 성능 종합 보고서](docs/evaluation/scenario-b-synthetic-performance-summary.md). 저장된 Attack Path의 안전한 projection 기반 SVG 방향 그래프, 선택·zoom·scroll 및 기존 목록 유지; Frontend 담당자 검토 후보, 신규 CI 대기. [그래프 설계](docs/technical/2026-11-27/scenario-b-attack-path-graph.md).

- 안정화 Phase 07-F3: 수정 #153 CI 2종/605개 단위 테스트 성공, Recon-Web 128×128 경쟁 27.157→13.592ms(49.95% 감소). DET-001 양성 경로의 eager 비용을 줄이기 위해 최초 greedy 실패 후 필요한 suffix bound만 1회 구성, 기존/ eager/ lazy 3자 비교 추가. 신규 CI 대기. [설계 및 측정 기준](docs/technical/2026-11-27/scenario-b-det001-lazy-bound.md).

- #153 최초 CI: PG/API/Chromium 및 604개 단위 테스트 성공, Recon-Web paired benchmark 실패. 합성 source/destination 동일 IP 생성 오류를 확인해 fixture 수정 및 1/16/64/128 전체 규모 회귀 추가. 탐지·상관 정책 유지, 수정 head CI/성능 결과 대기. [실패 원인 및 수정 기록](docs/technical/2026-11-27/scenario-b-recon-web-index-optimization.md#initial-ci-failure-and-correction--153).

- 안정화 Phase 07-F2: #152 CI 2종 성공, DET-001 2048 밀집 합성 336.006→17.877ms(94.68% 감소), 4포트 반복 15.46% 시간 증가도 기록. Recon-Web endpoint/time index 및 range degree로 기존 1:1 후보 정책 보존, 300 seeded differential/paired benchmark 추가. 신규 CI 대기. [상관분석 최적화](docs/technical/2026-11-27/scenario-b-recon-web-index-optimization.md).

- 안정화 Phase 07-F: #151 CI 2종 성공, 밀집 2048 TCP baseline 332.606ms(합성 중앙값). DET-001 필수 cardinality bound로 불가능한 시작점만 건너뛰고 기존 greedy 결과 보존. 600 seeded differential 및 동일 runner paired benchmark 추가. 신규 CI/개선율 대기. [최적화 설계·실측 기준](docs/technical/2026-11-27/scenario-b-det001-window-optimization.md).

- 안정화 Phase 07-E: 합성 밀집 TCP/분산 구획/경쟁 Recon-Web/개별 탐지·연관·분석/고정 RAW 및 same-process·direct-child Mapping 단계별 성능 기준 추가. 출력 일치 및 aggregate CI 측정, 신규 결과 대기. 실제 성능 및 DB/API latency 미검증. [성능 검증 설계·수식](docs/technical/2026-11-27/scenario-b-stage-performance-baseline.md).

- 안정화 Phase 07-D: #149 정확한 head CI 3종 성공. [종합 기술 설계서](docs/scenario-b-technical-design.md) 작성(아키텍처, 탐지·상관분석, 독립 증거, 재현성, ERD, API 보안, 평가 수식 및 검증 한계). 실제 Lab/운영 승인 보류. [개발 기록](docs/technical/2026-11-27/scenario-b-technical-design.md).

- 안정화 Phase 07-C: #148 CI 3종 성공; 최신 main 대비 54 ahead/0 behind, 157 files. 검증 코드 유지 및 단일 RC 문서 정비. 실제 Lab 보류, 팀 승인/공용 DB/운영 배포 미수행. [통합 검토 기록](docs/technical/2026-11-27/scenario-b-stabilized-release-candidate.md).

- 안정화 Phase 07-B: #147 Quality/PG/API/Chromium 및 direct-child 신규 단계 성공. 임시 Evidence Bearer 입력 엄격화(ASCII/중복/길이), Event ID 대조, v1 정상·처리된 오류 no-store, UTC 경계 422, 5개 API 회귀 추가. 운영 인증/RBAC/접근 감사 미완료, 폐쇄형 개발 환경 유지. 신규 CI 대기. [보안 검토·구조도·수식](docs/technical/2026-11-27/scenario-b-api-boundary-hardening.md).

- 안정화 Phase 07-A: 실제 Lab 작업 일시 보류, 합성 direct-child Mapping CLI를 별도 격리 DB/Chromium 후보로 확장. 부모 셸 Host 근거, 자식 socket 소유 관계, lineage 누락/변조/모드 변경 거부, 10개 테이블 rollback 및 기존 데이터 보존 검증. 신규 CI 대기. [검증 구조도·수식](docs/technical/2026-11-27/scenario-b-direct-child-integration.md).

- 안정화 Phase 07 검증 완료: #145 `3717faf` CI 3종 성공. 신규 Mapping CLI의 격리 PostgreSQL rollback/insert/readback 및 동일 Chromium 후보 검증 단계도 success 확인. Phase 08 실제 witness 수집은 AWS 기본/관리자 metadata 조회만 완료; 승인된 eBPF load/attach 및 child exec smoke 미실행. [현장 검증 Gate](docs/technical/2026-11-27/scenario-b-witness-field-gates.md).

- 안정화 Phase 07: #144 CI 2종 성공. Mapping CLI 합성 SNAT 후보를 disposable PostgreSQL과 실제 Chromium까지 연결하는 CI 회귀 추가. 원본·증거·승인 변조, 불완전 후보, 대상 DB/승인, late SQL PK 충돌 rollback, 10개 테이블 row snapshot 및 공개 응답 비공개 필드 검증. 신규 CI 미검증, 실제 Lab/독립 증거 아님. [검증 구조도·수식](docs/technical/2026-11-27/scenario-b-mapping-integration-regression.md).

- 안정화 Phase 06: #143 CI 2종 성공. 비공개 단일 Run Mapping CLI prepare/preview/analyze/replay/plan/insert/verify 추가. 고정 owner-only workspace, strict JSON, 결과 덮어쓰기 금지, 독립 검토 입력 및 저장 전 원본 replay, 명시적 DB 승인과 readback. 신규 CI/실제 Mapping DB 통합 미검증. [실행 계약·구조도·수식](docs/technical/2026-11-27/scenario-b-mapping-workflow-cli.md).

- 안정화 Phase 05: #142 Detection CI 성공(통합 CI 최초 조회 진행 중). audit socket 증거 진단에서 실패/성공·진행 중 connect의 주소 누락과 orphan SOCKADDR를 구분하고 손상 입력은 거부한다. Strict mapping은 모든 불완전 그룹 거부 유지. 진단 v1.1/exit 3 추가, 실패 connect 후보 제외 및 경쟁 집계 유지. [개발 기록(수식·흐름도)](docs/technical/2026-11-27/scenario-b-audit-parser-stabilization.md). 신규 CI/실제 수집 미검증.

- 안정화 Phase 04: #140 CI 2종 성공, #141 Detection CI 성공(통합 CI 최초 조회 진행 중). 전체 동일 boot witness의 UTC/monotonic 경과 편차(100ms), audit/monotonic 경과 편차(250ms), birth witness 일관성을 검사하고 불일치 시 후보를 보류한다. 허용치는 잠정 정책이며 실측 clock calibration·신규 CI 미검증. [개발 기록](docs/technical/2026-11-27/scenario-b-clock-consistency.md).

- 안정화 Phase 03: #140 Detection CI 성공(통합 CI 최초 조회 진행 중). Lab Intake v1.1에서 실제 Flow interval과 명시적 report capture 종료 시각을 분리하고 지연·범위 초과·잘못된 interval을 집계한다. 기존 Event/Reason/Timeline 계약 유지. 신규 CI 및 실제 Run 적용 미검증. [개발 기록](docs/technical/2026-11-27/scenario-b-flow-intake-window.md).

- 안정화 Phase 02: #139 통합 CI 3종 성공. 원본 RAW·mapping witness·독립 검토·전체 wrapper를 저장 직전에 재실행/대조하는 opt-in plan/insert/verify Python API 추가. 완전 후보와 무차단 mapping만 허용. 기존 DB schema/legacy 경로 유지, 매핑 증거 자체는 DB 미저장. 신규 CI 및 mapping 전용 PostgreSQL 실측/통합은 별도. [개발 기록](docs/technical/2026-11-27/scenario-b-mapping-persistence.md).

- 안정화 Phase 01: #137과 최신 main을 두 부모 merge `bb40da9`로 결합했다. Lab 11/27 기록 원문과 양쪽 progress index 보존(표 구분선 위치 수정). 신규 코드 변경 없음; 새 통합 CI 및 팀 승인 별도. [통합 및 안정화 기록](docs/technical/2026-11-27/scenario-b-v05-stabilization-integration.md).

### 이전 검증 요약 (2026-11-26, KST)

- Phase 6b: 실행자 제공 AWS 관리자 조회에서 고정 tracepoint format 13/13 접근 가능, bpftrace 0.25.0 / bpftool 7.7.0 / libbpf 1.7, conntrack/NAT 커널 모듈 및 집계 확인, conntrack 사용자 공간 패키지 미설치 확인. 승인 후 한 개 tracepoint의 제한된 load/attach 및 정상 child 관측 시험 제안; 실제 추적·cookie/NAT 수집 미검증. [개발 기록](docs/technical/2026-11-26/scenario-b-witness-collector-preflight.md).

- Phase 6a 후속: #135 CI 2종 성공. 실행자 제공 AWS 기본 조회에서 x86_64 AWS 커널, BTF 파일, bpftrace/bpftool/perf 가시성 확인; tracefs 관리자 권한 필요, conntrack PATH 미발견 및 proc 테이블 경로 없음. standalone 도구 실측 및 관리자 조회, 실제 수집은 별도 미검증. [개발 기록](docs/technical/2026-11-26/scenario-b-witness-collector-preflight.md).

- Process–Socket–Flow Phase 6a: #134 CI 2종 성공. 실제 독립 witness 수집에 앞서 AWS 비관리자 계정의 /proc·BTF·tracepoint·conntrack·도구 및 권한 가시성을 읽기 전용으로 집계하는 standalone preflight와 수집 계획을 추가했다. 실제 수집/추적 활성화/권한 검증 및 신규 CI·현장 실행은 미완료. [개발 기록](docs/technical/2026-11-26/scenario-b-witness-collector-preflight.md).

- Process–Socket–Flow Phase 5: #133 Detection CI 성공(통합 CI 최초 조회 진행 중). 명시적 독립 생성 witness 기반 direct-child 비교 및 기존 mapping review bridge 선택 모드를 추가했다. 부모 DET-003과 자식 소켓/Flow 후보를 원본 재검증 후 연결하며 PPID 단독 추정·자동 review 없음. 신규 CI 및 실제 수집 미확인. [개발 기록](docs/technical/2026-11-26/scenario-b-child-flow-mapping.md).

- Process–Socket–Flow Phase 4: #132 CI 2종 성공. 후속 후보에 원본 재수집/매핑 replay, audit serial·EVE line 기반 Event binding 및 별도 검토 snapshot을 요구하는 opt-in RAW 분석 진입점을 추가했다. 기존 Host–Outbound gate/Workflow 재사용, 기존 일반 진입점 유지, 자동 review/DB 없음. 실제 witness·자식 프로세스·전체 Run 및 신규 CI 미확인. [개발 기록](docs/technical/2026-11-26/scenario-b-mapping-review-bridge.md).

- Process–Socket–Flow Phase 3: #131 CI 2종 성공. 후속 후보에 원본 audit/EVE 해시와 Phase 2 witness 재실행, 독립 socket 5-tuple 및 명시적 SNAT original/reply 대응, Flow 시작·유효구간·경쟁 관측 비교를 추가했다. 수집/인증/실제 매핑 및 Correlation Gate 연동 미완료; 신규 CI 별도. [개발 기록](docs/technical/2026-11-26/scenario-b-socket-flow-mapping.md).

- Process–Socket–Flow Phase 2: #130 Detection CI 성공(통합 CI 확인 중). 비공개 원본 해시와 독립 operation-time witness를 대조하여 boot/PID namespace/start ticks 및 socket cookie/FD 일치, 순서·경쟁 후보를 검사하는 same-process 비교 계층 추가. 실제 witness 수집·인증, 자식 프로세스/NAT/Flow 연결은 미구현·미검증. 신규 CI 별도. [개발 기록](docs/technical/2026-11-26/scenario-b-process-socket-mapping.md).

- Process–Socket–Flow Phase 1: 기존 Common Event/Detection 계약을 유지하고 native audit SYSCALL/SOCKADDR의 비공개 실행·소켓 관측 복원, IPv4 목적지 및 connect 반환 상태 구분, 동일 export PID/FD 기반 잠정 pair 검사 추가. 기존 5파일 집계 CLI 제공; 소유권·NAT·Flow·review 자동 확정 없음. 신규 CI/현장 실행 미확인. [개발 기록](docs/technical/2026-11-26/scenario-b-audit-socket-evidence.md).

- 실제 개별 센서 검증 PASS (실행자 제공 Kali 출력): #128 `338471e` CI 2종 성공, 동일 head에서 원본 체크섬 5/5, 29줄→Common Event 10개, 지원 밖 19줄, 수집·스키마 오류 0, DET-001/002/003/004 = 0/0/1/1, Flow 보고 지연 65.800035초, exit 0. 정상 관측의 규칙 일치이며 공격 성공·정량 정확도·단일 Run 연관·DB 저장은 미검증. [실측 결과](docs/technical/2026-11-26/scenario-b-real-probe-results.md).

- 실측 개별 검증 준비: #127 ENRICHED 개선 CI 3종 성공. 5개 비공개 정상 관측 export의 체크섬·정규화·개별 DET-001~004 결과와 Flow 보고 지연을 집계하는 읽기 전용 CLI 추가. 실제 파일 실행 및 신규 CI 미확인; 독립 실험 통합/Incident 생성/DB 저장 없음. [실행서](docs/technical/2026-11-26/scenario-b-private-probe-validation.md).

- 실측 로그 형식 후속: #126 Flow 시간 개선 Detection 및 PG/API/Chromium CI 성공. 후속 후보에 native RAW/ENRICHED auditd의 0x1d 구분자 처리, RAW 숫자 필드만 신뢰하는 기존 실행 투영, 원본 해시·물리적 줄 참조 유지 및 회귀 테스트를 추가했다. 운영자 체크섬 확인 5/5, 실제 로그 처리 및 신규 CI 미확인. socket/connect 정규화 및 전체 실측은 별도. [개발 기록](docs/technical/2026-11-26/scenario-b-auditd-enriched-compatibility.md).

- 실제 Lab 정상 관측: Nginx/Suricata HTTP, auditd 프로세스 및 connect, Suricata Outbound Flow 개별 관측과 비공개 5파일 체크섬 확인(운영자 보고). 약 66초 Flow 보고 지연 및 ENRICHED 형식 확인. #125 수정 head CI 2종 성공. 후속 후보에서 Host–Outbound의 검증된 Flow 시작 시각을 시간 조건에 사용하며 기존 Event timestamp 및 legacy 계약 유지. 신규 CI, ENRICHED 호환성, 실제 탐지 및 전체 Run 미완료. [실측 후속 기록](docs/technical/2026-11-26/scenario-b-flow-time-semantics.md).

- 안정화 Phase 02: #124 Detection 및 PG/API/Chromium CI 최종 성공. 후속 후보는 고정 합성 후보 + 정상 HTTP/UDP noise에 대한 6개 분석 작업의 반복 벤치마크를 추가한다. 시간·처리량 및 선택적 별도 Python allocation peak 측정, 결과 동등성 확인. 신규 CI/실측값 미확인; DB/API/RAW 성능 및 실제 Lab 정확도 범위 아님. [벤치마크 실행서](docs/technical/2026-11-26/scenario-b-performance-benchmark.md).

- 안정화 Phase 01: #123 `614ba60`의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766533) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766703) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766684) CI 3종 최종 성공. 후속 후보는 단일 Workflow 호출 내 동일한 전체 replay 중복을 제거한다. 독립 진단/평가 API와 DB 검증 경계 유지, 결과 계약 유지; 신규 CI 및 실제 성능 측정은 미확인. [안정화 기록](docs/technical/2026-11-26/scenario-b-workflow-replay-refinement.md).

- 실측 인수 포함 통합 검토 후보: #121 연속 합성 E2E 최종 성공 ([Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073)), #122 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) success · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) in_progress (조회 시점). main 대비 누락 커밋 없음. `release/scenario-b-v05-lab-20261126`는 #122 기능을 유지하고 현장 점검·실험 인수·평가·승인 절차만 문서화한다. [현장 실행서](docs/evaluation/scenario-b-field-runbook.md). 실제 서버 점검과 실측 자료 확보, 팀 승인 및 신규 RC CI는 별도.

- Lab RAW 인수 사전점검: #121 Quality 성공, PG/API/Chromium 최초 조회 실행 중. 기존 Recon-Web preflight를 유지하고, 후속 후보에 별도 읽기 전용 private RAW intake 점검을 추가했다. POSIX 파일·디렉터리 권한, 3종 출처, UTC 범위, 파싱 및 관측 형태 집계만 검증한다. 실제 센서·원본 진위·독립 검토·실측은 별도. [실행 및 인수 체크리스트](docs/evaluation/scenario-b-lab-intake-preflight.md).

- v0.5 RAW→Browser 연속 합성 회귀: #120 `f43de55` CI 3종 최종 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749448) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749378) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749444)). 후속 브랜치에 기존 브라우저 회귀 후 동일 합성 RAW prepare/analyze CLI→Persistence plan/insert/verify→실제 API/Chromium을 연결하는 CI 전용 테스트를 추가했다. 새 CI·실제 Lab·팀 승인 미완료. [검증 기록](docs/technical/2026-11-26/scenario-b-raw-browser-e2e.md).

- v0.5 Release Candidate: #119 `e9f496e` CI 3종 최종 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778)); main `3d7b2fe` 대비 ahead 24 / behind 0. 기존 코드 및 테스트를 그대로 유지한 단일 검토 후보 `release/scenario-b-v05-20261126`를 준비했다. [팀 검토·시연 체크리스트](docs/scenario-b-v05-release-candidate.md). 신규 RC CI, 팀 승인, 실제 Lab/DB 적용은 미완료.

- v0.5 검증된 Workflow→PostgreSQL 연결: #118 head `7807a5d`의 Detection 및 PG/API/Chromium CI 최종 성공. 후속 Draft에서 오프라인 plan, 명시적 신규 insert, 읽기 전용 verify CLI를 추가했다. 기존 원자적 저장을 재사용하고 Incident/Attack Path/private Reason binding을 저장 직후 재조회한다. 접속 대상은 명시된 loopback PostgreSQL 및 DB 이름 확인으로 제한한다. 신규 CI·실측·팀 DB 적용 미완료. [개발 기록](docs/technical/2026-11-26/scenario-b-persistence-workflow.md).

- RAW→Workflow 인수 연결: #117 head `6bce759`의 Detection 및 PG/API/Chromium CI 최종 성공. 신규 후보에서 세 원본 파일의 SHA-256, 정규화 결과 및 오류/지원 밖 기록을 비공개 prepare package로 보존하고, 별도 검토 후 재수집 결과와 정확히 일치할 때만 기존 Workflow로 전달한다. 오류 포함 자료는 분석 거부, 사전 구획된 전체 Event 집합만 지원. 신규 CI·실측·팀 승인 미완료. [개발 기록](docs/technical/2026-11-26/scenario-b-raw-workflow.md).

### 최신 검증 요약 (2026-11-25, KST)

- v0.5 통합 실행 CLI: #116 head `c223e7c`의 Detection 및 PG/API/Chromium CI 최종 성공. 후속 브랜치에서 분석·재실행·진단을 단일 private JSON package로 생성하고, 기존 package 및 독립 labels를 제공하면 정량 평가까지 실행하는 도구를 추가했다. 새 파일만 원자적으로 발행하며 기존 결과 형식 및 저장 정책은 유지한다. 신규 CI·실측·팀 승인 미완료. [개발 기록 및 실행 방법](docs/technical/2026-11-25/scenario-b-workflow.md).

- v0.5 분석 중단 진단: #115 head `eb5fb5a`의 Detection 및 PG/API/Chromium CI 최종 성공. 후속 브랜치에 기존 3개 연관 Gate와 구성 조건을 공유하는 재실행 검증 기반 집계 진단 CLI를 추가했다. 후보 미출력·복수 출력·연결점 불일치를 구분하되 기존 분석/저장/평가 출력과 식별자는 변경하지 않는다. 신규 CI·실측·팀 승인 미완료. [개발 기록](docs/technical/2026-11-25/scenario-b-diagnostics.md).

- v0.5 Incident 계약 호환성 보강: #114 head `ad72f9f`의 Detection, Quality, PG/API/Chromium CI 모두 최종 성공. 후속 브랜치에서 빈 Event, UTC 형식, 중복 Reason ID, 제공된 Detection의 Incident 경계 검증을 강화하고 canonical/storage Incident의 동일성 및 Backend 저장 준비 검증을 위한 회귀 테스트를 추가했다. 신규 CI 및 팀 검토는 미완료. 기존 Scenario B 식별자·재실행·DB 정책은 변경하지 않으며 실제 Lab 평가도 미수행. [개발 기록](docs/technical/2026-11-25/incident-mapper-compatibility.md).

- v0.5 통합 검토 후보: main `3d7b2fe`와 #113 `fcbc8c7`의 변경을 합친 `c81d8d6`. main의 24개 후속 변경(Incident contract mapper 및 테스트 2개 포함)을 보존하고 #113의 기능 변경 75개를 유지했다. 양쪽 변경 경로 중복 없음 및 compare 파일 통계 일치 확인. #113 Detection 및 PG/API/Chromium CI 최종 성공. 새 통합 head CI 및 팀 승인, 실측 검증은 별도이며 아직 완료되지 않았다. [개발 기록](docs/technical/2026-11-25/scenario-b-v05-integration.md).

- #111 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) (`fcbc8c7`, #111 기반)에 2–100개 독립 Run의 재실행 기반 평가와 대상별 혼동행렬 합산을 추가했다. 중복 Run/Event/raw_ref 및 합성·실측 자료 혼합을 거부하고 미대응 예측이 있는 Run이 포함되면 해당 대상의 합산 metrics를 보류한다. 신규 CI: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 Lab 자료·정답·실측 성능 미확보. [Multi-Run 평가](docs/evaluation/scenario-b-multi-run-evaluation.md).

- #110 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) (`4c74f7f`, #110 기반)에 독립 레이블과 재실행 검증된 Event 기회별 예측을 정확히 대조하는 8개 대상 평가 기능을 추가했다. 미대응 출력이 있는 대상의 metrics는 보류한다. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 Ground Truth·실측·정확도는 미확보. [예측 대조 평가](docs/evaluation/scenario-b-prediction-matching.md).

- #108 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) (`b6a680b`, #108 기반)에 저장된 분석 결과 전체의 재실행 비교와 비공개 snapshot receipt 기능을 추가했다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270): in_progress. 원본 로그 진위·외부 검토 인증·실측·공용 DB 적용은 별도이며 수행하지 않았다. [분석 재실행 검증](docs/evaluation/scenario-b-replay-receipt.md).

- #107 Detection 및 PostgreSQL/API/Chromium CI 최종 성공. [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108) (`ebeff79`, #107 기반)에 검토된 13열 CSV를 1.1 평가 집계에 직접 연결하는 CLI를 추가했다. explicit boolean, 검토 문맥, 제외 사유와 중복·형식 검증; 원본 행/Case ID 비출력. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718): success. 실제 레이블·실측 결과 미확보. 기존 Lab 자료는 [재사용 검토](docs/evaluation/lab-dataset-reuse-review.md) 참조.

- [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음. [실측 평가 실행 및 인수 양식](docs/evaluation/scenario-b-lab-handoff.md).

- 최신 단일 팀 검토 후보: [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) (`a07c7d4`, base `b35dc85`). #99–105의 기능 파일 67개를 #105 head `a5e13a1`와 동일한 blob으로 통합하고 main에서 변경된 Markdown 24개를 보존했다. #105 Quality 및 PostgreSQL/API/Chromium 최종 성공, #104 Detection CI 성공( #105는 test-only 변경으로 별도 Detection 실행 없음). #106 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180672): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180665): success; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180549): success. 기능 main 병합·실측·팀 DB 적용은 미수행. 이전 PR은 독립 병합하지 않고 팀 합의 전까지 기록으로 보존한다. Dashboard 개선은 Frontend 담당자의 별도 작업으로 유지한다. [팀 검토 및 인수 체크리스트](docs/scenario-b-final-review.md).

- 기존 스키마 마이그레이션 검증: #104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. [검증 계약](docs/data/scenario-b-migration-validation.md).

- 기존 분석 기록 재사용: #103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. [계약](docs/data/scenario-b-verified-record-reuse.md).

- Provenance 영속화: #102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. [저장 계약](docs/data/scenario-b-provenance-persistence.md).

- 원자적 저장 후보: #101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행. [저장 계약](docs/data/scenario-b-atomic-persistence.md).

- 오프라인 분석 실행 경로: #100 head 21894d6의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) 모두 성공. [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) (a427a4e)에 검토된 JSONL → DET-001~004 → Scenario B → Attack Path/Storage Handoff 오프라인 실행 경로를 추가했다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. 기능 미병합, DB 쓰기 및 실제 Lab 실측 없음. [실행 계약](docs/correlation/scenario-b-offline-runner.md).

- 후속 통합 검증: [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) `a6c968a`의 Detection ([CI 45588490368](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490368)), Quality ([CI 45588490359](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490359)), PostgreSQL/API/Chromium ([CI 45588490315](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490315)) 모두 성공. main의 후속 변경은 문서 8개뿐임을 확인했다. PR은 Ready for review로 전환했으며 팀 승인·기능 병합은 미완료다. [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) `21894d6`에는 선택적 RAW auditd 수집 CLI 및 JSONL→DET-003 테스트를 추가했다. 신규 CI 결과 및 실제 RAW/전체 실측은 미확인이다. [개발 기록](docs/technical/2026-11-25/auditd-ingestion-cli-integration.md).

- Backend Evidence: main `dfa5688`에서 전체 Evidence 임시 Bearer Gate와 metadata-only API 구현. 담당자 로컬 126 passed / 28 skipped; 해당 head의 전체 통합 CI 미확인. [개발 기록](docs/progress/2026-11-25/backend-data-evidence-access-boundary.md).
- 최종 통합 후보: [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) (`a6c968a`). 최신 main `cc14cb1` 기준 #95/#96/#77 및 Local Event/Evidence UI, 기존 회귀 테스트를 결합했다. 기능 병합 및 전체 실측은 미완료. [통합 작업 기록](docs/technical/2026-11-25/team-scenario-b-release-candidate.md).

| 범위 | 상태 | 근거 |
| --- | --- | --- |
| 단일 Recon-Web Run | 실측 후보 1건, Event 7 / Detection 3 / Incident 0 | [11/19 기록](docs/progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) |
| Full Scenario B 분석·저장·조회·브라우저 | 합성 CI 통과, Draft 미병합 | [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) · [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459) |
| RAW auditd → DET-003 | 합성 RAW 형식 CI 통과, 독립 Draft 미병합 | [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) · [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427943112) |
| 실제 전체 Scenario B, 보안·저장 정책, 최종 병합 | 미완료 | [통합 계획](docs/release-readiness.md) |

Draft 성과 포함 전체 MVP 약 80–85%는 잠정 작업 범위 추정이며, 아래 과거 공식 스냅샷과 구분한다. 실제 공격 성공·정확도·개인 기여도 수치가 아니다. 두 Draft의 RAW→UI 전체 결합 검증도 남아 있다.

### 팀별 진행률 스냅샷 (2026-11-15, KST)

> **전체 프로젝트: 약 60% (잠정 추정)**. 아래 퍼센트는 GitHub `main`의 코드·개발 기록·테스트 근거를 살펴 5% 단위로 추정한 **각 작업 영역의 MVP 완성도**이며, 개인의 기여도·성과 평가나 테스트 통과율이 아니다. 팀 전체의 공식 합의·실환경 End-to-End 검증이 끝난 값도 아니다. 4개 담당 영역의 단순 평균은 61.25%이며, 전체 약 60% 평가는 실제 Event 조회의 브라우저 E2E 일부 검증을 반영하되 Scenario B 전체 통합·실측 평가 미완료를 고려한 값이다. 공통 통합 항목은 4인 개인 담당률에 합산하지 않는다.

| 담당 영역 | 대표 담당 (개발 기록 기준) | 진행률 (추정) | 구현·검증 근거 | 핵심 미완료 항목 |
| --- | --- | ---: | --- | --- |
| Telemetry / Lab | `kimmi` | **65%** | AWS 격리 Lab, Nginx·Suricata·auditd 기반 수집 및 BASE-001·개별 실험 기록; [Lab Guide](lab/README.md) | 단일 연속 Run의 Recon→Web→Host→Outbound Evidence 및 요청별 Ground Truth 확정 |
| Backend / Data | `somm3122` | **65%** | Parser/Normalizer, PostgreSQL Repository, FastAPI 조회 Router 구현; [Backend Module](backend/README.md) | Detection 결과의 실제 DB 저장→조회→API 통합 검증, Provenance 영속화 정책 |
| Detection / Correlation | `L_kkkxn` | **70%** | DET-001/DET-002, HTTP·Recon-Web 후보, Incident 후보, 합성/정제 Baseline 회귀 및 CI; [Detection Module](detection-correlation/README.md), [PR #44](https://github.com/psalms5110/2026-fall-semester-capstone/pull/44) | 실제 단일 Run 검증, Host/Outbound 규칙·연관 분석, 실측 정량 평가 |
| Frontend / Visualization | `nagyeong-lee` | **45%** | React/Vite 공통 UI·Mock 유지, Event 목록 API 필터/페이지의 Chromium CI E2E 통과; [Frontend Module](frontend/README.md) | 실제 Incident/Evidence 상세 API 연동 및 Timeline·Attack Path 시각화 검증 |
| **공통 통합 / End-to-End** | **팀 전체 (별도 항목)** | **30%** | 합성 Event의 임시 PostgreSQL→FastAPI→Vite→Chromium 조회/필터/페이지/오류 E2E CI 통과 ([#53](https://github.com/psalms5110/2026-fall-semester-capstone/pull/53)) | 실제 Lab 로그→Detection→Incident→Timeline/Attack Path 및 권한·배포 검증 |

담당 표기는 [Development Progress](docs/progress/README.md)의 대표 작업 기록을 기준으로 하며, 담당자 외 인원이 실험·리뷰·문서를 지원한 기여를 배제하지 않는다. 진행률은 커밋 수·코드 줄 수로 올리지 않고 검증 근거와 관련 PR을 함께 남긴다. [PostgreSQL→FastAPI 통합 #52](docs/progress/2026-11-15/team-backend-postgres-api-ci-integration.md)에 이어 [Chromium 브라우저 E2E #53](docs/progress/2026-11-15/team-browser-e2e-postgres-api.md)에서 합성 Event 조회 경로가 실제로 연결된 것을 확인해 전체 55→60%, Frontend 40→45%, 공통 E2E 20→30%로 잠정 조정했다. 이는 단일 Event 목록에 관한 개발·CI 성과이지 실제 Lab Scenario B의 전체 공격 흐름 성공률이나 개인 기여도 평가가 아니다. Detection·Backend·Lab의 개별 진척률은 변경하지 않는다.

#### README 갱신 규칙 (의미 있는 작업 단위마다)

1. **작업 시작:** 먼저 최신 `main`, 작업 영역, 선행 PR/이슈와 검증 상태를 확인한다. README의 '진행 중/다음 작업'에 해당 작업의 목표·담당 영역·완료 조건을 반영한다. 아직 수행하지 않은 기능은 완료로 표기하지 않는다.
2. **작업 완료:** 코드·문서·테스트 결과와 PR/개발 기록을 확인해 '완료/진행 중' 상태, 영역별 잠정 퍼센트 및 README 기준일을 갱신한다. 결과가 통과하지 않았거나 실측 근거가 없으면 퍼센트를 억지로 높이지 않는다.
3. **병합·협업:** README 변경도 가능한 한 해당 기능 PR에 포함하고, `main`에 병합된 결과를 기준으로 수치를 갱신한다. 다른 담당 영역의 수치는 관련 담당자의 기록과 리뷰를 확인한 후 수정한다. **계획·구현·합성 테스트·실측 검증·완전 통합을 분리**해 기재한다.

### Verified / Completed (기존 개발 기록)

> 아래는 작성 당시의 검증 범위를 보존한 이력이다. 이후 검증은 위 최신 요약 및 Development Progress를 따른다.

- [x] 프로젝트 목표, MVP 범위 및 4개 역할 영역 정리
- [x] AWS EC2, Docker 기반 DVWA·MariaDB, Nginx 구성
- [x] Tailscale 기반 팀 접근 및 SSH Public Key 접속 검증
- [x] Suricata·auditd 기본 동작과 서버 재부팅 후 서비스 복구 검증
- [x] Nginx와 Suricata에서 동일 HTTP 요청의 대응 기록 확인
- [x] BASE-001: 정상 HTTP 요청 9건에 대한 Nginx·Suricata 샘플, 익명화 데이터 및 Ground Truth 확보
- [x] Kali 개별 실험: NOISE-001, RECON-001, WEB-001, WEB-002, OUTBOUND-001 수행 및 확인된 로그 관측 기록 작성
- [x] Common Event·Detection Result·Incident·API 계약 v0.1 검토 초안과 예제·구조 검증 스크립트 추가
- [x] React + Vite 프런트엔드 초기 프로젝트 구성
- [x] 실습 결과 및 후속 작업 인계를 위한 Development Log 정리
- [x] Backend: Nginx·Suricata Parser / Common Event v0.1.0 정규화·파일 Ingestion CLI 구현
- [x] Backend: PostgreSQL Event, Detection, Incident, Attack Path Repository 구현 (담당 영역 통합 테스트 결과는 개발 기록 참조)
- [x] Backend: FastAPI Read-only 조회 API Router 구현 (전체 화면과의 실제 연동 검증은 별도)
- [x] Detection: DET-001 Suricata TCP Recon 후보 및 HTTP-only/Recon-Web Incident 후보 재구성 코드 구현 (합성 회귀 기반, 실제 단일 Run 미검증)
- [x] Detection: DET-002(DVWA SQLi GET `id` 인용부호) 및 Nginx·Suricata Correlation 후보 기능 구현 (PR #23)
- [x] WEB-001 비공개 정제본 6개 Event → Detection 2건 → `inferred` Correlation 후보 1건 검증 (정식 Ground Truth는 미확정)
- [x] auditd 최소 감사 규칙 적용 및 호스트 명령 실행 이벤트 관측 (2026-11-02 Lab 기록 범위)
- [x] Detection: 실제 정제 BASE-001 정상 로그 + 합성 HTTP 요청 기반 Parser→Detection→Correlation→Incident 후보 오프라인 회귀 테스트 및 PR CI 통과 ([PR #44](https://github.com/psalms5110/2026-fall-semester-capstone/pull/44))
- [x] Detection: 단일 Run Manifest의 Event 누락·Raw Ref·시간·탐지의 Run 경계를 검사하는 오프라인 Preflight 기능 및 합성 테스트 17건 통과 ([PR #46](https://github.com/psalms5110/2026-fall-semester-capstone/pull/46), [개발 기록](docs/progress/2026-11-15/detection-run-evidence-preflight.md); 실제 Run 인증은 별도)
- [x] Frontend·Backend: Severity 5단계(critical·informational 포함) 표시 수정, Frontend unit 4건·빌드·린트 및 Backend API·Ingestion 33건 자동 테스트 통과 ([PR #47](https://github.com/psalms5110/2026-fall-semester-capstone/pull/47), [검증 기록](docs/progress/2026-11-15/team-frontend-backend-qa.md); DB/React 실제 통합 미검증)
- [x] Frontend: 직렬화 JSON Raw Evidence·HTTP URL·Detection/Source 상세값의 표시 마스킹 보강, 신규 Unit 5건 포함 Frontend 9건·Backend API 33건 CI 통과 ([PR #48](https://github.com/psalms5110/2026-fall-semester-capstone/pull/48), [기록](docs/progress/2026-11-15/team-frontend-evidence-masking.md); 서버 측 민감정보 정제 필수)
- [x] 팀 통합 / Frontend: 기존 Mock 대시보드를 보존한 채 Recent Events 표만 선택적으로 로컬 FastAPI에 연결하는 Preview, 필드 제한/오류/빈목록 검사 구현; Frontend 18건·Backend API 33건 CI 통과 ([PR #49](https://github.com/psalms5110/2026-fall-semester-capstone/pull/49), [기록](docs/progress/2026-11-15/team-frontend-events-api-preview.md); 실제 DB·브라우저 E2E 미검증)
- [x] 팀 통합 / Frontend: 기존 EventFilter의 Apply/Reset과 Previous/Next 페이지 탐색을 선택적 Local Events API Preview에 연결, 필터·offset 보존 및 이전 응답 오표시 방지; Frontend 단위 24건·Backend 관련 33건 CI 통과 ([PR #50](https://github.com/psalms5110/2026-fall-semester-capstone/pull/50), [기록](docs/progress/2026-11-15/team-frontend-events-api-filter-pagination.md); 실제 DB/브라우저 E2E 미검증)
- [x] 팀 통합 / Backend·Frontend: GitHub Actions 임시 PostgreSQL에서 합성 Event 5건을 기존 Repository로 저장하고 FastAPI 조회·필터·페이지·Evidence 마스킹 경로를 6건 통합 테스트로 검증 ([PR #52](https://github.com/psalms5110/2026-fall-semester-capstone/pull/52), [개발 기록](docs/progress/2026-11-15/team-backend-postgres-api-ci-integration.md); 실제 React 브라우저/운영 DB/Scenario B는 별도)
- [x] 팀 통합 / Frontend·Backend: 일회용 PostgreSQL의 합성 Event 25건을 실제 Uvicorn→Vite→Chromium에서 조회, 기존 필터 Apply/Reset·Previous/Next·0건·503/Retry·Mock/API 분리를 E2E 검증 ([PR #53](https://github.com/psalms5110/2026-fall-semester-capstone/pull/53), [개발 기록](docs/progress/2026-11-15/team-browser-e2e-postgres-api.md); 프로덕션/Scenario B·인증은 미검증)

- [x] WEB-001 원본 증거 확인: AWS에서 보존한 Nginx/Suricata Archive 각 1개에 대해 `cmp`/SHA-256을 확보하고, Manifest의 원본 레코드 6건 및 Kali 정제본 6건의 UTC·HTTP 요청 일치를 실측 확인. 11월 4일 Event의 기존 `line:N` 형식도 확인 ([개발 기록](docs/progress/2026-11-16/web001-raw-origin-audit.md), [검증 절차](docs/evidence/WEB-001-source-recovery.md); 실제 API 연결과 보존 이력의 완전성은 별도 검증)

### Next / In Progress (기존 작업 목록)

> 아래 체크리스트는 기존 기록이다. 최신 후속 작업과 인수 조건은 [Integration & Release Readiness](docs/release-readiness.md), [실측 평가 및 Demo](docs/evaluation-and-demo-plan.md)를 기준으로 검토한다.

- [x] WEB-001 실측 Evidence 참조 통합 검증: 보존 Archive 2개·Manifest·정제본·Common Event 6건의 SHA-256 고정값 기반 비공개 Bridge `OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED` 통과, 격리된 PostgreSQL 16에 Event 6건 저장·Repository 재조회 6/6 통과, 로컬 FastAPI `GET /events/{event_id}/evidence` 참조 검증 `LOCAL_API_REFERENCES_MATCH` 6/6 통과 (2026-11-16 실습 터미널 결과; [기술 보고서](docs/evidence/WEB-001-source-recovery.md), [개발 기록](docs/progress/2026-11-16/web001-raw-origin-audit.md); Archive 직접 조회·Detection/Correlation DB 연동·UI E2E는 별도)
- [ ] 팀 통합 / Frontend·Backend: 브라우저에서 실제 API 기반 Incident·Detection·Evidence 상세 연결과 Error/권한 처리 검증 (Event 목록 경로는 합성 CI 통과)
- [ ] 팀 통합 / Frontend·Backend: 실제 Evidence API 응답의 `redacted_raw_event`와 UI 표시 계약 연결·검증 (현재 Mock 사용, 서버측 정제·권한 통제 우선)
- [ ] 팀 통합: Frontend Mock→FastAPI 실제 데이터 연결 및 API 결측·오류·권한 처리를 포함한 E2E 회귀 검증 (현재 Mock UI 유지, 기존 팀원 브랜치 보존)
- [ ] Detection / Lab: 실제로 검토된 단일 연속 Run의 비공개 Event·Detection·Manifest 인계 후 Preflight 재생 및 Ground Truth·Host/Outbound 연계 검증 (기존 별개 실험 결합 금지)
- [ ] Schema/API 계약 v0.1 팀 리뷰 및 확정
- [ ] 개별 실험의 원본 보존, 익명화 샘플과 요청별 Ground Truth 보강
- [ ] Dockerized DVWA 공격 행위와 호스트 auditd 이벤트의 실제 연결 근거 검증
- [ ] 연속된 Scenario B 재현 및 각 단계의 Evidence 확보
- [ ] auditd 및 나머지 Host Telemetry의 Parser / Normalizer 확장·검증
- [ ] Detection/Correlation 실제 결과의 PostgreSQL 저장 및 API 경유 통합 검증 (저장소 클래스 구현과 별도)
- [ ] DET-002의 정상·잡음/다중 요청 평가 및 다단계 Correlation·Incident 생성 기능 확장
- [ ] FastAPI 조회 API와 React 화면 연동
- [ ] Incident Timeline / Attack Path / Evidence 역추적 구현
- [ ] End-to-End 테스트 및 정량 평가

체크된 항목은 해당 작업·검증 범위의 완료를 뜻하며, 플랫폼 전체 기능이 구현됐다는 뜻은 아니다.

## Validated Data & Experiments

| 실험 | 확인된 내용 | 제한 사항 |
| --- | --- | --- |
| BASE-001 (10/14) | 정상 HTTP 요청 9건의 Nginx·Suricata 대응 기록, 익명화 샘플·Ground Truth 확보 | 소규모 정상 데이터; 탐지·Incident 테스트 아님 |
| NOISE-001 (10/24 UTC) | 반복 정상 GET 10건과 대응하는 Nginx·Suricata HTTP 기록 확인 | Suricata Alert도 관측됐으나 공격 성공·확정 오탐으로 단정하지 않음 |
| RECON-001 (10/24 UTC) | 실습 서버의 제한된 4개 TCP 포트 확인 및 Suricata Flow 4건 관측 | 해당 실험 필터에서 별도 Alert 미관측 |
| WEB-001 (10/24 UTC) | SQL Injection 시험 입력과 SQL 구문 오류 화면, HTTP 기록 확인 | 데이터 유출이나 침해 성공은 미검증 |
| WEB-002 (10/24 UTC) | Command Injection 시험 후 웹 앱 권한의 명령 실행 결과 확인 | POST Body 및 auditd Host Evidence 미검증 |
| OUTBOUND-001 (10/24 UTC) | DVWA 애플리케이션발 통제된 HTTP 요청 및 수신·Network Evidence 확인 | 기밀정보 유출이 아니라 연결 검증 실험 |

10월 24일(UTC)의 개별 실험 결과는 10월 25일(KST) 작업일지에 정리했다. 추가로 NOISE-001 생성 스크립트와 초기 Ground Truth 파일이 저장소에 포함되어 있으나, 그것만으로 전체 Noise Dataset 검증이 완료된 것으로 간주하지 않는다.

2026-11-04에는 WEB-001 정제 후보 데이터셋을 Backend Ingestion CLI와 Detection/Correlation MVP에 입력해 **Nginx 3건 + Suricata 3건 → Detection 2건 → Correlation 후보 1건**을 확인했다. 두 Detection은 동일한 요청의 복수 관측에 관한 결과이며, 최종 Ground Truth·공격 성공·전체 Incident 생성 검증이 아니다. [실측 검증 기록](docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md)을 참고한다.

- [BASE-001 Dataset](lab/scenarios/baseline/README.md)
- [Kali Scenario Validation](lab/scenarios/kali-validation-2026-10-25/README.md)
- [Development Progress](docs/progress/README.md)
- [Kali Experiment Handoff / Remaining Work](docs/progress/2026-10-25/telemetry-lab-kali-handoff.md)

## Tech Stack

| 구분 | 현재 구성 / 개발 예정 기술 |
| --- | --- |
| Language | Python, JavaScript |
| Lab / Infrastructure | AWS EC2, Ubuntu, Docker, Docker Compose, Tailscale |
| Web / Network Telemetry | Nginx, Suricata, Linux auditd |
| Backend / Data | Python Parser·Normalizer·Ingestion CLI, SQLAlchemy Core Repository 및 FastAPI Read-only API 구현 / 실제 통합 연동은 미완료 |
| Database | PostgreSQL, JSONB 기반 Repository 구현 (실제 전체 서비스 연동은 미완료) |
| Frontend | React + Vite 공통 UI·Mock Dashboard 구현, Recent Events의 선택적 로컬 API Preview 및 계약 테스트 (실 DB/실 브라우저 통합 미검증) |
| Visualization *(예정)* | Chart.js, Cytoscape.js 등 후보 검토 |
| Collaboration | Git, GitHub, Branch / Pull Request |

사용 기술과 도입 예정 기술은 구분한다. Parser·Repository·FastAPI 조회 Router·초기 탐지/상관분석 및 Incident 후보 코드는 구현됐지만, 실제 단일 Run의 Scenario B 전체 Incident 재구성이나 PostgreSQL 저장→API→React 화면의 End-to-End 완료를 뜻하지 않는다.

## Repository Structure

```text
.
├── backend/                    # Nginx·Suricata Parser/Normalizer, Ingestion CLI, DB Repository, FastAPI 조회 API
├── detection-correlation/      # DET-001/002·Correlation·Incident 후보 구현; 전체 시나리오는 후속
├── frontend/                   # React + Vite 기반 Frontend
├── lab/
│   ├── scenarios/              # Baseline, Noise, Kali 시나리오 및 실험 기록
│   ├── samples/                # 익명화된 테스트용 로그 샘플
│   └── README.md
├── docs/
│   ├── infrastructure/         # AWS Lab 및 팀 접근 검증
│   ├── roles/                  # 영역별 개발 가이드
│   ├── specs/                  # 공통 Schema / API 계약 v0.1 초안
│   ├── progress/               # 날짜별 개발 일지와 검증 이력
│   ├── submissions/            # 제출 관련 문서
│   ├── project-overview.md
│   ├── project-scope.md
│   ├── team-roles.md
│   └── git-github-guide.md
└── README.md
```

상위 디렉터리는 역할별 작업 영역을 나타내며, 일부 영역은 아직 구현 초기 단계다. 세부 구조는 구현에 따라 변경될 수 있다.

## Collaboration & Contracts

프로젝트는 Telemetry / Lab, Backend / Data, Detection / Correlation, Frontend / Visualization 네 영역으로 분담한다. 팀 전체가 Common Event Schema, API 응답 형식, Incident와 Evidence의 참조 관계를 함께 검토한다.

```text
Task Branch → Commit → Pull Request / Review → main
```

공유 데이터 계약은 현재 v0.1.0 리뷰 초안이다. 실측 로그에서 확보하지 못한 값은 임의로 채우지 않고 `null` 또는 미관측 상태로 처리한다. JSON Schema의 구조 검증 성공은 실제 시스템 통합 검증과 구별한다.

## Validation Plan

최종 MVP는 실제 시나리오 및 Ground Truth를 사용하여 다음 기준으로 평가한다.

- Parsing: 원본 로그에서 필수 Field를 올바르게 추출하고 소스별 정보 및 증거 참조를 보존하는가?
- Detection: Precision, Recall, F1-score, False Positive / False Negative는 어떠한가?
- Correlation: 관련 이벤트가 같은 Incident로 연결되고 무관한 이벤트는 잘못 포함되지 않는가?
- Evidence: Timeline·Graph의 각 결과를 관측 데이터와 연관 분석 근거로 역추적할 수 있는가?
- Integration: 로그 입력부터 조회 API·화면까지 End-to-End로 재현 가능한가?

정량 결과와 성공·실패 항목은 실제 테스트 이후 기록한다.

## Technical Document Baseline (2026-11-25)

기능 Draft에만 보존되었던 상세 설계·검증·평가·초기 Lab 문서를 main에서 열람할 수 있도록 통합한다. 각 원본 PR과 SHA, 검증 상태, 후속 변경을 문서 상단에 명시한다. 문서 공개와 기능 코드 병합은 서로 다른 작업이다. 새로 반영한 설계안은 [Technical Document Index](docs/technical-document-index.md)에서 확인한다. 현재 main에서 실행 가능한 명령은 모듈별 기존 실행 안내를 따르고, Draft 기능의 실행 예시는 해당 PR에서만 검토한다.

## Documentation

- [Project Status & Verification Baseline (2026-11-25)](docs/project-status-2026-11-25.md) — main / Draft / 실측 검증 구분, 최신 CI
- [Integration & Release Readiness](docs/release-readiness.md) — PR 의존 관계, 통합·병합·제출 조건
- [Evaluation & Demo Plan](docs/evaluation-and-demo-plan.md) — Ground Truth, 평가 단위, 결과 양식, 시연 계획
- [Project Overview](docs/project-overview.md) — 프로젝트 목표, 구조, 검증 방식 및 설계 배경
- [Project Scope](docs/project-scope.md) — MVP 범위와 제외·확장 항목
- [Team Roles](docs/team-roles.md) — 영역별 책임과 협업 관계
- [Backend Module](backend/README.md) / [Detection Module](detection-correlation/README.md) / [Lab Guide](lab/README.md) — 구현·실험 자료 및 실행 위치
- [Data & API Contracts v0.1](docs/specs/README.md) — Common Event, Detection, Incident, API 초안과 예시
- [Development Progress](docs/progress/README.md) — 실제 실행·검증 및 미완료 이력
- [Telemetry / Lab Guide](docs/roles/telemetry-lab-guide.md)
- [Backend / Data Guide](docs/roles/backend-data-guide.md)
- [Detection / Correlation Guide](docs/roles/detection-correlation-guide.md)
- [Frontend / Visualization Guide](docs/roles/frontend-visualization-guide.md)
- [v0.7 후속 통합 개발 지침서](docs/roles/v07-followup/README.md) — 담당자별 후속 Phase, 통합 Gate 및 최종 검증 기준
- [AWS Lab Server Validation](docs/infrastructure/aws-lab-server-validation.md)
- [Team Access Guide](docs/infrastructure/team-access-guide.md)
- [Git / GitHub Guide](docs/git-github-guide.md)

## Security Notes

모든 공격성 테스트는 팀이 소유·관리하고 명시적으로 허가받은 격리 Lab에서만 수행한다. DVWA를 포함한 취약 실습 서비스와 Evidence API를 외부 인터넷에 직접 공개하지 않는다.

비밀번호, SSH Private Key, AWS Credentials, Tailscale Key, Token, `.env`, 실제 Session ID / Cookie, 민감정보가 포함된 원본 로그는 저장소에 커밋하지 않는다. Git으로 공유할 로그는 필요한 범위로 제한하고 IP·세션·인증 정보를 익명화·검토한다.

## Future Improvements

MVP 완료 이후 MITRE ATT&CK Mapping, 추가 공격 시나리오, 탐지 규칙 관리, 보고서 생성, Elasticsearch / OpenSearch, LLM 기반 분석 보조를 선택적으로 검토한다. 이러한 기능은 현재 필수 구현 범위가 아니다.

---


Project Goal: 서로 다른 로그에서 관측한 Evidence를 설명 가능한 Detection과 Correlation으로 연결하고, 하나의 Incident를 Timeline 및 Reconstructed Attack Path로 검증 가능하게 표현한다.


### 2026-11-25 — 원자적 저장 회귀 수정

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

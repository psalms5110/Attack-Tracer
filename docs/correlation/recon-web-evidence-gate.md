# Phase 5~6 — Recon → Web Correlation 검증 게이트 (초기 구현)

## 1. 목적과 상태

`detection_engine/recon_web.py`는 DET-001(Network Recon)과 DET-002(Web 의심 요청) 결과를 **연관 후보**로 연결하기 위한 최소 조건을 검사한다. 기존 `correlate_det002()`의 Nginx↔Suricata 동일 요청 대응과는 별도 단계이다.

- 상태 (2026-11-19 갱신): **초기 구현 및 합성 테스트 완료; 새로운 단일 RECON-WEB Lab Run에 대한 실측 연관 후보 1건 검증 완료**. 과거의 별개 RECON-001·WEB-001을 결합한 것은 아니며, Incident/DB/API/UI 통합과 전체 Scenario B는 미검증이다.
- 출력: `relation_type=candidate_recon_precedes_web`, `evidence_kind=inferred`, 참조한 Event/Detection ID, 설명 가능한 매칭 기준 및 한계.
- 미구현: Incident 생성·업데이트, Backend 저장/조회, Attack Path, Host/Outbound 연결, 사용자 접근 제어, 파일 기반 실행 CLI.
- 기본 연결 시간창: 이전 Recon의 마지막 **Flow 관측 timestamp**부터 Web HTTP 관측 timestamp까지 1,800초(30분). 이것은 임시 검토 기준일 뿐 공격 인과관계나 실제 포트 스캔 종료 시각을 증명하지 않는다.

## 2. 연결을 허용하는 조건

단일 Source IP나 단순 시간 근접만으로는 절대 연결하지 않는다. 다음 모두 필요하다.

1. 실제 Lab 담당자가 검토한 **동일 실험 실행 범위(verified run)**에 해당 Event가 포함되어야 한다. `raw_ref.source_id`가 같다는 사실만으로 동일 Run이라고 보지 않는다.
2. 해당 Run의 익명화/네트워크 식별자 매핑 및 센서 시계 정합성을 외부 증거로 검토했음을 명시해야 한다. 입력된 True 플래그는 검토자의 **주장**이지 암호학적 증명이 아니다.
3. DET-001의 Suricata `network/flow` 4건 이상이 실제 존재하는 Event를 참조하며, TCP, 서로 다른 `flow_id`, 고유 목적지 포트, 동일 출발지·목적지·수집 구획 및 시간창 조건을 만족해야 한다.
4. DET-002는 Suricata `web/http_request` Event 1건을 참조해야 한다. Nginx 단독 Event는 목적지 IP가 관측되지 않을 수 있으므로 여기서는 사용하지 않는다.
5. Recon과 Web의 출발지·목적지 IP가 검증된 표기/매핑에서 일치해야 하고, Web Event가 마지막 Recon Flow timestamp 이후 지정한 관측 시간창에 존재해야 한다.
6. Recon 후보 1건과 Web 후보 1건이 유일하게 대응해야 한다. 하나의 Recon에 여러 Web 후보가 붙거나 반대의 경우, 임의 선택하지 않는다.

7. 전달된 Detection의 `rule_id`, 필드 및 Event 참조를 신뢰하는 대신 **현재 구현된 `detect_det001()`·`detect_det002()`를 재실행**하여 Detection ID, 원래 규칙의 `matched_fields`, Severity 및 Event ID가 일치하는지 확인한다. 변조된 탐지 결과나 의심 지표가 사라진 HTTP 요청은 연결하지 않는다.
8. 실제 DET-002는 Nginx와 Suricata 양쪽에서 생성될 수 있으나 Recon→Web 연결에는 목적지 IP가 확인되는 **Suricata DET-002만 사용**한다. 정상적인 Nginx DET-002가 함께 들어와도 전체 처리를 실패시키지 않는다. 검증된 Run에 속하지 않은 Detection은 연결 후보에서 제외한다.

위 조건이 모두 충족되어도 **서로 독립적으로 관측된 사건의 인과관계는 확정되지 않는다.**

## 3. Verified Run 입력 (테스트용 예시)

`verified_run`은 외부에서 검토한 증거를 참조하는 입력 인터페이스이며 Common Event / Detection / Incident 공식 스키마 변경이 아니다.

```json
{
  "schema_version": "0.1.0",
  "run_id": "SYNTHETIC-SINGLE-RUN",
  "verification_ref": "PRIVATE-REVIEW-REFERENCE",
  "event_ids": ["evt_recon_1", "evt_recon_2", "evt_recon_3", "evt_recon_4", "evt_web_1"],
  "identity_mapping_checked": true,
  "clock_alignment_checked": true
}
```

위 값은 **합성 테스트 설명용**이며 실제 Lab 담당자의 검증 결과가 아니다. 실제 값 작성 전에는 적어도 다음을 비공개 증거로 검토해야 한다.

- Flow·HTTP Event 원본의 파일 식별, 레코드 위치와 불변 해시/보존본
- 하나의 실행 절차 및 Run ID에 모든 Event가 속한다는 근거
- 익명화 전후의 src/dst IP 의미와 Suricata 인터페이스 위치
- Flow timestamp와 실제 시작·종료 시각의 관계, 로그 시계 정합성
- 관련 Event ID 및 Detection ID의 정합성, 정상/잡음 이벤트의 혼입 여부

이 코드는 외부 검토 자체를 자동으로 대체하지 않는다. `verified_run=None`이면 **항상 빈 후보 목록 `[]`**을 반환한다. 보안 민감 원본·개인키·세션 ID·전체 검증 자료는 Git에 올리지 않는다.

## 4. 실행·테스트

프로젝트 루트에서:

```bash
python3 -m unittest discover -s detection-correlation/tests -p 'test_recon_web.py' -v
```

함수 사용:

```python
from detection_engine.recon_web import correlate_recon_web

candidates = correlate_recon_web(
    events=normalized_events,
    detections=detection_results,
    verified_run=reviewed_run_manifest,
)
```

`normalized_events`, `detection_results`, `reviewed_run_manifest`는 호출자가 준비하고 검증해야 하는 데이터이며 실제 파일 제공·DB 연동을 뜻하지 않는다.

## 5. 분리 실험과의 관계

2026-10-24에 수행된 RECON-001(17:29 UTC 전후)과 WEB-001(17:47 UTC 전후)은 **서로 다른 실험**이다. 시간 간격이 기본 30분 이내여도 동일한 검증된 Run에 속한다고 주장할 수 없으므로 **현재 두 실험을 연결하는 Manifest를 생성하거나 검증된 것으로 표시하지 않는다.**

2026-11-11의 Scenario B 트래픽 기록 생성 스크립트와 Host 상관 리포트만으로 실제 원본 EVE/auditd 간 인과관계를 확정하지 않는다.

## 6. 다음 작업

- Lab: 단일 재현 실행에서 안전하게 보존된 Flow·HTTP·Host·Outbound 원본과 요청별 Ground Truth를 제공하고 Run 소속과 식별자 매핑을 검증
- Detection: 검증된 Manifest를 사용해 실제 DET-001/DET-002 결과로 후보를 재생하고, 정상·잡음·동시 사용자·중복 HTTP에 대한 오탐을 평가
- Backend: 후보 원본의 `evidence_kind`, `matching_criteria`, `limitations`을 어떻게 구조적으로 보존할지 검토. Incident `correlation_reasons` v0.1.0에는 현재 세 필드만 허용됨
- 이후 Phase 7: 검증된 단일 Run에서만 Incident 재구성을 확대. 합성 테스트 통과를 Scenario B 성공으로 간주하지 않음


## 7. 2026-11-19 — 실제 단일 RECON-WEB Run 검증 갱신

2026-11-18 UTC에 팀이 통제하는 AWS DVWA와 Kali에서 새로운 `RECON-WEB-20261118T092900Z` 단일 Run을 수행한 뒤, 2026-11-19 KST에 검토 결과를 문서화했다. 별개 `RECON-001`과 `WEB-001`의 관측 기록은 재사용하거나 혼합하지 않았다.

| 검증 입력 및 결과 | 실측 관측 |
| --- | --- |
| AWS Nginx·Suricata 원본 스냅샷 | 두 소스 해시 및 파일 기준점 이후 원본 보존 검증 |
| Suricata Recon TCP Flow | Run의 클라이언트·서버 및 스캔 시각에 부합하는 5건; DET-001 근거 4개 고유 목적지 포트 |
| Web HTTP | 동일 Run 마커의 Nginx 1건 + Suricata HTTP 1건 |
| Source Binding | 원본 위치·Record SHA-256·정제 행 연결 7/7 PASS |
| Common Event / Detection | Event 7/7 재생성, DET-001 1건·DET-002 2건, Detection 3/3 재생성 |
| 시간 검토 | Web 양 센서 관측 시각 0.859초 차이; 마지막 DET-001 근거 Flow → Suricata Web HTTP 53.999초 |
| Run 범위 검토 | 실험 담당자 `APPROVE`, `lab_operator_review`; 제3자 감사 아님 |
| Preflight | `structural_preflight_only` PASS |
| `correlate_recon_web()` | `relation_type=candidate_recon_precedes_web`, `evidence_kind=inferred` 후보 **1건** |
| Incident 생성 및 Backend 저장/조회 | **이번 Run에서는 수행하지 않음** |

실제 DET-002는 센서별 2건이지만 Recon-Web 연결에는 목적지 IP를 갖는 **Suricata Web Detection 1건만 사용**한다. 이 관계 후보는 단일 Run 내 연속 관측의 증거이지, SQLi 성공·인과관계·침해사고 확정이 아니다.

상세 절차·데이터 보존 경로의 비공개 범위·실행 중 장애와 한계·최종 터미널 출력은 [2026-11-19 실측 개발 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md]()에 정리했다. 기존 `verified_run` 플래그는 외부 신뢰 입력이라는 설계 원칙을 그대로 유지한다.

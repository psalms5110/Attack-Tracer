# Development Log — 2026-11-18 RECON-001 실측 증거 및 DET-001 재현 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-18 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | RECON-001 원본 증거 연결, Common Event 정규화 및 DET-001 실측 탐지 결과 보존·재현 검증 |
| Status | Completed (RECON-001 단독 검증 범위; Recon → Web 통합 미완료) |
| Related Issue | N/A |
| Related PR / Commit | [PR #67](https://github.com/psalms5110/2026-fall-semester-capstone/pull/67) |

## 2. Objective

기존 DET-001 합성 단위 테스트 이후, 실제 격리 Lab의 **별도 RECON-001** Suricata TCP Flow가 원본에서 정제본·Common Event·Detection Result까지 추적 가능한지 검증한다. 실측 결과를 Kali 비공개 디렉터리에 보존하고 재읽기 및 재탐지 결과가 일치하는지도 확인한다. 다른 실험인 WEB-001과 임의로 연결하지 않는다.

## 3. Work Performed

1. AWS에 보존된 Suricata 압축 Archive를 이용해 2026-10-24 UTC의 RECON-001 Flow 여섯 건을 선별하고, 출발지·목적지 IP를 문서화용 예약 주소로 대체한 별도 JSONL과 원본-정제본 Source Binding CSV를 생성했다. 원본 Archive 자체는 변경하지 않았다.
2. 정제 JSONL 및 Binding CSV를 AWS에서 Kali로 전송하여 두 파일의 원격·로컬 SHA-256 일치를 확인했다. Kali의 원본 Archive 역시 사전에 기록된 Archive SHA-256 기준값과 일치하는지 확인했다.
3. Source Binding 여섯 건의 필수 컬럼, 누락, Locator와 시각 일관성을 확인했다. 원본 Archive의 지정 행을 읽어, AWS 추출 때와 같은 개행 제거 방식으로 각 원본 Record의 SHA-256을 재계산하고 시각·TCP Flow 유형을 대조했다.
4. Backend의 [Suricata Ingestion](../../../backend/app/ingestion/pipeline.py)을 사용해 여섯 레코드를 Common Event v0.1.0으로 정규화했다. 고정 `source_id`는 보존 Archive의 해시 접두부 및 RECON-001 식별자를 기반으로 구성했다. Event ID는 기존 [결정적 생성 규칙](../../../backend/app/ingestion/event_identity.py)인 `source_id + line:N`을 따르고, `raw_ref.record_locator`는 정제 JSONL의 `파일명#L번호`를 가리킨다.
5. [DET-001 엔진](../../../detection-correlation/detection_engine/recon.py)을 기본값 4개 고유 목적지 포트/60초로 실행했다. Common Event 6건 중 고유 포트·Flow ID 조건을 만족하는 4건을 사용한 후보 1건을 생성했다.
6. 결과 Common Event JSONL, DET-001 Detection Result JSONL, 두 파일의 SHA-256 목록을 Kali 비공개 `capstone-private/recon-001/results/`에 저장했다. 기존 결과 파일 덮어쓰기를 금지했으며, 저장 후 파일 재읽기·해시·ID·참조·탐지 재현을 검사했다.

원본 압축파일, 원본/정제 매핑 CSV, 실측 Common Event·Detection JSONL, 개별 Event/Detection ID, 실제 네트워크 식별자는 GitHub에 올리지 않았다.

## 4. Verification & Results

아래는 사용자가 AWS/Kali에서 실행하고 공유한 **실측 터미널 출력**에 근거한다. GitHub CI에서 비공개 실측 로그를 재처리한 결과는 아니다.

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 원본 Archive·전송 무결성 | 원본 Archive 해시, AWS/Kali 정제 JSONL·Binding CSV 전송 해시 대조 | PASS |
| Source Binding 구조·일관성 | 필수 6개 컬럼, 정제 레코드 6건, Locator·UTC 시각·SHA-256 형식 | 6/6 PASS; 누락 0 |
| 원본 Record Evidence | Archive 지정 행의 SHA-256·UTC 시각·TCP Flow·정제 Locator 대조 | 6/6 PASS (사용자 실행 결과) |
| Suricata 정규화 | Backend `ingest_suricata_file()` | Common Event 6건, 오류 0 |
| DET-001 탐지 | `detect_det001(min_ports=4, window_seconds=60)` | 후보 1건, Event 참조 4건, 고유 포트 4개 |
| 관측 시간창 | 후보를 구성한 4포트 Flow 간 타임스탬프 | 5.007054초 (기본 60초 이내) |
| 전체 Flow 시간 폭 | TCP Flow 6건의 최초~최후 관측 시각 | 494.102789초 |
| 결과 영속 보존 | 비공개 JSONL 2개 + SHA-256 목록 1개 생성 | Preservation PASS |
| 결과 재읽기 및 결정성 | 파일 SHA-256, Event ID·`raw_ref`, Detection Event 참조·DET-001 재실행 비교 | Final Result PASS |
| PostgreSQL / FastAPI / React | 이번 RECON-001 결과에 대한 실제 DB·API·UI 실행 | Not Tested |
| Recon → Web 단일 Run | 실측 동일 Run의 정체성·시계·매핑 및 연관분석 | Not Tested |
| 정상/잡음 기반 탐지 성능 | Precision, Recall, F1 및 임계값 평가 | Not Tested |

검증 당시 Detection은 `rule_id=DET-001`, `assessment=suspicious_activity`, `severity=low`였다. 재실행 시점에 달라지는 `detected_at`은 결정성 비교에서 제외하고 나머지 Detection 필드의 일치를 확인했다.

## 5. Deliverables

- **Kali 비공개 보존:** `capstone-private/recon-001/archive/`의 압축 Archive, `processed/`의 정제 Flow·Source Binding, `results/`의 Common Event JSONL·Detection JSONL·SHA-256 목록. Git 추적 대상 아님.
- **사용 코드:** [Backend Ingestion](../../../backend/app/ingestion/pipeline.py), [Event ID 생성기](../../../backend/app/ingestion/event_identity.py), [DET-001 엔진](../../../detection-correlation/detection_engine/recon.py). 이번 문서 작업에서 코드 자체는 변경하지 않았다.
- **개발 기록:** 본 문서와 [DET-001 규칙 문서](../../detection/recon-det001.md)의 실측 상태 보강.

## 6. Issues & Limitations

- 처음에는 Kali에서 Archive 경로가 발견되지 않아 AWS 보존본의 존재를 재확인했다. 이후 Kali 지정 경로의 파일에 대해 기존 Archive 해시 기준값과의 일치를 확인했다. 파일의 존재 여부만으로 무결성을 추정하지 않았다.
- `raw_ref.record_locator`는 **정제 JSONL**의 행 위치다. 원본 gzip Archive의 행 위치·원본 Record SHA-256은 별도 **비공개 Source Binding CSV**에 있다. DB/API의 `raw_ref`만으로 원본 Archive를 직접 조회할 수 있다고 주장하지 않는다.
- Archive의 SHA-256 일치는 확보된 기준 해시와 파일 바이트의 일치를 의미한다. 최초 수집 시점의 독립적인 전체 보관 연쇄 또는 Lab 실험의 공격 성공을 소급 인증하지 않는다.
- IP의 정제용 대체, 단일 `source_id`·출발지/목적지 일치 및 Flow 시각 근접성만으로 서로 다른 Run의 동일 공격 주체를 입증하지 않는다. Suricata Flow 타임스탬프는 포트 탐색 패킷의 최초 발생 시각과 다를 수 있다.
- 4포트/60초는 이 RECON-001 사례에서 후보를 재현한 설정이지, 정상 트래픽과 비교한 최적 탐지 임계값이 아니다. `suspicious_activity`는 악성 스캔·침해 성공 확정이 아니다.
- 이번 결과는 별도 WEB-001의 Detection·Incident·React 검증과 결합하지 않았다. RECON-001 자체의 PostgreSQL 저장·API·브라우저 통합도 검증하지 않았다.

## 7. Next Steps & Dependencies

1. 필요하면 분리된 RECON-001 결과를 격리 PostgreSQL·FastAPI에서 조회하는 통합 테스트를 실시하되, WEB-001 테스트 DB와 기존 CyberTrend 환경을 변경하지 않는다.
2. 승인된 Lab에서 **새로운 단일 Run**의 Recon Flow와 Web HTTP를 연속 수집하고 원본·정제본·식별자·센서 시계·출발지/목적지 매핑을 외부 검토한다.
3. 검토가 끝난 단일 Run의 Manifest와 Common Event/Detection만 [Run Evidence Preflight](../../correlation/run-evidence-preflight.md)에 입력해 구조·참조를 검사한다. 그 뒤에만 Recon → Web 상관분석 후보를 평가한다.
4. BASE/NOISE 정상·잡음 Flow를 포함한 반례 실험으로 DET-001의 오탐과 임계값을 평가한다.

## 8. References

- [DET-001 규칙·관측 범위](../../detection/recon-det001.md)
- [2026-11-12 DET-001 최초 구현 기록](../2026-11-12/detection-correlation-det001-recon-initial.md)
- [RECON-001/WEB-001 별도 실험 기록](../../../lab/scenarios/kali-validation-2026-10-25/README.md)
- [Common Event Schema v0.1.0](../../specs/common-event-schema.md)
- [Detection Result Schema v0.1.0](../../specs/detection-result-schema.md)
- [Progress Index](../README.md)

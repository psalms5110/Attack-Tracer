# Development Log — 2026-11-12

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-12 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Detection Phase 7 초기 Incident Candidate Reconstruction 및 WEB-001 검증 |
| Status | In Progress (Phase 7 전체 기준; 초기 구현과 검증은 완료) |
| Related Issue | N/A |
| Related PR / Commit | [PR #30](https://github.com/psalms5110/2026-fall-semester-capstone/pull/30) (Reason Handoff, Draft), [PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33) (Phase 7 Candidate, Draft) |

## 2. Objective

기존 DET-002 Nginx–Suricata 교차 로그 매칭이 단일 HTTP 요청의 복수 관측 후보라는 한계를 유지하면서, Backend Incident v0.1.0 계약에 맞는 `status=candidate` 객체를 결정적으로 생성한다. 유효하지 않은 Event/Detection/Correlation 참조는 거부하고 Kali의 비공개 WEB-001 정제 데이터로 첫 실측 재생을 확인한다.

## 3. Work Performed

- PR #30의 `prepare_incident_reason()` 인계 어댑터를 선행 조건으로 사용하는 `detection_engine/incident.py`를 작성했다.
- 선택된 Nginx/Suricata Event 2건과 각 DET-002 Detection 1건을 다시 검증하고, 기존 Correlation Rule을 재실행해 변조·오래된 후보 입력을 거부하도록 했다.
- Incident 식별자를 Correlation Reason으로부터 결정적으로 생성한다. 관측 Event 시각으로 `start_time`·`end_time`을 결정하며, `status=candidate`, `severity=null`, `confidence=null`을 유지한다.
- Backend와 공유하는 `incident-model.md` 계약을 변경하지 않고, `correlation_reasons`는 기존 3개 필드만 반환한다.
- 초기 구현 설명 및 실행 방법을 `docs/correlation/incident-reconstruction.md`에 정리하고 Detection README의 범위 표기를 갱신했다.
- Git 저장소 밖 Kali 비공개 정제 데이터로 `incident-candidates-preview.jsonl`을 생성했다. 결과물 파일 자체는 GitHub에 게시하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Phase 7 초기 모듈 합성 테스트 | 부분 체크아웃 격리 환경 `test_incident.py` | 13개 실행, 12개 통과, 1개 환경 제약으로 Skip |
| Detection 모듈 전체 회귀 테스트 | 사용자 Kali 전체 저장소에서 `python3 -m unittest discover -s detection-correlation/tests -v` 실행 및 콘솔 결과 공유 | **Ran 69 tests in 0.311s / OK** (사용자 제공 결과; 전체 원문 로그 미보관) |
| WEB-001 초기 Incident 후보 출력 | Kali 비공개 정제 파일 입력 → `python3 -m detection_engine.incident` | 1건 생성, `status=candidate`, Event 2건, Detection 2건, Reason 1건, Severity/Confidence `null` (사용자 제공 출력) |
| WEB-001 Nginx/Suricata 정규화·ID 재현성 | 이전 Kali 점검 | 정제 3+3건 재처리 오류 0건 및 Event ID 재현성 확인 |
| 원본 Suricata Evidence 참조 정확성 | Manifest 원본 Locator와 현재 AWS 회전 압축 파일의 레코드 시각 비교 | **미해결**: WEB-001은 2026-10-24, 현재 지칭된 `eve.json.2.gz` 레코드는 2026-10-31 |
| PostgreSQL 실제 저장 및 API 조회 | 이번 PR에서 미실행 | Not Tested |
| Scenario B 4단계 Incident 연결 | 아직 구현하지 않음 | Not Tested |
| 성능·오탐/미탐 평가 | 확정 Ground Truth 및 정상·잡음 샘플 추가 필요 | Not Tested |

현재 실측 검증은 **정제 WEB-001의 Candidate 생성 재현**에 한정한다. 위의 69개 통과를 DB 통합 검증 또는 원본 증거 무결성 검증으로 해석하지 않는다.

## 5. Deliverables

- [Phase 7 Incident 후보 생성](../../../detection-correlation/detection_engine/incident.py)
- [Phase 7 테스트](../../../detection-correlation/tests/test_incident.py)
- [Phase 7 구현·실행 안내](../../correlation/incident-reconstruction.md)
- [Detection README](../../../detection-correlation/README.md)
- [PR #33](https://github.com/psalms5110/2026-fall-semester-capstone/pull/33)

## 6. Issues & Limitations

- PR #33은 PR #30을 기반으로 한 종속 Draft PR이다. PR #30이 아직 `main`에 병합되지 않아 단독 병합할 수 없다.
- Backend v0.1.0의 Incident `correlation_reasons`에는 구조적 `evidence_kind` 저장 필드가 없다. 현재는 `description`에 `[inferred]`를 포함하지만, 기계가 검증할 수 있는 관계 유형의 장기 보존 및 Attack Path 정책은 해결되지 않았다.
- 실제 WEB-001 원본 참조와 현재 Suricata 회전 파일 날짜가 달라 원본 추적은 미완료다. Manifest가 가리키는 파일명을 현재의 원본이라고 확정하지 않는다.
- 현재 Incident는 동일 요청의 다중 관측 후보를 포장한 것일 뿐 침해 성공 판정, 다단계 Correlation, 확정 Incident가 아니다.
- Kali의 전체 69개 통과 콘솔 요약만 공유되었으며, 테스트 전체 출력 및 Git 커밋 SHA가 포함된 실행 로그는 별도로 보관되지 않았다.

## 7. Next Steps & Dependencies

1. PR #30의 Reason 인계 계약을 검토하고 `evidence_kind`의 Backend 저장·API 정책을 합의한다.
2. PR #30 → PR #33 순으로 병합 가능성을 검토한다. 병합 이후에도 원본 증거와 다단계 연결의 검증 완료를 주장하지 않는다.
3. Correlation Phase 5~6의 다단계 연결 조건을 실제 Raw/Normalized Event 필드에 맞춰 설계·검증하고 Phase 7을 확장한다.
4. WEB-001 원본 Suricata 파일을 로테이션 이력·해시 등으로 재식별하고 Manifest의 추적성 한계를 기록한다.
5. 이후 Backend 저장·FastAPI 조회 및 Frontend 연동을 별도 통합 테스트에서 확인한다.

## 8. References

- [Detection / Correlation 역할 가이드](../../roles/detection-correlation-guide.md)
- [Incident Model v0.1.0](../../specs/incident-model.md)
- [Correlation MVP 범위](../../detection/correlation-mvp.md)
- [WEB-001 이전 검증 기록](../2026-11-04/detection-correlation-det002-web001-validation.md)

---

## 9. HTTP Incident 후보 재현·검증 절차 (2026-11-16 보강)

### Source Event부터 Incident까지

(1) Nginx·Suricata의 정규화 Event를 입력하고, (2) 각 Event를 참조하는 DET-002 Detection을 확보하고, (3) 두 소스의 동일 HTTP 요청 Correlation 후보를 만든 뒤, (4) `reconstruct_http_candidate()`가 **같은 조건을 다시 검증**하도록 한다. 참조가 누락됐거나 매칭이 모호해지면 후보를 저장하지 않는다.

### 테스트 및 CLI (실제 파일이 준비된 환경만)

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_incident.py' -v

PYTHONPATH=detection-correlation python3 -m detection_engine.incident \
  --events-nginx /PRIVATE/PATH/events-nginx.jsonl \
  --events-suricata /PRIVATE/PATH/events-suricata.jsonl \
  --detections-nginx /PRIVATE/PATH/detections-nginx.jsonl \
  --detections-suricata /PRIVATE/PATH/detections-suricata.jsonl \
  --candidates /PRIVATE/PATH/correlation-candidates.jsonl
```

두 번째 명령의 경로는 **대체해야 하는 설명용 경로**다. Python CLI가 Incident v0.1.0 JSONL을 stdout에 출력하더라도 실제 DB에 저장하는 것은 아니다.

### 핵심 검증 표

| 검사 | 기대 동작 |
| --- | --- |
| Nginx + Suricata Event 각 1건, 각 DET-002 하나 | 참조와 HTTP 관측 특징 재검사 |
| 후보 작성 후 새 중복 HTTP 관측 추가 | 1:1 모호성 발견 시 거부 |
| 존재하지 않는 Event/Detection ID | Reason 멤버 불일치로 거부 |
| 후보의 값 조작·재생 시점 변경 | 재생성된 상관 후보와 다르면 거부 |
| 출력 Incident | `status=candidate`, `severity=null`, `confidence=null` |
| 표준 Incident 계약 | `correlation_reasons`는 Reason ID·설명·Event ID를 보존 |

이 시점의 WEB-001 후보는 *동일 HTTP 요청의 복수 센서 관측*일 뿐이다. 원본 회전 파일의 Locator 불일치 문제, 지속성 저장 정책, 다단계 Scenario B는 이 단계에서 해결됐다고 볼 수 없다. 후속 [오프라인 원본→후보 회귀](../../../detection-correlation/tests/test_raw_log_to_incident.py)는 합성 레코드를 사용한다.

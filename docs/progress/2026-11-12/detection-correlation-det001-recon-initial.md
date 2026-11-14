# Development Log — 2026-11-12

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-12 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | DET-001 Suricata Network Recon 후보 구현 (Phase 3~4, Phase 5~6 선행 작업) |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #34](https://github.com/psalms5110/2026-fall-semester-capstone/pull/34) (Draft) |

## 2. Objective

Phase 5~6 다단계 Correlation 확장에 필요한 독립 Network Recon Detection을 Common Event v0.1.0 기준으로 준비한다. 실제로 관측되지 않은 Host/Outbound 인과관계는 생성하지 않으며, Recon을 공격 확정으로 해석하지 않는다.

## 3. Work Performed

- `detection_engine/recon.py`에 `DET-001` TCP 목적지 포트 Fan-out 후보 탐지와 CLI 구현.
- 동일 `raw_ref.source_id`, 출발지, 목적지 내 Suricata `network/flow` TCP 레코드만 고려한다. 동일 Flow ID/포트는 중복으로 세지 않는다.
- 기본 60초/4개 고유 목적지 포트 조건과 결측·중복·다른 수집 구획 차단을 적용한다.
- 기존 Detection Result v0.1.0의 `assessment=suspicious_activity`, `severity=low`, `confidence=null`을 유지한다.
- `tests/test_recon.py`에 합성 입력의 정상·경계·오류·계약 테스트 16개를 작성한다.
- `docs/detection/recon-det001.md`, `event-catalog.md`, `detection-scope.md`에 규칙과 미검증 영역을 명시한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| DET-001 합성 이벤트 단위 테스트 | `python3 -m unittest discover -s detection-correlation/tests -p 'test_recon.py' -v` | Not Tested (Kali 전체 저장소 실행 대기) |
| Detection 모듈 회귀 테스트 | `python3 -m unittest discover -s detection-correlation/tests -v` | **Ran 60 tests in 0.250s / OK** (Kali 사용자 제공 콘솔 출력) |
| RECON-001 실제 Suricata Flow 입력 | 원본 정제 Flow JSONL 및 Manifest 필요 | Not Tested |
| BASE-001 정상 Flow 평가 | 공개 BASE-001 샘플은 HTTP 9건이며 Flow 샘플이 아님 | Not Tested |
| Recon→Web→Host→Outbound Correlation | 실제 데이터 연결 근거 및 별도 모듈 필요 | Not Implemented |
| PostgreSQL 저장·API 조회 | Backend 통합 실험 필요 | Not Tested |

## 5. Deliverables

- [DET-001 구현](../../../detection-correlation/detection_engine/recon.py)
- [DET-001 테스트](../../../detection-correlation/tests/test_recon.py)
- [DET-001 규칙·한계](../../detection/recon-det001.md)
- [Rule Catalog](../../detection/event-catalog.md)

## 6. Issues & Limitations

- 60초/4포트는 RECON-001의 실제 정제 Flow로 검증하기 전 임시값이다. Suricata Flow 레코드의 관측 시간은 실제 탐색 시작 시간과 다를 수 있다.
- `source_id`와 익명화 IP가 같다는 사실만으로 독립적인 동일 실행 범위·클라이언트 식별 근거가 되지 않는다.
- 2026-11-11에 올라온 Scenario B CSV 생성기는 실제 네트워크 요청을 발행하지 않으며, Host correlator는 auditd 실제 로그를 파싱해 검증하지 않는다. 해당 파일의 합성 결과를 실제 Host 연결 검증으로 사용하지 않는다.
- 실제 RECON-001 증거 및 정상·잡음 Flow 결과를 확인한 후에만 임계값 조정/평가를 수행한다.

## 7. Next Steps & Dependencies

1. Kali 전체 Detection 회귀 테스트는 60건 OK로 확인. 필요시 개별 DET-001 테스트의 상세 실행 로그 및 테스트 기준 커밋을 추가 보존.
2. 정상·탐지 RECON-001 자료의 원본 출처·정제본 유효성을 확인하고 실제 Flow 이벤트를 정규화하여 탐지 결과를 점검.
3. Phase 5~6에서 동일 실행 증명, src/dst 의미, 시간 오차, 유일 매칭, 관측 vs 추론 규칙을 합의하고 다단계 Correlation 기능으로 확장.
4. 실제 RECON-001 재생 검증 후 본 기록의 검증 표와 미검증 항목을 업데이트한다.

## 8. References

- [Detection 역할 가이드](../../roles/detection-correlation-guide.md)
- [Common Event v0.1.0](../../specs/common-event-schema.md)
- [Detection Result v0.1.0](../../specs/detection-result-schema.md)
- [Kali 2026-10-25 RECON/WEB 분리 실험](../../../lab/scenarios/kali-validation-2026-10-25/README.md)

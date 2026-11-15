# Development Log — 2026-11-14

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-14 |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Detection Phase 5~6 — Recon → Web Correlation의 Verified-Run 검증 게이트 |
| Status | In Progress (합성 테스트 완료, 실제 Lab 검증 대기) |
| Related Issue | N/A |
| Related PR / Commit | [PR #34](https://github.com/psalms5110/2026-fall-semester-capstone/pull/34) 선행 브랜치; 신규 Phase 6 PR은 Draft |

## 2. Objective

DET-001 Network Recon과 DET-002 Web Attack Attempt Detection을 단순한 동일 IP/시간 근접으로 잘못 결합하지 않도록, 명시적으로 검토된 단일 실험 범위와 Event/Detection 참조, 네트워크 식별자, 관측 시간 순서를 요구하는 연관 후보 생성 기능을 준비한다.

## 3. Work Performed

- `detection-correlation/detection_engine/recon_web.py`에 `correlate_recon_web()` 구현.
- 필수 Event ID, Detection ID, UTC 시각, TCP Flow·목적지 포트의 중복과 동작 유형·출처 확인.
- 실제 `detect_det001()`와 `detect_det002()`를 재실행해 조작된 Detection ID·매칭 기준 및 변경된 SQLi HTTP 요청을 거부한다. 정상적으로 함께 들어오는 Nginx DET-002 결과는 목적지 IP 부재를 이유로 연결 대상에서만 제외하고, 처리 전체는 중단하지 않는다.
- 외부 검토자가 확인한 `verified_run`이 없으면 빈 목록 반환. Identity/Clock 검증 누락, 누락된 이벤트, 서로 다른 IP, 모호한 1:N 후보는 연결하지 않도록 설계.
- 출력은 `candidate_recon_precedes_web`, `evidence_kind=inferred`로 제한하며, Incident 생성 및 원본 IP/URL·비공개 증거 참조 값을 출력하지 않음.
- `tests/test_recon_web.py`의 정상·오류·반례·결정성 테스트 26개 작성.
- `docs/correlation/recon-web-evidence-gate.md`, Detection README에 요구 조건·외부 검증 의존성 및 예제(합성)를 문서화.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 초기 Correlation 게이트 합성 테스트 | 격리된 Python 패키지 환경 `python3 -m unittest discover -v` | **Ran 26 tests / OK** (2026-11-14 로컬 실행, 실제 DET-001·DET-002 규칙을 재호출한 합성 테스트 포함, 실제 Lab 데이터 미사용) |
| GitHub 코드·테스트 파일 검증 | 테스트한 로컬 소스의 Git blob hash와 GitHub에 업로드된 파일 SHA 비교 | 동일 (코드, 테스트 파일) |
| 전체 프로젝트 회귀 테스트 | GitHub 전체 Checkout 및 Backend 종속성 필요 | Not Tested (이번 브랜치 기준) |
| DET-001 / DET-002 실제 생성 결과로 게이트 검증 | 검증된 단일 Run의 정제 Event·Detection 파일 필요 | Not Tested |
| RECON-001 / WEB-001 분리 실험 연결 | 동일 Run 검증 부재 | 연결 금지 (설계 의도) |
| Host / Outbound 연계, Incident 저장·API | 본 작업 범위 밖 | Not Implemented |

## 5. Deliverables

- [Recon → Web Correlation 게이트](../../../detection-correlation/detection_engine/recon_web.py)
- [합성 단위 테스트](../../../detection-correlation/tests/test_recon_web.py)
- [검증 조건과 데이터 전제](../../correlation/recon-web-evidence-gate.md)
- [Detection README](../../../detection-correlation/README.md)

## 6. Issues & Limitations

- `verified_run`은 사람이 검증한 증거를 담는 **외부 신뢰 입력**이다. `identity_mapping_checked=true` 등의 값만으로 파일 무결성이나 Run 동일성이 자동 증명되는 것은 아니다. 실제 사용 시에는 원본/Manifest 검토와 승인 절차가 필요하다.
- 기존 RECON-001(17:29 UTC)과 WEB-001(17:47 UTC)은 서로 별도의 실험이므로, 시간 간격이 30분 이내여도 한 Incident로 묶는 증거로 사용하지 않는다.
- Suricata Flow Event timestamp는 연결의 관측 시각이며 원본 포트 스캔의 실제 시작·종료 시각과 다를 수 있다.
- 전용 실행 CLI, PostgreSQL 저장, 웹 UI, Network/Host/Outbound 4단계 연동은 미구현이다.
- 기존 DET-001/DET-002 전체 단위 테스트는 이번 로컬 격리 실행에서 별도 전량 검증하지 못했다. 위 26건만 이번 수정분의 확인된 합성 테스트 결과다.
- 실측 Ground Truth가 없는 상태에서 탐지 정확도·사건 연결 성능을 산정하지 않는다.

## 7. Next Steps & Dependencies

1. 선행 [PR #34](https://github.com/psalms5110/2026-fall-semester-capstone/pull/34)와 본 Phase 6 PR을 별도로 리뷰하고 전체 저장소 단위 테스트를 실행.
2. Lab에서 단일 실행에 대한 원본 Flow/HTTP 증거·Run ID·익명화 매핑·시계 오차 검증을 제공한 후 검증 Manifest 생성.
3. 실제 정상·잡음·동시 요청에서 잘못된 연계가 없는지 측정하고 시간창 1800초 기준을 조정.
4. Backend와 `evidence_kind` 및 매칭 조건의 구조적 저장 방식을 검토한 다음 Incident Phase 7과 연동.

## 8. References

- [Detection 역할 지침](../../roles/detection-correlation-guide.md)
- [Recon DET-001](../../detection/recon-det001.md)
- [Correlation MVP — WEB-001](../../detection/correlation-mvp.md)
- [기존 분리 실험 관측 기록](../../../lab/scenarios/kali-validation-2026-10-25/README.md)

---

## 9. Verified-Run 게이트 설계·거부 반례 (2026-11-16 보강)

### 실제 함수의 호출 조건

`correlate_recon_web(events, detections, verified_run=...)`는 **외부 검토자가 승인했다고 주장하는 하나의 Manifest**를 받아, DET-001 다중 TCP 포트 관측 뒤 DET-002 Web 징후가 왔다는 `inferred` 관계 *후보*를 판단한다. `run_id`가 비어 있거나 승인 Event 목록이 없으면 일반적인 같은 IP·시간 조건만으로 연결하지 않는다. DET-001 및 DET-002의 실제 규칙 판정을 재실행해 변조된 Detection을 재사용하지 못하게 한다.

### 재현 가능한 합성 단위 검사

```bash
cd ~/Projects/2026-fall-semester-capstone
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_recon_web.py' -v
```

이 모듈에는 별도 CLI가 없으므로 `python3 -m detection_engine.recon_web`를 실행 명령이라고 기록하지 않는다. 실제 Runner의 입력 준비 과정은 [Recon-Web 게이트 기술 문서](../../correlation/recon-web-evidence-gate.md)에 따른다.

### 잘못된 연관을 막기 위한 확인 항목

| 조건 | 거부해야 할 사례 |
| --- | --- |
| 단일 Run 검토 | RECON-001과 WEB-001 별도 실험을 같은 Run으로 가정 |
| Event/Detection 참조 | Run Event 목록에서 누락되거나 중복된 ID |
| 원본 추적 | `raw_ref`의 Source ID·Record Locator 누락 |
| 출발지/목적지 | 같은 목적지가 아니거나 익명화 매핑 불명 |
| 시간 순서 | Web Event가 Recon 이전이거나 허용 시간창 외부 |
| 유일 관계 | Recon 1건에 Web 후보가 여러 건인 1:N |
| 탐지 판정 | 원본 입력에 없는 DET-001/DET-002 결과를 주입 |

시각 근접과 네트워크 식별자 일치는 인과관계 증명이 아니다. 당시 26건 OK는 합성 조건 검사이며 실제 Lab Run을 인증한 결과가 아니다. 원래 작성된 분리 실험의 동일 IP·주소 치환 정보를 통합 Evidence로 사용하지 않는다.

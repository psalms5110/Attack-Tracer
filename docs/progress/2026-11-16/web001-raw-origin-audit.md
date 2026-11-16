# Development Log — WEB-001 원본 증거 추적성 검사 준비

| 항목 | 내용 |
| --- | --- |
| Date | 2026-11-16 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Evidence Provenance |
| Status | 합성 테스트·도구·인계 절차 구현 완료 / 실제 WEB-001 원본 재검증 대기 |
| PR | [WEB-001 Source Audit](../../evidence/WEB-001-source-recovery.md) |

## 1. 확인된 현상

WEB-001 실제 실험은 2026-10-24 UTC에 기록되어 있고, 11월 4일 해당 데이터를 Nginx/Suricata 각 3건씩 정제·탐지했다는 기록이 있다. 그런데 11월 12일 재확인한 `eve.json.2.gz` 레코드는 10월 31일 시각이었다. 현재 자료만으로는 이전 원본 파일과 재조회 파일이 동일한 바이트였는지 확인할 수 없고, 로그 로테이션이 원인인지도 가설에 머문다.

`backend/app/ingestion/pipeline.py`는 외부 입력의 `raw_ref.record_locator`를 파일명과 해당 입력 파일의 행 번호로 생성한다. **정제 파일의 행 번호가 AWS 원본 Archive의 행 번호와 자동으로 일치하지 않는 것**이 추적 구조의 한계다.

## 2. 변경 사항

- `docs/evidence/tools/verify_web001_source.py`: 읽기 전용 Suricata 압축 JSONL 스캔, 10월 24일 UTC 요청 3종 후보 확인, Archive/Record SHA-256 및 원본 행 번호·UTC 검사.
- `docs/evidence/tests/test_verify_web001_source.py`: 가상 Archive/Binding CSV를 이용해 동일 파일명의 날짜 교체, 바이트 변경, 잘못된 행 번호, 레거시 Manifest를 검증하는 7건 테스트.
- `docs/evidence/WEB-001-source-recovery.md`: AWS 원본 보관 확인, 최초 Manifest와 별도 검토 Sidecar 기록, 비공개 인계 기준, 미확인 상태 처리 절차.
- `.github/workflows/web001-source-audit.yml`: Python 3.11 표준 라이브러리 기반 합성 테스트만 실행하는 독립 CI.
- 기존 API, Backend 수집 모듈, Lab 로그, PostgreSQL Schema/데이터, 팀원 Draft PR은 변경하지 않는다.

## 3. 검증 명령과 근거

```bash
python3 -m compileall -q docs/evidence/tools docs/evidence/tests
python3 -m unittest discover -s docs/evidence/tests -p 'test_*.py' -v
```

합성 자료 기반 7개 단위 테스트를 작성자 로컬에서 통과시킨 뒤 GitHub CI에 포함했다. 해당 테스트는 운영 AWS/Kali 서버나 원본 파일을 확인한 근거가 아니다. 실제 원본 검증에 필요한 입력은 GitHub에 포함하지 않는다.

## 4. 완료 판정의 경계

| 항목 | 현재 상태 |
| --- | --- |
| 10월 24일 데이터의 처리·Detection 기록 | 기존 기록 존재 |
| 원본과 정제본의 SHA-256 기반 복구 검사 코드 | 합성 테스트로 검증 |
| 실제 10월 24일 Suricata Archive의 보존본·Hash 확인 | **미확인** |
| 최초 `web001-manifest.csv`의 실제 Column 및 과거 원본 Locator 대응 | **미확인** |
| 3개 원본 레코드 ↔ 정제 Event ↔ API의 실제 추적 가능성 | **미검증** |

향후 원본이 발견되면 보존 파일의 해시와 원본 3건, 최초 Manifest, 정제본을 별도로 검토한 후에만 결과를 완료 처리한다. 원본이 소실되었으면 기록에 한계를 남기고 새 실험의 보존 절차를 강화한다. 파일명/날짜를 임의 변경하거나 합성 데이터를 실측 원본으로 사용하지 않는다.

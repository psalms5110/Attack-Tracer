# Detection / Correlation

이 디렉터리는 Backend가 생성한 **Common Event v0.1.0**을 해석하여 Detection Result를 생성하고, 서로 다른 로그 소스의 관측 관계를 설명 가능한 후보로 연결하는 구현을 관리한다.

## 현재 구현 (2026-11-09)

| 구성 | 구현 범위 | 상태 |
| --- | --- | --- |
| DET-002 | DVWA SQLi 실습 경로에서 GET `id` 파라미터의 작은따옴표 관측 | MVP 구현, WEB-001 정제 로그로 검증 |
| Cross-source Correlation | Nginx·Suricata DET-002 Event의 HTTP 특징·시각 대응 비교 | MVP 후보 생성, `inferred` |
| Incident Reason Handoff | 기존 후보를 Backend `correlation_reasons` 형식으로 검증·변환 | 계약 검증용 어댑터, DB 저장·Incident 생성은 미구현 |
| Incident Reconstruction | Recon → Web → Host → Outbound의 근거 기반 연계 | 미구현 |
| Detection 평가 | Ground Truth 기반 TP/FP/TN/FN, Precision/Recall/F1 | 진행 필요 |

## 코드와 문서

- [실행·테스트 안내](GETTING_STARTED.md)
- [Rule 구현](detection_engine/rules.py) / [Detection CLI](detection_engine/cli.py)
- [Correlation 구현·CLI](detection_engine/correlation.py)
- [Incident Reason 인계 어댑터](detection_engine/handoff.py)
- [테스트](tests/)
- [분석 범위](../docs/detection/detection-scope.md)
- [규칙 카탈로그](../docs/detection/event-catalog.md)
- [Correlation MVP 설계](../docs/detection/correlation-mvp.md)
- [WEB-001 실측 검증 기록](../docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md)

## 간단 실행

프로젝트 루트에서:

```bash
python3 -m unittest discover -s detection-correlation/tests -v

PYTHONPATH=detection-correlation python3 -m detection_engine.cli \
  --input /PATH/TO/common-events.jsonl
```

입력은 Raw Nginx/Suricata 로그가 아니라 Backend 정규화 결과인 Common Event JSONL이다. 예시와 상세 절차는 `GETTING_STARTED.md`를 따른다.

## 주의사항

- 현재 탐지는 실습용 제한적 규칙이며 `suspicious_activity`를 침해 성공으로 해석하지 않는다.
- `detected_at`은 판정 생성 시각; Correlation 비교에는 원본 Event의 `timestamp`를 사용한다.
- 비공개 Lab 원본 로그·인증정보·실험 결과 파일은 Git에 올리지 않는다.
- 서로 다른 소스의 Detection 두 건이 실제 사용자 행위 두 번을 뜻하지는 않는다. 동일 요청 관측 관계를 별도로 추론하고 원본 Event ID를 유지한다.
- `prepare_incident_reason()`은 사전에 정해진 Incident 후보의 Event·Detection ID에 한해 Reason 필드를 준비한다. Incident를 생성·확정하거나 DB에 저장하지 않는다.
- Backend v0.1.0 Reason 구조에는 `evidence_kind`가 없으므로 저장용 `description`에 `[inferred]`를 명시한다. 원래 후보의 매칭 조건·한계는 따로 보존해야 한다.

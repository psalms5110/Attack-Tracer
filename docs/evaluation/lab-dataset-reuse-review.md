# 기존 Lab 데이터 재사용 검토 및 인수 요청

기준일: 2026-11-25 KST. 검토 기준 #107 head 09911f4. 파일과 기록을 확인한 결과이며 원본 재실행이나 신규 성능 검증이 아니다.

## 1. 자료별 재사용 범위

| 자료 | 확인 사항 | 재사용 가능 범위 / 조건 |
| --- | --- | --- |
| [BASE-001](../../lab/scenarios/baseline/README.md) | 정상 요청 9건, Nginx 9 / 축약 Suricata HTTP 9, 수행 행위 기반 normal 레이블; 시각은 사후 복원 | 제한적인 DET-002 정상 대조 후보. 요청별 대응·규칙 범위·검토 승인 후 평가. Host/Outbound/전체 후보의 음성 표본으로 자동 사용 금지 |
| [NOISE](../../lab/scenarios/noise/README.md) | 10월 26일 요청 60회 요약, CSV는 1행; 별도 10월 24일 실행도 NOISE-001 사용 | 정상 반복 요청의 후보 자료. 원본 요청별 대응 및 고유 Run ID 확정 전 평가 불가. 60개 TN 자동 생성 금지 |
| [Kali validation](../../lab/scenarios/kali-validation-2026-10-25/README.md) | 독립 NOISE/RECON/WEB/OUTBOUND 실행 요약; 최종 Ground Truth 및 auditd 검증 부족 | 기존 개별 Rule 검증 기록 및 실험 설계 참고. 실제 원본 및 판정 기회 확보 시 재사용 가능. 분리 Run을 완전 Incident로 합치지 않음 |
| [Scenario B historical ground truth](../../lab/scenarios/scenario-b/ground-truth.csv) / [attack](../../lab/scenarios/scenario-b/ground-truth-attack.csv) | step 단위 expected_label 헤더; 새 case 단위 실제/예측 레이블과 다름 | 과거 실험 의도 및 범위 참고. 새 평가 CSV로 자동 매핑 금지 |
| [auditd-events.log](../../lab/scenarios/scenario-b/auditd-events.log) | CSV 형식 헤더 포함 4행, native RAW 아님 | 형식 참고만 가능. 현재 RAW parser/DET-003의 검토된 입력으로 사용 금지 |
| [Detection validation report](../../lab/scenarios/scenario-b/detection-validation-report.txt) | 과거 50 요청 집계 및 별도 Lab validator 기록 | 과거 보고서로 보존. 현행 DET-001–004 및 Correlation 코드의 측정값으로 전용 금지. 현행 규칙·독립 레이블·정확한 일치 조건으로 새 평가 필요 |

수치 및 기록은 문서에 기재된 과거 자료의 범위다. 실제 원본 접근 및 검토를 하지 않았으며 기존 보고서의 지표는 현행 성능 결과에 합산하지 않는다.

## 2. Lab 담당자 인수 요청

기존에 수행한 Lab 실험의 원본이 보존되어 있다면 우선 확보 가능 여부와 Run별 자료 범위를 알려 달라고 요청한다. 원본은 제한된 비공개 저장소에서 전달하며 GitHub나 메신저에 민감정보를 붙이지 않는다.

- BASE/NOISE/RECON/WEB/OUTBOUND 각각의 고유 Run ID, 승인 범위, UTC 시간, 실제 수집 원본 및 대응 기록.
- Nginx/Suricata 원본과 정규화에 필요한 source ID, 수집 누락 및 오류 확인.
- 동일 Run의 native RAW auditd 및 서비스 UID/host/source mapping. 실제 요청-프로세스, 프로세스-소켓-Flow 연결을 검토할 수 있는 자료.
- 실제 정상/양성 행위의 독립 Ground Truth와 관측 기회/근거, 검토자. 자료가 없으면 누락으로 보고하고 임의로 생성하지 않음.

기존 자료가 부족하면 승인된 격리 Lab에서 별도 계획에 따라 수집한다. 현재 #108의 CSV 도구는 자료를 만들어 주는 것이 아니라 독립적으로 작성한 판정표를 집계하는 도구다.

## 3. 평가 입력

[빈 판정표 CSV](reviewed-evaluation-template.csv)를 복사해 private 경로에서 작성한다. [실행 및 계약](scenario-b-lab-handoff.md). 각 판정 기회는 룰 버전과 정책이 고정된 실제 비교 대상이어야 하며 예측 결과는 독립 정답과 분리한다. 현재 준비 상태: 인수 및 계산 도구 준비, 실측 미실시.

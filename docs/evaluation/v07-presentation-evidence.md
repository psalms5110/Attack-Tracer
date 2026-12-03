# v0.7 최종 발표·시연 검증 자료

2026-12-03 KST / 팀 검토용 / 발표 시간 및 발표자 미확정 / 리허설 미실행. 기준 #194 01a0868 exact CI 4종 성공. 이 문서는 발표 자료의 내용과 근거를 정리한 것이며 PPT 제작이나 실제 리허설 기록이 아니다.

## 1. 핵심 메시지

단일 보안 로그의 개별 탐지에서 끝나지 않고 Web·Network·Host의 관측을 공통 Event로 정리해 관련 Detection과 독립 검토 근거를 연결한다. 결과는 Incident 후보, 관측 Timeline, 저장된 방향 관계 그래프와 근거 참조로 제공한다. 관측 사실과 추론을 구분하며 증거 부족 시 전체 후보를 확정하지 않는 것이 핵심이다.

## 2. 10분 발표 구성 제안

| 시간 | 발표 내용 | 보여줄 자료 |
| --- | --- | --- |
| 0:00–1:00 | 문제 정의 및 목표 | 서로 분산된 로그와 공통 Event |
| 1:00–2:00 | 시스템 아키텍처 | Lab → Parsing/Normalization → Detection/Correlation → PostgreSQL → API/UI |
| 2:00–3:00 | Detection과 Correlation의 구별 | DET-001~004, exact membership 및 독립 관계 검토 |
| 3:00–6:30 | 독립 합성 Local Demo | Dashboard → DET-002 → Event → Incident Reasons → Timeline → Attack Path → metadata |
| 6:30–8:00 | 개발 검증 성과 | 775 Detection tests, DB/API rollback 및 restore, Chromium |
| 8:00–9:00 | 실제 제한 관측 | 별개 Recon-Web/정상 probe, Conntrack Lifecycle, U1 |
| 9:00–10:00 | 한계·후속 및 결론 | S1, 동일 Run, labels, 운영 인증, 팀 승인 |

[사용자 가이드](../user-guide-v07.md)와 [Local Demo](../../demo/README.md)를 사용한다. 과거 RAW/mapping fixture의 7/4/3 membership을 현재 Compose의 8/5/4와 혼합하지 않는다. 발표 시간이 다르면 조정하며 10분은 제안이다.

## 3. 발표에서 사용할 수 있는 검증 근거

| 주장 | 확인된 결과 | 범위 |
| --- | --- | --- |
| 소프트웨어 통합 | 01a0868 CI 4종 성공, Detection job 775 tests | 합성/단위/통합 검증 |
| API/저장·복구 | de5f280 rollback 및 10 tables/247 rows/21 API responses 일치 | 격리 합성 DB |
| UI | de5f280 Compose Chromium Reason 링크, 오류 복구, keyboard, graph 60/120 및 초과 fallback | 합성 브라우저 검증 |
| RAW 인수 | 01a0868 추가 테스트 4개 성공 | POSIX synthetic fixtures, 실제 원본 미확보 |
| 실제 관측 | Kali direct conntrack 1/5/1, pair 1; U1 4 operations/peer match | 격리 로컬 진단, 각각 별도 |
| 실제 전체 평가 | N/A | 같은 실제 Run과 독립 labels 미확보 |

정확한 링크와 기준 SHA는 [통합 검증 기록](v07-integrated-validation.md), 실제 제한 관측은 [Kali 재개 지침](v08-detection-resume-and-handoff.md), [기존 실측 및 시연 실행서](scenario-b-demo-runbook.md)를 참조한다. 테스트 개수는 탐지 정확도나 실제 공격 횟수가 아니다. 247행은 여러 합성 후보의 DB 비교 범위이며 Dashboard 8 Events와 별개다.

## 4. 예상 질의응답

| 질문 | 답변 요지 |
| --- | --- |
| Detection과 Incident의 차이? | Detection은 개별 규칙 일치, Incident는 검토된 연결과 membership을 갖는 사건 후보다. |
| 왜 공격 확정이 아닌 Candidate인가? | 로그 관측과 인과관계는 다르며 독립 요청-프로세스-Flow 근거가 필요하다. |
| Local API면 실제 공격 데이터인가? | 실제 DB/API 경로이지만 이번 Compose 입력과 review는 합성이다. |
| 정확도는 얼마인가? | 실제 독립 labels 미확보로 N/A. 합성 테스트는 정확도 실측과 구분한다. |
| 그래프의 화살표는 시간 순서인가? | 저장된 관계 방향이며 시간은 Timeline으로 확인한다. |
| 원본 로그는 왜 안 보이는가? | UI는 허용된 표시와 metadata 중심이며 Full Evidence는 별도 제한 경계에 있다. 운영 수준 인가/RBAC는 미완료다. |
| Kali 결과는 어디까지 검증됐는가? | Conntrack의 직접 연결 및 명시적 삭제, U1 로컬 연결까지 성공. S1 실제 커널 수집과 동일 child, NAT 및 실제 audit/EVE 연결은 별도다. |

## 5. 리허설 체크표 (미실행)

- [ ] 발표자와 정확한 승인 SHA, PC/OS, Docker context 및 포트 확인.
- [ ] 독립 Compose 시작 및 db/api/web healthy 확인.
- [ ] Sample/Local 표시, 8/5/1 및 Rule 분포 1/2/1/1 대조.
- [ ] Detection 필터, Event 링크, Reason별 링크 및 Back 확인.
- [ ] Timeline 8, 그래프 9/11, Observed/Inferred, metadata 확인.
- [ ] 실제와 합성 결과의 설명을 구분하고 N/A 및 남은 Gate 확인.
- [ ] 화면 캡처가 필요한 경우 직접 리허설 후 민감정보 검토; 없는 캡처를 생성해 실측으로 제시하지 않음.
- [ ] 본인 스택 종료 및 발표 시간 확인.
- [ ] 팀의 최종 제출 범위와 병합 승인 기록.

실패 시 [시연 실행서](scenario-b-demo-runbook.md)의 대체 절차를 적용한다. 새 공격이나 서버 설정 변경 대신 실제 CI 로그 및 기존 구조 자료를 제시한다. 승인되지 않은 실제 DB/원본은 사용하지 않는다.

# Development Log — 2026-12-01

> 2026-12-05 KST에 기존 개발 기록·기술 문서·정확한 커밋/CI를 대조하여 소급 정리한 기록이다. 신규 실행이나 과거 시각의 직접 검증을 주장하지 않는다. GitHub 연동을 통한 AI 지원 작업과 운영자 보고를 구분한다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-01 KST |
| Author | psalms5110 |
| Work Area | Detection / Correlation |
| Task | Conntrack mixed protocol 및 Lifecycle 기반 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [PR #184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184) |

## 2. Objective

공통 개발 기준을 동기화하고 mixed protocol 원본과 Conntrack 수명 주기 알림을 제한된 입력 계약으로 검증한다.

## 3. Work Performed

- 공통 기준 1c32c6b 동기화, 두 부모 merge [2ef857b](https://github.com/psalms5110/2026-fall-semester-capstone/commit/2ef857b55b02571eca793044f896a22470f1be9e), 변경 파일 합집합 검사.
- [7f1d074](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7f1d0740c998c157a0b1d326b5b5824301b67ee5): mixed IPv4 snapshot, TCP 정규화, UDP 등 제외 위치/사유 및 전체 원본 digest 보존; strict API 유지. 합성 테스트 10개.
- [9271833](https://github.com/psalms5110/2026-fall-semester-capstone/commit/9271833650cf19f2fbb3fd94b87f54d1be6019f5): NEW/UPDATE/DESTROY 알림 offline replay, tuple/zone/ID/경계/손실 assertion 검사. 합성 테스트 10개.
- 기존 상세 기록 §3.47–3.48을 그대로 보존한다. 작업 범위 완료는 실제 커널 관측 완료를 뜻하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Mixed projection | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419354), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419372), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419384) (exact edaa098) | Passed |
| Lifecycle offline | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672894744), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672894745), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672895206) (exact 1aa0daf; 후속 확인) | Passed |
| 실제 혼합 프로토콜 및 수명 주기 | 당시 미실행; 이후 별도 12월 2–3일 기록 참조 | Not Tested (당시) |

## 5. Deliverables

- [Mixed projection](../../technical/2026-12-01/conntrack-mixed-projection.md)
- [Lifecycle replay](../../technical/2026-12-01/conntrack-lifecycle-replay.md)

## 6. Issues & Limitations

수신 순서는 kernel event 발생 시각과 동일하지 않고 CTA_ID는 socket cookie가 아니다. UDP 전체 의미·NAT lifetime·ownership·capture completeness는 확정하지 않는다.

## 7. Next Steps & Dependencies

Notification Listener, Process Identity 및 독립 Witness 기반 개발; 후속 실측은 별도 승인 환경에서 진행.

## 8. References

- [원본 상세 기록 §3.47–3.48](../2026-11-30/shared-frontend-local-integration.md)
- [12월 2일 후속 작업](../2026-12-02/detection-correlation-witness-collectors.md)
- [Development Log Index](../README.md)

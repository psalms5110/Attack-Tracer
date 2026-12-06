# Telemetry / Lab — 실험 환경, 로그, Ground Truth

> 2026-12-07 최종 기능 통합: main `439b98b`, #194/#183 CI 각 5종 성공. AWS 제한 Witness 10/10과 Kali 제한 Witness 9/9는 작업자 보고에 근거한 개별 실측이다. 동일 Run 전체 수집, 독립 Ground Truth, 실제 DB/UI 인수와 운영 배포는 미검증이다. [최종 상태](../docs/project-status-2026-12-07.md) · [현장 검증 실행서](../docs/evaluation/scenario-b-field-runbook.md). 아래 날짜별 인계 상태는 당시 기록이다.


이 디렉터리는 침해사고 로그 분석 및 공격 추적 플랫폼의 **통제된 실습 환경**에서 생성한 로그와 시나리오 자료를 관리한다. DVWA는 공격 트래픽을 관찰하기 위한 취약 실험 대상이며, 최종 보안 분석 웹 애플리케이션 자체가 아니다.

> 2026-11-04 기준. 이전 날짜에 작성한 실험 기록은 당시의 관측 상태를 보존한다. 이후 진행 상황은 [개발 기록](../docs/progress/README.md)을 참고한다.

## 이전 인계 준비 (2026-12-03)

- 통합 후보 #194 de5f280의 네 CI/일곱 Job 모두 성공. [정확한 검증 근거](../docs/evaluation/v07-integrated-validation.md). 합성 DB/API/UI와 실제 원본 검증은 별개다.
- [센서 관측 범위 및 RAW 인수 체크표](../docs/evaluation/v07-lab-sensor-intake-checksheet.md)를 [실측 체크시트](../docs/evaluation/scenario-b-field-evaluation-checksheet.md)와 함께 사용한다. 현재 AWS 상태, Run 승인, 실제 원본, 독립 Ground Truth는 미확인이다.
- Kali의 S1 FD 실제 수집은 Addrspace mismatch에서 차단되었으며 [재개 지점](../docs/evaluation/v08-detection-resume-and-handoff.md#7-kali-pause-checkpoint--2026-12-03-kst)을 보존한다. 제한적 U1/Conntrack 성공을 Lab Witness로 대체하지 않는다.

## 이전 인계 상태 (2026-11-26)

- #121 동일 합성 RAW→Workflow→DB/API→Chromium 통합 CI 성공. #122는 비공개 RAW 인수 preflight를 추가했고 Detection CI 성공, PG/API/Chromium 확인 중. 아직 main 병합 및 실제 전체 실측은 미수행.
- [현장 검증 실행서](../docs/evaluation/scenario-b-field-runbook.md)를 팀 협의 후 사용한다. 현재 센서 설정·서비스 실행·수집 범위는 현장에서 재확인하며 기존 실험 자료와 설정을 변경하지 않는다.

## 이전 인계 상태 (2026-11-25)

- [단일 RECON-WEB 실측 기록](../docs/progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md): 동일 Run 후보 1건, Event 7 / Detection 3 / Incident 0. 전체 Host/Outbound 연결은 미검증.
- 저장소의 `scenarios/scenario-b/auditd-events.log`는 합성 CSV이며 실제 RAW SYSCALL이 아니다. [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96)의 RAW 입력 지원은 합성 CI로만 검증되었으며 실제 서비스 EUID/host/원본 검토가 필요하다.
- [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)의 합성 UI 검증과 실제 Lab 관측을 구별한다. 다음 인계는 [실측 평가 및 Demo 계획](../docs/evaluation-and-demo-plan.md)의 검토 자료 및 판정 조건을 따른다. 원본 로그와 비밀값을 Git에 올리지 않는다.

## 1. 환경과 데이터 흐름

```text
Kali (허가된 실험 실행) → Tailscale → AWS Ubuntu Lab
                                       ├─ Nginx → DVWA(Docker) → MariaDB
                                       ├─ Suricata EVE JSON
                                       └─ auditd Host Telemetry
                                               ↓
                        Lab 원본 관측·정제·요청별 검증
                                               ↓
                           Backend → Detection / Correlation
```

서버 구성 및 접근 방침은 [AWS Lab 검증](../docs/infrastructure/aws-lab-server-validation.md)과 [팀 접근 가이드](../docs/infrastructure/team-access-guide.md)를 따른다. 공격 실험은 사전 허가된 격리 환경에서만 수행하며, 실제 비밀번호·개인키·세션 ID 및 원본 로그를 저장소에 공유하지 않는다.

## 2. 공개 저장소의 실험 자료

| 경로 | 자료 | 검증 범위 |
| --- | --- | --- |
| [BASE-001](scenarios/baseline/README.md) | 정상 HTTP 9개 요청, 익명화 Nginx·Suricata 파일과 Ground Truth | 정상 HTTP 관측·정규화 검증용 |
| [Kali 개별 실험](scenarios/kali-validation-2026-10-25/README.md) | NOISE-001, RECON-001, WEB-001, WEB-002, OUTBOUND-001 실험 순서와 관측 요약 | 서로 다른 개별 시험이며 한 개의 연속 Incident가 아님 |
| [NOISE-001](scenarios/noise/ground-truth.csv) | Noise 실험 기본 메타데이터 | 모든 정상·잡음 케이스 검증 완료를 뜻하지 않음 |
| [Nginx 정제 샘플](samples/nginx/baseline-001.log) | BASE-001 Access Log | 공개 가능한 범위로 정제된 샘플 |
| [Suricata 정제 샘플](samples/suricata/baseline-001.jsonl) | BASE-001 EVE JSONL | 공개 가능한 범위로 정제된 샘플 |

`scenarios/noise/noise_generator.py`는 네트워크 요청을 실제로 보내는 도구이므로, 실행 전에 대상·권한·시나리오 조건을 확인한다. 스크립트가 존재한다는 사실은 전체 Noise 테스트가 완료됐다는 뜻이 아니다.

## 3. 최근 검증 결과와 보류 사항

- **2026-10-14 BASE-001:** 정상 HTTP 요청의 Nginx·Suricata 대응 기록 및 공개 정제본 검증.
- **2026-10-24 개별 Kali 실험:** 5개 시나리오의 실행 기록·서버 및 네트워크 관측 확보. 정찰·웹·호스트·Outbound를 하나의 Incident로 연결한 결과는 아님.
- **2026-11-02 auditd:** Lab 담당자가 최소 감사 규칙과 호스트 명령 실행 기록을 확인함. [검증 기록](../docs/progress/2026-11-02/telemetry-lab-auditd-validation.md). 다만 DVWA 컨테이너 내부의 특정 행위가 Host Evidence로 대응된다는 증명은 별도 필요.
- **2026-11-04 WEB-001:** 실제 Nginx 3건 + Suricata HTTP 3건의 비공개 정제 후보를 이용해 Backend의 Event 6건·DET-002 Detection 2건·초기 Correlation 후보 1건을 확인함. [Detection 검증 기록](../docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md).

### 중요: 관측 집계와 Ground Truth의 차이

실험자가 어떤 요청을 보냈는지 기록한 자료와, 로그 센서가 무엇을 관측했는지 기록한 자료를 구분한다. `observation-summary.csv`의 건수는 완성된 요청별 정답 목록이 아니다. WEB-001 정제 후보 데이터셋도 공개·최종 Ground Truth로 확정되지 않았다.

## 4. 다른 모듈과의 인계

1. **Lab → Backend:** 소스 형식, 시간대, 수집 경로와 원본 보존·정제 정책을 전달한다.
2. **Lab → Detection:** 실험 요청의 의미와 Ground Truth 확정 여부, 비공격 Noise를 구별해서 제공한다.
3. **Backend → Detection:** Common Event로 정규화된 Event ID와 소스별 필드 의미를 보존한다.
4. **Detection → Incident/Frontend:** 탐지 판단과 추론된 연결만 제공하고, 확인하지 않은 공격 성공이나 근거 없는 공격 경로는 구성하지 않는다.

## 5. 후속 작업

- WEB-001/WEB-002 익명화 공유 범위, 요청별 최종 Ground Truth, 샘플 무결성 검증.
- Lab 측 검증용 Draft PR [#20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20), [#21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21)의 코드·검증 조건을 담당자와 확인 (2026-11-04 현재 **Draft**, `main`에 병합되지 않음).
- Dockerized DVWA의 Host auditd Evidence를 검증하고, 반복·무관한 요청을 포함하는 Scenario B 통합 실험 준비.

Lab 담당의 기존 실험 자료·로그 정책은 변경하지 않는다. 상세 재현 절차는 각 시나리오 문서를 따른다.

## 초기 Lab 도구 문서 보존 (별도 Draft)

- [NOISE 생성기 안내](scenarios/noise/README.md) — [PR #13](https://github.com/psalms5110/2026-fall-semester-capstone/pull/13), 고유 Run ID 및 요청 시도와 센서 관측의 구분.
- [BASE-001 오프라인 검증기](tools/README.md) — [PR #20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20), HTTP 관측 및 Ground Truth의 대응 검사 계획.
- [WEB-001/002 정제 후보 Export](tools/WEB-EXPORT.md) — [PR #21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21), 비공개 원본의 보존·정제·검토 계획.

위 문서는 초기 브랜치에 남아 있던 절차와 제약을 보존한 것이다. 코드를 main에 추가하거나 실험을 새로 실행한 것이 아니다. 현재 실행 경로, 옵션, 데이터 보관·Git 제외 정책을 담당자와 확인하고 기존 실측 기록을 우선한다.

# Development Log — 2026-12-07

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-07 KST |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Shared Integration |
| Task | AWS Witness 호환성 수정, 실환경 관측 및 최종 코드 통합 |
| Status | Completed (제한 진단 및 합성 E2E 통합) |
| Related PR / Commit | [#200](https://github.com/psalms5110/2026-fall-semester-capstone/pull/200), [#194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [#183](https://github.com/psalms5110/2026-fall-semester-capstone/pull/183) |

## 2. Objective

Kali에서 검증한 고정 child의 FD/TCP/Same-child/Coordinated 진단을 AWS의 stock bpftrace에서도 실행한다. 명령 전달 문제를 수정하되 기존 관측 Probe, Decoder 및 검증 경계를 유지한다. 최종 합성 분석·저장·조회·시각화 환경을 검증하고 단일 소스 트리로 통합한다.

## 3. Work Performed

### 3.1 bpftrace child launch 오류의 재현과 수정

AWS kernel 7.0.0-1014-aws, Python 3.14.4, bpftrace 0.25.0에서 S1의 dry-run은 exit 0이었지만 실제 child의 inline Python 소스가 unterminated string literal로 실패했다. 원본 P1=1, S1=0, REJECT=1이며 tracer exit 0은 성공 조건을 충족하지 못했다.

고정 소스를 private 임시 Python 파일에 저장하고 bpftrace에는 공백 없는 경로를 전달하는 방식으로 교체했다. 내부 인자는 Python literal로 보존하고 실제 명령의 shell 해석 대상으로 전달하지 않는다. [fixed_child_launch.py](../../../detection-correlation/detection_engine/fixed_child_launch.py)의 context manager는 tracer가 종료될 때까지 script를 유지하며 디렉터리 0700, 파일 0600, exclusive creation, symlink 거부 및 정상/예외 종료 시 cleanup을 담당한다. FD/TCP/Same-child/Coordinated 네 경로에서 같은 helper를 사용한다.

```python
script = "import sys\nsys.argv[1:] = " + repr(list(arguments)) + "\n" + source
compile(script, "fixed-child.py", "exec")
```

이전 임시 실행 조정과 달리 #200의 실제 커밋 소스를 사용했다. [상세 원인 및 코드 검증](../../technical/2026-12-07/aws-witness-child-launch-validation.md).

### 3.2 제한 AWS Witness 실행

승인된 진단 범위에서 실제 커밋 소스 archive 및 Probe hash 일치를 확인하고 기본 bpftrace를 사용했다. FD lifecycle과 TCP Connect를 각각 재현한 후 독립 U1 참조를 포함한 Same-child를 검증했다. 마지막 단계는 새로운 loopback-only namespace에서 Conntrack listener를 연결 전에 시작하고 동일 연결을 열린 상태로 유지하면서 snapshot을 확보하는 시험이다.

```text
P1 / S1 kernel observation ─┐
U1 child reference          ├─ independent match
accepted peer endpoint      ┘
         ↓
held TCP connection → snapshot (one direct tuple)
         ↓
close → owned test tuple deletion → notification replay
```

관측 순서는 두 CONNECT 시각의 최댓값 <= snapshot 시작 <= snapshot 종료 <= child release <= 두 CLOSE 시각의 최솟값을 만족해야 한다. timestamp가 동일하다고 가정하지 않으며 audit serial, 실제 NAT 및 일반적인 socket ownership을 자동 확정하지 않는다.

### 3.3 네트워크 센서의 Outbound 관측

기존 승인된 사설 경로에서 Kali에 임시 HTTP listener를 구성하고 AWS 호스트에서 정상 요청을 1회 수행했다. Suricata EVE의 기존 파일 기준 위치 이후부터 동일 TCP tuple, HTTP marker와 Flow ID를 대조했다. 설정 변경이나 재시작 없이 HTTP 200, HTTP Event, Flow Event 및 같은 flow_id를 확인했다. 임시 listener는 종료했다. Host outbound에 한정하며 container/NAT 및 ens5 직접 관측은 검증하지 않았다.

### 3.4 최종 소스 통합 및 시연

#200 → support 후보 → #194 develop/v0.7 → #183 main 순서로 병합했다. 검증된 후보의 소스 트리와 병합된 최종 main의 트리 동일성을 확인했다. 최신 main에만 있던 Lab Phase 13/14 기록도 원본 blob과 일치하도록 보존했다. GitHub Review는 별도로 기록되지 않았으며 프로젝트 책임자의 진행 승인에 따라 병합했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Kali 회귀 | #200 정확한 head eb1bc06, 797 tests / 11.473 s | OK (실행자 보고) |
| AWS FD | P1=1, S1=9, REJECT=0, FD reuse true, 1177 bytes | PASS |
| AWS TCP | P1=1, S1=3, K1=1, X1=1, 4 operations, 673 bytes | PASS |
| AWS Same-child | process/operations/peer match, max lag 35881 ns | PASS |
| AWS Coordinated | snapshot 1, notification 8 datagrams/8 observations, blocker 0, direct, delete exit 0 | PASS |
| Outbound | HTTP 200, HTTP/Flow same flow_id, listener closed | PASS |
| #194 / #183 | 각각 exact-head CI 5/5 | PASS |
| 최종 Local Demo | 실행자 기대 결과 확인 | PASS (합성) |
| 최종 main | 439b98b, 검증 후보와 동일 Git tree | PASS |

AWS 진단과 Local Demo는 실행자 보고, GitHub CI 및 tree는 원격 조회를 통해 확인했다. 원본 private trace나 브라우저 캡처를 독립적으로 열람한 것은 아니다.

Local Demo의 기대 계약은 Events 8, Detections 5, Incidents 1, Reasons 4, Timeline 8, Attack Path 9 Nodes/11 Edges다. 실제 PostgreSQL과 FastAPI를 사용하지만 입력 및 review는 합성이다. [최종 CI 및 커밋 목록](../../history/project-status-2026-12-07.md).

## 5. Deliverables

- [AWS Child Launch 기술 기록](../../technical/2026-12-07/aws-witness-child-launch-validation.md)
- [최종 통합 현황](../../history/project-status-2026-12-07.md)
- [Local Demo](../../../demo/README.md)
- [최종 main 기능 기준](https://github.com/psalms5110/2026-fall-semester-capstone/tree/439b98b817060e458ae657dfc4bacb0cca9466a0)

## 6. Issues & Limitations

격리 진단 성공은 실제 Web–Host–Outbound 전체 인과관계, capture completeness, 일반 socket ownership, NAT validity, 자연 만료, audit serial binding을 증명하지 않는다. 동일 Run의 독립 Ground Truth를 확보하지 않았으므로 실제 Precision/Recall/F1은 N/A이다. 실제 팀 DB 저장과 운영 배포는 수행하지 않았다.

## 7. Next Steps

실제 전체 Scenario B와 독립 정량 평가는 후속 검증 범위로 유지한다. 현재 구현과 합성 통합 시연의 범위를 변경하지 않는다.

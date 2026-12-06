# Development Log — 2026-12-05

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-05 KST (이전 지원 체크포인트 포함) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | v0.7 통합 후보 — Lab 오프라인 및 Backend 안정화 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [PR #194](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194), [verified baseline ff618ca](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ff618ca4a94253a8f4febc7e64815e54b0befe90) |

본 작업은 프로젝트 운영자의 GitHub 연동을 사용한 AI 지원 개발이다. 별도 지원 브랜치에서 수행했으며 Lab/Backend 담당자가 직접 수행한 작업으로 기재하지 않는다. 담당자 원본 일지는 유지한다.

## 2. Objective

실제 Scenario B 인수 전에 누락된 역사적 Lab 오프라인 도구를 복구하고, 원본 인수와 독립 Label 입력의 무결성 및 Backend Phase 15의 다중 SQL 조회 일관성 문제를 보완한다. 기존 저장·API 계약을 유지하며, 합성 검증과 실제 Run을 구분한다.

완료 기준은 기존 통합 회귀 통과, 신규 경계 테스트 통과, 실제 검증 범위와 제한의 문서화이다. Phase 16 실제 저장 및 독립 Ground Truth는 선행 조건 충족 전 수행하지 않는다.

## 3. Work Performed

### 3.1 Lab 오프라인 지원 및 도구 복구

- [9b83303](https://github.com/psalms5110/2026-fall-semester-capstone/commit/9b8330326acdc5ddc3d63c7c1896daf39702ef84): 과거 PR #20의 BASE-001 검사기가 설명서만 남은 상태를 확인하고 실행 코드와 15개 회귀 테스트를 복구했다. 기존 nearest-match 방식은 동시간·동일 요청 후보가 여러 개일 때 임의 대응을 만들 수 있으므로 양쪽 후보가 유일한 경우만 허용한다. HTTP 상태, 시간 범위, 입력 형식, 잘못된 EVE event_type을 검증하며 오류에 원문을 출력하지 않는다.
- [26a2fd8](https://github.com/psalms5110/2026-fall-semester-capstone/commit/26a2fd8f969a434fd6636ea9c918e997e76bb450): 과거 PR #21 WEB-001/002 Export 도구 복구. UTF-8 및 gzip 손상은 대체하지 않고 실패 처리한다. Git 외부의 canonical POSIX 경로, 파일 소유권·권한·단일 링크, 중복 물리 파일 및 읽기 전후 메타데이터를 확인한다. 신규 출력은 기존 파일을 덮어쓰지 않으며 실패 시 해당 작업이 생성한 파일만 정리한다. 16개 회귀 추가.
- [b5a0dc9](https://github.com/psalms5110/2026-fall-semester-capstone/commit/b5a0dc9de78a1de177799772b9c29cae252d4e8a): RAW prepare/intake의 source/host, 독립 평가 reviewer/basis에 공통 문자열 검증 적용. 기존 SHA-256 검사에 device/inode/size/mtime/ctime/mode/owner/link count를 추가해 같은 내용의 파일 교체도 거부한다. NUL/잘못된 Unicode/공백 및 한글 정상 입력 등 5개 회귀 추가.
- 실제 WEB 원본 및 AWS 수집 상태는 확인하지 못했다. 오프라인 범위는 검증된 후보에서 중단하고 실제 자료는 별도 승인 후 확보한다. [검증 체크포인트](https://github.com/psalms5110/2026-fall-semester-capstone/pull/194#issuecomment-7420051673).

### 3.2 Backend 의존성 및 읽기 일관성

- 9b83303은 5개 workflow 통과했으나 26a2fd8에서 Quality/PG API/Compose의 FastAPI telemetry get_logger 호출 TypeError가 발생했다. Lab 31개 및 Detection은 통과. 설치 로그 대조에서 FastAPI 0.165.1/Starlette 1.10.0 동일, OpenTelemetry API 1.45.3→1.46.0 변경 확인.
- [d824926](https://github.com/psalms5110/2026-fall-semester-capstone/commit/d824926d59023a295395414886c1a4577d65675a): requirements에 이전 검증 버전 1.45.3을 고정했다. b5a0dc9 전체 CI 성공으로 해당 환경에서 호환성 조치 확인. upstream 원인 확정이나 전체 dependency lockfile은 아니다.
- [ff618ca](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ff618ca4a94253a8f4febc7e64815e54b0befe90): Phase 15에서 지적한 READ COMMITTED의 count/page/관계 조회 시점 차이를 좁은 읽기 전용 REPEATABLE READ helper로 보완했다. Event 목록/Timeline 묶음, Detection 및 Incident 목록/상세에 적용하며 engine 기본 격리 수준, 기존 write transaction, DB schema, API 응답 구조는 유지한다. 6개 PG 회귀는 count 또는 parent SELECT 이후 별도 connection의 commit을 발생시키고 기존 snapshot 유지 및 동일 물리 connection의 pool 설정 복원을 검증한다.
- Backend 담당자 Phase 13~15 작업을 대체하지 않는다. [Phase 15 기록](../2026-12-03/backend-data-phase15-api-performance-review.md).

### 3.3 동일 Run 동시 저장 및 Rollback

기존 CI는 graph/binding insert 후 실패, 순차 중복 저장 및 verified reuse의 rollback을 검증하고 있었다. 새로운 저장 로직 대신 동시성 회귀를 추가했다. [e01e496](https://github.com/psalms5110/2026-fall-semester-capstone/commit/e01e4969f6fa5d929acbd723d7e7fc9ef13e2487).

두 writer의 실제 PostgreSQL connection을 bounded barrier에서 첫 Event insert 직전 동기화한다. 한쪽만 commit되고 다른 쪽은 PK 위반 SQLSTATE 23505를 반환해야 한다. binding insert 직후 독립 reader의 10개 테이블 snapshot이 기존 상태와 같은지 확인한다. 이후 전체 신규 행 개수, 기존 행 보존, binding replay/Incident/Path API readback을 대조하며 테스트 전용 ID만 정리하여 baseline 복원을 검사한다. exact 175312a PG/API 30개 통과.

### 3.4 Kali scalar Addrspace 진단 (운영자 보고)

A–D 비교식 및 E–H local/map 변형에서 exit 0이어도 Addrspace mismatch 경고가 남았다. 비교를 제거한 최소 syscall return probe는 stderr 없이 컴파일됐으나 첫 inline Python child는 SyntaxError로 실제 record를 생성하지 못했다. private temporary script child 방식으로 변경한 재시험에서 운영자가 예상 PASS와 일치한다고 보고했다. 최종 stdout 및 HEAD는 별도 재인쇄되지 않았다. S1 producer 검증 성공이 아니며 Socket Cookie 대조 진단 결과는 미보고 상태다. strict stderr 거부 유지; 소스 수정이나 경고 우회 없음. [재개 지침](../../evaluation/v08-detection-resume-and-handoff.md).

### 3.5 공통 브랜치 동기화

지원 작업 도중 공통 develop/v0.7이 Frontend 담당자의 PR #195를 통해 [377f652](https://github.com/psalms5110/2026-fall-semester-capstone/commit/377f652193f5b033e0178191e8739c058e1b4f83)로 이동했다. 양측 변경을 보존하는 두 부모 merge [175312a](https://github.com/psalms5110/2026-fall-semester-capstone/commit/175312a9062cd66737770dd19063249d07399e6e)를 지원 브랜치에만 생성했다. Markdown 충돌은 두 기록 및 README 문구를 통합하고, 나머지 Git Tree blob/mode/type을 대조해 불일치 0개를 확인했다. 담당자의 ui-stability-verification.md는 당시 빈 blob이므로 그대로 보존하며, 실제 수행 기록을 대신 만들지 않는다. 전체 5개 workflow 통과 확인.

### 3.6 Backend 성능 검증 보강 (신규 구현)

기존 CI가 1/8/32개 합성 Incident의 mapping persistence 및 순차 API 조회를 측정하는 구조를 유지한다. Phase 15의 미검증 범위인 대규모 단일 행 저장 및 제한적 동시 조회를 추가한다. Worker 1/4의 Event 저장 각 512건, Worker 1/4/8의 API 조회 각 64건으로 고정한다. 두 저장 tier는 서로 다른 ID를 사용하고 각 tier 전후 모든 테이블의 기존 행을 비교하며 신규 저장 행의 모든 컬럼을 기대값과 비교한다. 읽기 workload는 1280 Event/128 Detection/32 Incident의 고정 DB에서 순차 baseline과 byte 단위로 응답을 대조하고 알려진 private marker/field 및 no-store를 검사한다. 읽기 후 DB snapshot 불변을 확인한다.

측정값은 처리량, mean/P50/P95/max 및 전체 wall time으로 기록한다. 기존 guarded CI의 disposable DB 이외 실행은 차단한다. 최초 구현 당시에는 미측정이었으며, 2026-12-06 후속 조회로 exact 6c73288의 성공 결과를 확보했다. 아래 §4에 기록한다. 자세한 측정 방법 및 제약은 [기술 문서](../../technical/2026-12-05/backend-concurrent-workload.md) 참조.

### 3.7 동시 작업의 측정값 해석

개별 저장 또는 요청의 elapsed time을 d_i, 전체 workload의 wall time을 T_wall이라고 하면 처리량은 N/T_wall, 평균 지연은 sum(d_i)/N, P50은 중앙값이며 P95는 정렬된 지연 목록의 ceil(0.95N)번째 관측값이다. 단위는 구현의 perf_counter_ns를 기준으로 하고 결과 표에서 ms 및 건/s로 변환한다.

```text
Throughput (/s) = N × 10^9 / T_wall(ns)
Mean latency = Σ d_i / N
P95 = sorted(d)[ceil(0.95 × N) - 1]
```

[측정 코드](../../../backend/tests/benchmark_ci_concurrent.py). 개별 latency에는 결과 검증 시간을 포함하지 않지만 wall time에는 스레드 준비와 검증 비용도 포함한다. Worker 1과 4의 저장 tier는 초기 Event 수가 서로 다르므로 단순 개선율을 운영 성능 향상으로 발표할 수 없다. API 조회는 동일한 고정 데이터셋과 동일 요청 구성을 사용하며, 응답의 내용 일치까지 검사한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| BASE-001 정제 샘플 | Ground Truth·Nginx·Suricata HTTP 각 9건, 요청 대응 및 상태 일치 | Passed |
| Lab 오프라인 테스트 | [b5a0dc9 Lab CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47391804375), 31 tests | Passed |
| RAW 및 Label 회귀 | [b5a0dc9 Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47391804438), 신규 5개 메서드 포함 789회 테스트 실행 | Passed |
| Snapshot 도입 전 통합 기준 | b5a0dc9 5개 workflow/8개 job; 합성 백업·복구 10개 테이블·247행·API 응답 21개 | Passed |
| Snapshot 및 동시 조회 | [ff618ca PG/API CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180368), 29개 통과, 경고 1개 (신규 6개) | Passed |
| ff618ca 통합 검증 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180373), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180436), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180393), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47529180387), 상기 PG/API | Passed |
| 동일 Run 동시 저장 | [175312a PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261725); 30개 통과, 경고 1개 (신규 1개) | Passed |
| 175312a 통합 검증 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261693), [Lab](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261705), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261680), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47530261668), 상기 PG/API | Passed (5개 workflow) |
| 신규 동시 저장 및 API 성능 측정 | [6c73288 PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803257), 저장 1,024/1,024, 조회 192/192, 무결성 일치 | Passed |
| 실제 AWS/Kali Run, 독립 Ground Truth, Phase 16 | 별도 승인 현장 작업 | Not Tested |

### 4.1 신규 성능 측정 결과

exact 6c73288, [PG/API performance CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/47532803257), job 145713526019, 2026-12-05 14:53:08 UTC (23:53:08 KST). Linux x86_64, 논리 CPU 2개, Python 3.11.18, PostgreSQL 16.16. PERF_CONCURRENT 집계에서 확인.

| 작업 | Worker | 성공/실패 | Wall (ms) | 처리량 (/s) | Mean (ms) | P50 (ms) | P95 (ms) | Max (ms) |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Event 저장 | 1 | 512/0 | 534.563 | 957.79 | 1.042 | 0.998 | 1.146 | 8.741 |
| Event 저장 | 4 | 512/0 | 416.361 | 1229.70 | 3.200 | 2.983 | 4.445 | 23.056 |
| API 조회 | 1 | 64/0 | 990.486 | 64.61 | 13.663 | 13.193 | 24.530 | 33.317 |
| API 조회 | 4 | 64/0 | 948.219 | 67.49 | 50.060 | 50.422 | 68.817 | 82.294 |
| API 조회 | 8 | 64/0 | 1056.437 | 60.58 | 110.060 | 104.907 | 169.146 | 226.065 |

최종 Event 1,280 / Detection 128 / Incident 32. 기존 행 보존·응답 계약·읽기 전후 DB 불변 모두 true. 다른 초기 DB 규모에서 진행한 저장 tier이므로 직접적인 속도 개선율을 확정하지 않는다. 동시 조회 수 증가에 따른 지연 증가와 처리량 포화 양상은 관측됐지만 실제 병목이나 운영 최대 용량은 미확정이다. [상세 측정 기록](../../technical/2026-12-05/backend-concurrent-workload.md#7-실제-ci-측정-결과-2026-12-06-기록).

## 5. Deliverables

- [Lab 도구 안내](../../../lab/tools/README.md), [WEB Export](../../../lab/tools/WEB-EXPORT.md)
- [RAW 인수 계약](../../evaluation/scenario-b-lab-intake-preflight.md)
- [Read snapshot helper](../../../backend/app/repositories/read_snapshot.py)
- [PostgreSQL/API 통합 테스트](../../../backend/tests/test_ci_postgres_api_integration.py)
- [기존 CI 벤치마크](../../../backend/tests/benchmark_ci_db_api.py), [동시 워크로드](../../../backend/tests/benchmark_ci_concurrent.py), [성능 검증 기술 문서](../../technical/2026-12-05/backend-concurrent-workload.md)
- [통합 검증 기록](../../evaluation/v07-integrated-validation.md)

## 6. Issues & Limitations

- 실제 WEB 원본, AWS 센서 관측 범위·수집 완전성 미확인. 파일 metadata 대조는 모든 악의적 race 또는 source authenticity를 보장하지 않는다.
- OpenTelemetry 버전 고정은 확인한 호환성 문제의 제한된 해결이며 향후 dependency 갱신 시 재검토가 필요하다.
- Snapshot 일관성은 개별 Repository 호출에 한정된다. 별도 HTTP 요청의 OFFSET 변동 및 여러 Repository에 걸친 snapshot까지 보장하지 않는다.
- 동일 Run 동시 저장 검증은 합성 데이터 기반이며 운영 동시성 또는 SLA의 증거가 아니다.
- 신규 성능 측정은 기존 단일 행 저장 API를 사용하며 bulk insert 구현이 아니다. 순차/동시 tier 시작 데이터 규모가 달라 직접적인 속도 개선을 확정하지 않는다. API는 in-process ASGI이고 지속 부하·네트워크·실제 Run 성능 미확인.
- PROGRESS 누락 이력을 소급 정리했으며 당시 원본 상세 기록과 팀원 일지를 보존한다. Frontend 담당자의 빈 일지는 수정하지 않는다.

## 7. Next Steps & Dependencies

신규 exact-head 6c73288 CI 성능 결과와 환경을 §4에 추가했다. 이전 175312a 성공 기록과 신규 후보 검증 상태를 구분한다. Backend 추가 안정화와 Frontend 요청/오류 경계를 필요한 범위에서 검토한다. 실제 I2/I3 Run, 독립 Label, 별도 격리 DB 승인 및 Phase 16은 여전히 대기한다. main/develop 병합 또는 팀원 브랜치 변경, 실제 AWS/공유 DB 작업은 수행하지 않는다.

## 8. References

- [Development Log Index](../README.md)
- [공통 후속 개발 지침](../../roles/v07-followup/README.md)
- [현장 실행서](../../evaluation/scenario-b-field-runbook.md)
- [성능 검증 기술 문서](../../technical/2026-12-05/backend-concurrent-workload.md)

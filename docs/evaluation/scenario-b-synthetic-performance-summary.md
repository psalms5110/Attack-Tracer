# Scenario B — 합성 성능 검증 종합 보고서

기준 #154 `463d2cfd2ec752ecabdba813b975113d5e1bb059`, 2026-11-27 KST. [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220327/job/140570756686), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46018220342) 성공. 608개 unit test. 정확한 기준 head의 PERF_DET001_LAZY / PERF_RECON_WEB 로그 중앙값을 사용하며 서로 다른 runner의 측정값을 직접 비교하지 않는다. Linux x86_64, Python 3.11.18, 논리 CPU 2개, 3 samples, 1 warmup, GC 및 출력 비교는 측정 밖. 합성 Event, 실제 침해 정답이나 운영 처리량 아님.

## DET-001 — 3자 비교 (ms)

| Events | Workload | Original | Eager | Lazy | Reduction vs original % | Reduction vs eager % |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 | dense_single_port | 2.498 | 1.205 | 1.226 | 50.90 | -1.76 |
| 128 | dense_four_ports | 1.667 | 1.926 | 1.588 | 4.70 | 17.54 |
| 128 | isolated_groups | 1.353 | 1.247 | 1.256 | 7.14 | -0.75 |
| 128 | separated_port_windows | 1.594 | 1.424 | 1.424 | 10.66 | -0.04 |
| 128 | mixed_positive_negative | 1.804 | 1.710 | 1.624 | 9.98 | 5.05 |
| 512 | dense_single_port | 25.656 | 4.723 | 4.764 | 81.43 | -0.87 |
| 512 | dense_four_ports | 6.176 | 7.062 | 6.221 | -0.73 | 11.90 |
| 512 | isolated_groups | 5.216 | 4.793 | 4.877 | 6.49 | -1.76 |
| 512 | separated_port_windows | 10.573 | 5.540 | 5.655 | 46.52 | -2.08 |
| 512 | mixed_positive_negative | 10.749 | 6.241 | 6.112 | 43.14 | 2.07 |
| 2048 | dense_single_port | 360.900 | 18.355 | 18.658 | 94.83 | -1.65 |
| 2048 | dense_four_ports | 24.160 | 27.357 | 23.962 | 0.82 | 12.41 |
| 2048 | isolated_groups | 20.764 | 19.037 | 19.322 | 6.95 | -1.49 |
| 2048 | separated_port_windows | 109.959 | 21.496 | 21.695 | 80.27 | -0.93 |
| 2048 | mixed_positive_negative | 108.341 | 24.584 | 24.070 | 77.78 | 2.09 |

최대 규모 단일 포트 19.34배, 혼합 4.50배 향상. 512 four-port는 원본 대비 0.73% 느리며, 2048 four-port는 eager 대비 12.41% 감소. Eager 대비 음성 유형에 작은 overhead가 남는다. 최악의 greedy O(n²) 경로는 여전히 가능하다.

## Recon-Web — 동일 기준 재측정 (ms)

| Candidates each | Workload | Reference | Indexed | Reduction % |
| ---: | --- | ---: | ---: | ---: |
| 1 | dense_competing | 0.336 | 0.374 | -11.49 |
| 1 | partitioned_unique | 0.289 | 0.501 | -73.61 |
| 16 | dense_competing | 3.102 | 2.893 | 6.75 |
| 16 | partitioned_unique | 2.978 | 2.995 | -0.58 |
| 64 | dense_competing | 14.794 | 10.716 | 27.56 |
| 64 | partitioned_unique | 11.244 | 11.247 | -0.02 |
| 128 | dense_competing | 39.245 | 21.326 | 45.66 |
| 128 | partitioned_unique | 22.823 | 22.203 | 2.72 |

128×128 dense 45.66% 감소. #153 corrected head의 독립 runner에서는 49.95% 감소였으며 서로 다른 환경 수치로 개선율을 합치지 않는다. 한 개 후보 등 일부 소규모에서 느려짐. 결과 동일성 확인, matching stage만 선형 저장량으로 개선. validation/replay 비용 포함한 측정.

## 해석 및 남은 측정

개선율은 100×(1−T_after/T_before), 속도 향상은 T_before/T_after. 3개 sample은 tail latency 추정이나 SLA에 부족하며 작은 차이의 통계적 유의성은 평가하지 않음. Python allocation/RSS, DB transaction/API latency, high-density full pipeline 및 실제 Lab은 별도. #151 fixed RAW/Mapping 및 stage baseline, #152 paired, #153 실패 및 수정, #154 lazy 기록을 보존한다. 상세: [기초 측정](../technical/2026-11-27/scenario-b-stage-performance-baseline.md), [DET-001](../technical/2026-11-27/scenario-b-det001-window-optimization.md), [Recon-Web](../technical/2026-11-27/scenario-b-recon-web-index-optimization.md), [Lazy](../technical/2026-11-27/scenario-b-det001-lazy-bound.md).
## 후속 Database/API 측정 (Phase 07-G2)

[격리 PostgreSQL 및 ASGI API 성능 설계](../technical/2026-11-28/scenario-b-db-api-performance.md) 추가. 실제 mapping insert/replay readback, repository와 ASGI read latency, SQL cursor 실행 수 측정. 신규 CI 측정 대기; 네트워크 지연/운영 SLA와 구분.

#156 initial dedicated benchmark failed during response guard validation, while existing Quality/DB/API/Chromium succeeded. No aggregate measurements emitted. See [failure/correction](../technical/2026-11-28/scenario-b-db-api-performance.md#initial-ci-failure-and-guard-correction--156); corrected CI pending.

## #156 corrected DB/API baseline

[Measured DB/API baseline](../technical/2026-11-28/scenario-b-db-api-performance.md#corrected-baseline-measured--156): 32 Incidents, 128 Detections, 256 Events; Detection page100 209.906ms/202 SQL cursor executions; Incident page100 (32 returned) 170.857ms/226 executions; Mapping insert/readback population 8→32 92.116/80.714ms, 30/9 executions. All 54 read operation results in linked record. New [batch page proposal](../technical/2026-11-28/scenario-b-batch-page-optimization.md) paired measurement pending.

## #157 Batch page performance

[Paired page results](../technical/2026-11-28/scenario-b-batch-page-optimization.md#verified-paired-results--157) all CI passed. At max tier Detection100 129.859→16.580ms (202→3 SQL), Incident32 106.073→19.169ms (226→6 SQL). Smaller/empty regressions retained. [Detail and Timeline follow-up](../technical/2026-11-28/scenario-b-batch-detail-optimization.md) new CI pending.

## #158 Detail / Timeline results

[Verified paired details](../technical/2026-11-28/scenario-b-batch-detail-optimization.md#verified-paired-results--158), CI 3종 성공. 32 Incidents에서 Timeline 10.452→5.561ms (14→6 SQL), Incident detail 5.554→4.970ms (7→5), Path 6.021→5.436ms (8→6). 모든 9개 비교는 연결 문서에 기록. 실제 환경 정확도 및 운영 SLA와 구분. [종합 검증·인수 보고서](scenario-b-consolidated-validation-20261128.md).

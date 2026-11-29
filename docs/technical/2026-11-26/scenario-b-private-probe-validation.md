# Development Log — 2026-11-26 비공개 정상 관측 5파일 개별 검증 CLI

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 비공개 정상 관측 5파일 개별 검증 CLI |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #128](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128) · [`338471e`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/338471e32f394895bc81814374a936827f6ba3c3) |
| Base | `fix/auditd-enriched-compatibility-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

기존 비공개 정상 probe의 원본 무결성과 정규화·탐지 가능성을 개별 확인할 수 있게 한다.

## 3. Work Performed

고정된 5개 파일의 digest/정규화/규칙 결과를 제한적으로 집계하는 도구를 추가했다. 별도 partition과 검토된 identity/endpoint를 유지하고 네 합성 회귀를 작성했다.

2026-11-26 KST. Parent #127 `089f6fa4a8dfd639e876863dfb61d993a4d98571` CI passed: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479565), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479408), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45734479501).

The operator preserved five independent benign probe files and their SHA256SUMS. This read-only tool is specific to that export shape (29 physical lines). Expected normalized counts: nginx inbound 1, Suricata inbound 4, Suricata outbound 3, audit host 2, audit outbound 0. Expected audit outside projection 12/7. Rules run per source/probe partition; expected DET-001/002=0, DET-003/004=1. These are rule matches, not malicious ground truth. No correlation, review manifest, Incident or database operation. Socket/connect remain outside projection.

### Private execution

Use approved isolated checkout with Python 3.10+ and existing project jsonschema dependency. Verify exact commit. Copy the original five files and SHA256SUMS via approved private SSH if needed, to owner-only directory outside Git; chmod 600 on files and 700 on directory. Original AWS absolute paths in checksum manifest are used only as basenames; never opened by the validator. Require exact five names, private regular single-link files (up to 1 MiB each), explicit host/EUID and outbound sensor endpoint, check original hashes before/after read. Not authentication, completeness, or adversarial race protection. No output files. Stdout aggregate counts, known check booleans and delay only; exit 0 expected probe results, 3 needs attention, 2 invalid/unreadable input. Ingestion/schema errors block detection counts. Preserve private originals, don't upload to GitHub.

From repository root:
```bash
PYTHONPATH=backend:detection-correlation python3 -m detection_engine.scenario_b_probe_validation \
  --evidence-dir "$PROBE_DIR" --auditd-host "$AUDITD_HOST" \
  --service-euid "$SERVICE_EUID" --internal-ip "$SENSOR_SRC" \
  --external-ip "$SENSOR_DST" --port "$PROBE_PORT"
```

Four synthetic regression methods: shape and private output, checksum/permissions, parse errors and CLI attention, wrong endpoint. Actual preserved evidence not available to GitHub or this development session; operator execution and new CI pending. Do not combine historical probes or fabricate reviewed links. Next: actual aggregate results, remediation if needed, separate full Run with independent evidence.

### Operator-reported execution result (2026-11-26 KST)

#128 exact head `338471e` CI both passed. On Kali, the operator reported exit 0 and expected_probe_results against the preserved five real private exports. See [real probe results](scenario-b-real-probe-results.md) for aggregate counts, provenance and limitations. The earlier pending statement above describes the initial PR state. No full Run correlation or independent ground truth.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45735847431](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847431) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45735847413](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45735847413) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #128 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

서로 다른 probe를 하나의 chain으로 결합하지 않으며 결과를 공개하거나 DB에 저장하지 않는다.

## 7. Next Steps & Dependencies

실제 보존 자료를 운영자가 실행해 별도 확인한다.

## 8. References

- [PR #128 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/128)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/338471e32f394895bc81814374a936827f6ba3c3)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-private-probe-validation.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)


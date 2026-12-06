# BASE-001 offline consistency checker

> v0.7 integrated candidate update (2026-12-05): restores the missing implementation and regression tests from historical PR #20 with conservative unique matching and fixed diagnostics. The checker refuses ambiguous candidate assignments instead of selecting the closest record. It checks the committed sanitized BASE-001 sample only; no new live evidence or independent labels. Exact new CI pending. The historical note below remains a record of the earlier documentation-only integration.

> **문서 통합 주석 (2026-11-25 KST):** [PR #20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/333f9b050617cb1e9f0cc4d391ef04c0071ebf65/lab/tools/README.md)를 보존한다. 이번 문서 통합에서는 해당 초기 코드의 실행이나 CI를 재검증하지 않았다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 초기 BASE-001 검사기 제안이다. 아래 예상 출력은 실측 결과가 아니며 현재 main에 검사기가 존재한다는 뜻도 아니다.


Checks the existing sanitized BASE-001 Nginx access log, Suricata EVE HTTP log, and experiment Ground Truth CSV without network access or external Python packages.

Run from the repository root (Python 3.10+):

```bash
python3 lab/tools/verify_baseline.py
python3 -m unittest discover -s lab/tools -p 'test_*.py' -v
```

Expected on the committed BASE-001 dataset: **9 Ground Truth rows, 9 Nginx access entries, 9 Suricata HTTP entries, PASS**. The script reports any unmatched/missing/extra records or HTTP status disagreement. It does not modify logs or connect to AWS.

Optional inputs (use only sanitized logs before sharing them):

```bash
python3 lab/tools/verify_baseline.py \
  --ground-truth lab/scenarios/baseline/ground-truth.csv \
  --nginx lab/samples/nginx/baseline-001.log \
  --suricata lab/samples/suricata/baseline-001.jsonl \
  --tolerance-seconds 2
```

**Matching rules:** HTTP method and original raw URL path/query must match the Ground Truth exactly. Timestamps must be within the configured tolerance of each recorded Ground Truth time (default 2 seconds, since Nginx and Suricata record times at different precision/observation points). Each recorded action and observed event must have a unique mutual candidate within the tolerance; ambiguous assignments fail rather than choosing the nearest or first observation. Each input HTTP event may match at most one recorded action. The two log sources' HTTP status codes must agree for the action. Other EVE event types (such as `alert`, `flow`, `fileinfo`) are counted as ignored, not interpreted as HTTP requests. Duplicate legitimate requests need distinct Ground Truth rows to avoid "extra" results.

**Exit codes:** `0` means all checks passed, `1` means mismatches were found, and `2` means an input file/format/configuration error.

**Limitations:** This is a *consistency test*, not an attack detector. Neither HTTP 200 nor a matched Nginx/Suricata record proves exploitation, identical application sessions, or a causal link. BASE-001 is a small normal-traffic sample. The timestamp tolerance is a validation aid, not a universal event correlation rule. This tool is intentionally scoped to BASE-001; don't apply its normal-only Ground Truth assumptions to the attack scenarios without adapting the validator.

## WEB candidate export

The restored historical exporter has separate offline tests and a private-input contract in [WEB-EXPORT.md](WEB-EXPORT.md). It does not retrieve historical originals, execute experiments, or establish Ground Truth.

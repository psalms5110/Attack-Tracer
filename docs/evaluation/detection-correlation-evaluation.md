# Detection / Correlation 정량 평가 준비 v0.1

> **문서 통합 주석 (2026-11-25 KST):** [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e42c0d753f9afd4341e599b0a93a1626dcb17b22/docs/evaluation/detection-correlation-evaluation.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45371890375)는 성공했으나 구현 코드는 아직 main에 병합되지 않았다. 아래 본문의 상태·실행 예시·후속 작업은 작성 당시 해당 PR 기준이며, main에서 바로 실행할 수 있다는 뜻이 아니다. 평가 계산과 Offline Report CLI의 원래 대상은 DET-001, DET-002, CORR-RECON-WEB에 한정된다. 실제 평가 및 DET-003/004 평가 도구 확장은 별도다. [최신 검증 기준선](../history/project-status-2026-11-25.md).


작성일: 2026-11-23  
상태: 순수 계산 모듈 및 합성 테스트 구현 / 실측 Ground Truth 기반 성능 평가 **미실시**

## 1. 목적

탐지 결과의 생성 성공과 규칙의 정확도를 구분한다. DET-001(포트 Fan-out), DET-002(제한된 DVWA HTTP 입력), Recon→Web Correlation은 이미 초기 후보를 생성하지만, 이것만으로 정상 환경에서의 오탐률이나 실제 연관 관계의 누락률을 알 수 없다.

`detection_engine/evaluation.py`는 독립적으로 레이블링한 판정 기회(case)마다 실제 정답과 엔진 판정을 비교해 confusion matrix와 지표를 계산한다. 이 모듈 자체는 로그·증거·DB를 읽거나 Ground Truth를 만들지 않는다.

## 2. 평가 단위와 레이블 정책

실제 시험 전에 다음 사항을 고정해야 한다.

- **판정 단위**: 특정 Rule의 한 번의 관측 기회 또는 특정 Run 안의 Correlation 판정 기회. 한 Event, 한 Detection, 한 Incident가 항상 동일한 평가 단위는 아니다.
- **실제 레이블**(`actual_positive`): Lab 운영자와 분석자가 실험 계획·정상/공격 행위·Run 경계·시각·원본 증거를 바탕으로 검토해 지정한다. 엔진 결과나 `candidate` 상태를 정답으로 쓰지 않는다.
- **예측 레이블**(`predicted_positive`): 사전에 고정한 규칙 버전과 임계값을 적용해 후보가 생성됐는지 여부로 표시한다.
- **범위**: 탐지(DET-001/002)와 Correlation의 지표를 섞지 않고 각각 평가한다. Nginx와 Suricata가 동일 HTTP 요청을 관측한 경우, 평가 단위를 요청으로 정의했다면 별개 공격 두 건으로 중복 집계하지 않는다.
- **유효성**: 원본·Ground Truth·Run 범위가 불명확한 사례는 임의로 음성(TN)으로 처리하지 않는다. 유효한 레이블을 확보하지 못한 사례는 별도의 **평가 제외 건수**로 기록해야 한다.

`identity_mapping_checked=True` 같은 Manifest 표시는 외부 검토 주장일 뿐 진위에 대한 독립 인증이 아니다. 외부 자료를 검토하지 않고 긍정 레이블을 자동 생성하면 안 된다.

## 3. 입력과 반환 계약

함수: `evaluate_binary_cases(cases)`

각 Case는 정확히 세 필드를 갖는다.

```python
{
    "case_id": "synthetic_case_1",
    "actual_positive": True,
    "predicted_positive": False,
}
```

- `case_id`: 중복 없는 비어 있지 않은 문자열. 개인 IP·계정·원본 파일 경로·실험 비밀값을 넣지 않는다.
- `actual_positive`, `predicted_positive`: 반드시 Python `bool` (`True` / `False`).
- 빈 입력, 중복 Case ID, 필드 누락/추가, 비정상 자료형은 오류로 거부한다.
- 반환값은 집계값만 포함하며, Case ID나 Raw Evidence를 출력하지 않는다. 모듈은 파일 저장·로그 출력·네트워크 요청을 하지 않는다.

## 4. 지표 정의

| 지표 | 계산 | 의미 |
|---|---|---|
| TP | 실제 양성 ∩ 예측 양성 | 탐지·연관 후보를 제대로 반환한 건 |
| FP | 실제 음성 ∩ 예측 양성 | 불필요한 탐지·연관 후보 |
| TN | 실제 음성 ∩ 예측 음성 | 후보가 생성되지 않아야 할 사례 |
| FN | 실제 양성 ∩ 예측 음성 | 놓친 사례 |
| Precision | TP / (TP + FP) | 후보 중 실제 양성 비율 |
| Recall | TP / (TP + FN) | 실제 양성 중 후보를 찾은 비율 |
| F1 | Precision·Recall 조화평균 | 두 지표의 균형 |
| False Positive Rate | FP / (FP + TN) | 실제 음성 중 잘못 후보가 된 비율 |
| False Negative Rate | FN / (FN + TP) | 실제 양성 중 놓친 비율 |

분모가 0인 경우 해당 비율은 `None`으로 반환한다. Precision 또는 Recall이 정의되지 않으면 F1도 `None`이다. 둘 다 정의되고 0이면 F1은 `0.0`이다. `None`을 100%나 실제 관측값 0%로 바꿔 보고하지 않는다.

## 5. 합성 검증 사례

`tests/test_evaluation.py`는 실측값이 아닌 **의도적으로 부여한 예시 정답**으로 계산과 연동을 검증한다.

| 합성 Case | 주어진 정답(가정) | Recon→Web Gate 결과 | 해석 |
|---|---|---|---|
| 동일 Run, 동일 Endpoints, 기준 시간창 내 | 양성 | 후보 | TP 예시 |
| 같은 관측 형태지만 사전에 승인된 관리 점검 | 음성 | 후보 | FP 예시 |
| Web 요청의 Source IP가 다름 | 음성 | 후보 없음 | TN 예시 |
| Web 요청이 Recon보다 먼저 관측됨 | 음성 | 후보 없음 | TN 예시 |
| 외부에서 관련성이 확인됐다고 가정한 지연 Web | 양성 | 시간창 초과로 후보 없음 | FN 예시 |

동일한 관측 필드라도 정답을 다르게 둘 수 있는 경우는 실제 상황에서 외부 Ground Truth가 왜 필요한지 보여주는 교육용 반례다. 위 레이블 자체는 현실의 정답을 증명하지 않는다. 위 다섯 건에 대해 나오는 Precision·Recall·F1 등 숫자는 **테스트 장치의 산술 검증용이며 프로젝트 정확도·성능 지표로 발표해서는 안 된다.**

검증된 Manifest 없이 결과가 `[]`인 경우는 신뢰할 수 있는 평가 입력이 부족한 상태다. 이것만으로 TN으로 집계하거나 규칙의 실제 FN이라고 단정하지 않는다.

## 6. 실행 및 검증

프로젝트 루트:

```bash
PYTHONPATH=detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -p 'test_evaluation.py' -v
```

전체 Detection CI도 계속 실행한다.

```bash
PYTHONPATH=backend:detection-correlation python3 -m unittest discover \
  -s detection-correlation/tests -v
```

실행 성공·실패 여부는 GitHub Actions 결과 또는 실제 로컬 출력으로만 판단한다. 코드가 존재한다는 이유만으로 실행 검증을 통과했다고 주장하지 않는다.

## 7. 실제 Lab 평가의 선행 작업

1. Lab 담당자와 테스트 범위·평가 단위·정상/공격/Noise 비율·정답 판정자를 확정한다.
2. 독립된 Run의 원본·정제본과 Ground Truth를 대조하고 시간·ID 관계 및 수집 누락을 검토한다.
3. 정상 관리자 포트 점검, HTTP 특수문자 정상 입력, 혼합 트래픽, 분리된 Run, 시간창 전후, 다중 후보 등 반례를 포함한다.
4. 평가 대상 Rule·시간창을 평가 전에 고정하고, 조정 결과는 다른 검증 세트에서 확인한다.
5. 유효 레이블을 확보한 사례에 대해서만 집계를 만들고, 제외·실패·판정 보류 건수를 따로 기록한다.
6. Rule별 결과와 Correlation 결과를 분리하고 정답 생성 방법·표본 크기·유형별 한계를 함께 보고한다.

실측 결과는 현재 비공개 Kali/Lab 위치에서 관리한다. 실제 IP, 민감 URI, Cookie, Session, Raw Log, 내부 대응표 등은 GitHub에 올리지 않는다.

## 8. 현재 완료/미완료

- 구현: 집계 모듈과 입력 검증, 정해진 합성 Case로 End-to-End 집계 테스트
- 미완료: 실제 레이블 파일 형식 합의, 실측 정량 평가, Threshold 최적화, 일반화 주장, 실제 Incident DB/API 연동
- 기존 탐지·상관분석 Rule과 PostgreSQL 저장 구조: 변경하지 않음


## 9. Offline 평가 리포트 CLI (2026-11-24)

Kali나 PostgreSQL 없이 검토자가 작성한 JSON 판정표를 입력해 Rule/Correlation별 집계를 얻는다. 아래는 합성 데이터 입력 형식 예시이며, 실제 Ground Truth나 측정 성과가 아니다.

```json
{
  "schema_version": "1.0",
  "dataset_kind": "synthetic",
  "cases": [
    {"target":"DET-001","case_id":"demo-1","status":"evaluated","actual_positive":true,"predicted_positive":true},
    {"target":"DET-002","case_id":"demo-2","status":"excluded","reason":"ground_truth_unverified"}
  ]
}
```

```bash
PYTHONPATH=detection-correlation python3 -m detection_engine.evaluation_report /path/to/private/evaluation.json
```

- 입력은 UTF-8 JSON (최대 2 MiB). `-`를 주면 stdin으로 읽는다. JSON 중복 키와 비표준 상수는 거부한다.
- 대상은 `DET-001`, `DET-002`, `CORR-RECON-WEB`로 분리. 동일 Case ID를 다른 대상에서 쓰는 것은 허용하되 대상 내부 중복은 거부한다.
- 평가 행은 `status=evaluated`와 두 bool 레이블만 허용한다. 평가 제외 행은 `status=excluded`와 이유 코드만 허용한다. 제외 건수는 분모에 들어가지 않는다.
- 제외 이유: `ground_truth_unverified`, `run_boundary_unknown`, `missing_evidence`, `execution_failed`, `out_of_scope`. 평가 대상이 없거나 모두 제외된 Rule의 metrics는 null.
- 출력은 대상별 전체/평가/제외 건수, 제외 이유별 집계, 혼동행렬·지표. 대상 간 통합 정확도를 계산하지 않으며, Case ID나 원본 로그를 출력하지 않는다.
- `dataset_kind=lab_reviewed`는 입력 작성자의 주장일 뿐이며 도구가 증거 진위를 검증하지 않는다. `provenance_verified_by_tool=false`를 항상 반환한다. 실제 평가에 사용하려면 독립 Ground Truth와 규칙 버전·실험 조건을 별도 검토·보관해야 한다.
- 읽기 오류·계약 위반 시 종료 코드 2와 일반 오류 문구를 출력한다. 실제 자료는 Git에 넣지 않는다. 합성 CLI 테스트는 평가 도구 동작을 검증할 뿐 실제 탐지 정확도를 입증하지 않는다.

## 10. Full Scenario B 평가 대상 확장 (Draft #107)

[PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음.

1.1은 기존 세 대상에 DET-003/004, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 추가한다. 레이블/제외 행의 기존 필드 계약은 동일하다. 전체 후보는 독립적인 Run별 평가 단위이며 개별 관계 정확도를 합산하지 않는다. [실측 인수 절차 및 입력 양식](scenario-b-lab-handoff.md).

## 11. 검토 CSV 입력 (Draft #108)

[PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)은 기존 1.1 집계 모듈을 재사용하며 별도 JSON 파일을 작성할 필요 없이 검토된 판정표를 집계한다. 이전 JSON 계약과 계산식은 그대로 유지. [입력 양식과 실행법](scenario-b-lab-handoff.md#7-csv-직접-평가-후속-draft-108). 실제 정답 및 예측은 자동 생성하지 않는다.

## 12. Exact opportunity prediction matching (Draft #111)

[PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111)은 한 reviewed Run의 독립 사례에 대해 exact Event references와 방향을 이용해 예측을 산출하고 기존 1.1 계산 모듈로 전달한다. 대상별 미대응 예측을 보고하고 해당 metrics를 null로 보류한다. 자동 매칭 대상은 관측된 Event 단위이며 HTTP 요청 중복 제거, 여러 Run 통합, 관측 누락 및 비지원 범위의 평가 자동화는 포함하지 않는다. [상세 계약](scenario-b-prediction-matching.md).

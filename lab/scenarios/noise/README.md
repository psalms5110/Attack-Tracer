# NOISE traffic generator — safe lab usage

> **문서 통합 주석 (2026-11-25 KST):** [PR #13](https://github.com/psalms5110/2026-fall-semester-capstone/pull/13)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/15df3970534f5051ff048cec20505ecfc2e5db19/lab/scenarios/noise/README.md)를 보존한다. 이번 문서 통합에서는 해당 초기 코드의 실행이나 CI를 재검증하지 않았다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 초기 NOISE 도구의 역사적 사용 안내다. 현행 코드·CLI 옵션을 확인하고 담당자 승인 전 실행하지 않는다.


이 디렉터리는 승인된 격리 Lab에서 정상 HTTP GET 요청을 반복 생성하기 위한 도구와 과거 실험 기록을 포함한다.

## 실행 전 확인

- AWS Lab 및 Tailscale 접속 상태와 대상이 팀 소유 테스트 서버인지 확인한다.
- Python 환경에 `requests`를 설치한다 (예: 가상환경에서 `python -m pip install requests`).
- 기본 대상 주소는 코드에 넣지 않는다. 현재 주소는 실행자가 직접 전달한다.

```bash
python lab/scenarios/noise/noise_generator.py --target-url http://<LAB_HOST> --count 10
```

또는 `LAB_TARGET_URL` 환경변수를 설정하고 `--target-url`을 생략할 수 있다.

기본 요청 수는 60회(최대 500회), 요청 사이 대기 시간은 0.5~2초이다. 트래픽 양을 늘리기 전에 Lab 담당자와 합의한다. 웹 페이지 접근은 HTTP 404/403 등 오류 응답을 포함할 수 있으며, 그런 응답 자체가 프로그램 실패 또는 공격 판정은 아니다. 생성기에서 선택하는 경로 중 일부는 실습 환경에 없을 수 있다.

## 저장 결과와 증거 구분

- 매 실행마다 `NOISE-YYYYMMDDTHHMMSSffffffZ` 형식의 고유 `run_id`를 생성한다.
- `lab/runs/<run_id>.csv`에 요청 단위 시각(UTC), 경로, 클라이언트 관찰 HTTP 상태 또는 오류 유형을 저장한다.
- `lab/runs/`는 Git 커밋 대상에서 제외한다. IP/도메인 등 내부 환경 정보가 실행 로그로 남을 수 있다.
- 결과 파일은 클라이언트 측 **요청 시도 기록**이다. Nginx·Suricata의 실제 수집 성공을 증명하지 않으며, 자동 생성된 `expected_label=benign`은 실제 센서 판정이 아니라 실험 의도이다.
- 서버의 원본 기록과 요청별로 대조·익명화한 후 공유용 Ground Truth를 별도로 확정한다.

## 과거 기록 호환성

기존 [ground-truth.csv](ground-truth.csv)는 2026-10-26의 요청 60회 실행을 요약한 과거 기록으로, 형식과 식별자 값을 임의로 변경하지 않았다. 별도로 [10월 24일 UTC의 실험 기록](../kali-validation-2026-10-25/README.md)에도 `NOISE-001`이 사용된다. 두 기록은 같은 실행을 뜻하지 않는다.

과거 기록에는 `run_id`가 겹치므로, 기존 파일을 무작정 결합해 한 실행으로 취급하면 안 된다. 신규 실행부터 고유 식별자를 사용하고, 과거 데이터는 팀 리뷰를 통해 별도 마이그레이션/매핑 방식을 결정한다.

Ground Truth는 [Telemetry/Lab 담당 가이드](../../../docs/roles/telemetry-lab-guide.md)의 표준 초안을 참고하되, BASE-001과 기존 NOISE 기록은 CSV 헤더가 서로 다르다. 다음 단계에서 팀 합의로 공통 스키마를 확정해야 한다.

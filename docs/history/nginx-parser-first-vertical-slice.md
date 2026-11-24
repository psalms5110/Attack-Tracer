# Backend / Data — Nginx Parser (first vertical slice)

> **문서 통합 주석 (2026-11-25 KST):** [PR #14](https://github.com/psalms5110/2026-fall-semester-capstone/pull/14)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/93c149d10187f7d3a1421a9b954b743f759e0daf/backend/README.md)를 보존한다. 이번 문서 통합에서는 해당 초기 코드의 실행이나 CI를 재검증하지 않았다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 초기 Nginx Parser의 역사적 README다. 기존 main Backend README를 대체하지 않으며 옛 import 경로·ID 정책·실행 예시는 현재 코드에 적용하지 않는다. 현재 실행은 [Backend README](../../backend/README.md)를 따른다.


현재 구현 범위는 `BASE-001` Nginx Access Log를 Common Event Schema v0.1.0 JSONL로 변환하는 오프라인 Parser다. PostgreSQL 저장, API, 탐지 및 Correlation은 아직 구현하지 않았다.

## 사용 방법

저장소 루트에서 실행한다. Parser 자체는 Python 표준 라이브러리만 필요하다.

```bash
python -m backend.parsers.nginx lab/samples/nginx/baseline-001.log --source-id BASE-001 -o base001-events.jsonl
```

`base001-events.jsonl` 파일에 이벤트가 한 줄에 하나씩 기록된다. `-o`를 생략하면 표준 출력으로 표시한다. 실제 로컬 로그를 사용할 때는 원본을 유지하고, 공개되지 않는 안전한 경로에서 실행한다.

절대 경로의 원본 로그를 전달한다면, 서버의 실제 파일 경로가 Event의 `raw_ref`에 노출되지 않도록 `--record-path`에 별도의 논리적 증거 식별 경로를 지정해야 한다. 예를 들어 `--record-path samples/nginx/experiment-001.log`를 사용할 수 있다.

## 테스트

JSON Schema까지 검증하려면 별도 개발 환경에 `jsonschema`를 설치한다.

```bash
python -m pip install -r backend/requirements-dev.txt
python -m unittest discover -s backend/tests -p 'test_*.py' -v
```

테스트는 현재 저장소에 있는 `BASE-001` 샘플 9건과 Ground Truth의 HTTP 메서드·경로·시각을 대조하고, 공통 Event Schema 검증 및 예외·익명화 동작을 확인한다. 테스트 수행에 네트워크 접속이나 AWS 서버 연결은 필요하지 않다.

## 변환 원칙 및 제약

- 지원 입력: 현재 프로젝트 Nginx의 `combined` + `Session`, `X_Forwarded_For`, `Req_Time` 등의 후행 필드를 가진 Access Log와 일반 `combined` 형식.
- Nginx 타임존을 UTC `Z`로 변환하고 HTTP 메서드·URI·상태 코드, `remote_addr`, `remote_user`(있을 때만), `request_time_seconds`, `body_bytes_sent`를 추출한다.
- 증거 추적을 위해 `raw_ref.source_id`와 `raw_ref.record_locator`(파일 식별자 및 줄 번호)를 생성한다. `event_id`는 실험 ID·기록 위치·원본 줄을 기반으로 한 결정적 해시이며 데이터셋/입력 위치 변경 시 달라질 수 있다. 저장소 통합 ID 정책은 추가 합의가 필요하다.
- Nginx에서 확인할 수 없는 `host`, `process`, `src_port`, `dst_ip`, `dst_port`는 `null`로 둔다. 기본 접근 로그의 POST 본문을 복원했다고 주장하지 않는다.
- 원본 줄, Referrer, User-Agent, Session ID, X-Forwarded-For 값은 이벤트 JSON에 포함하지 않는다. 일반적인 비밀정보 Query Key의 값은 `REDACTED`로 바꾼다. 단, 민감정보 탐지·익명화가 완전한 것은 아니므로 실제 로그와 결과 JSONL은 공개 전 별도 검토해야 한다.
- 지원하지 않는 형식이나 잘못된 줄은 조용히 무시하지 않고 오류 위치를 반환한다. Nginx의 다양한 사용자 지정 `log_format`은 검증 후 별도 Parser 또는 형식 설정으로 확장해야 한다.
- 정상 이벤트를 보안 사고로 판정하거나 다른 로그와의 대응 관계를 자동으로 확정하지 않는다.

스키마 기준 문서: [`docs/specs/common-event-schema.md`](../specs/common-event-schema.md). 현재 v0.1 리뷰 초안이며 팀 합의에 따라 후속 수정 가능하다.

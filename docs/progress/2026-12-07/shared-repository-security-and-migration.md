# Development Log — 2026-12-07

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-07 KST |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Repository Security Audit, History Sanitization, Integrity Verification & Public Repository Migration |
| Status | Completed (로컬 정제·검증 및 신규 비공개 저장소 이전 범위) |
| Related Issue | N/A |
| Related PR / Commit | [정제된 main 기준](https://github.com/psalms5110/Attack-Tracer/commit/04aa0759aea3955c36e90f00708ef37e7088b5f3), [공개용 설치 문서 PR #1](https://github.com/psalms5110/Attack-Tracer/pull/1) |

## 2. Objective

캡스톤 프로젝트의 개발 결과를 Attack Tracer라는 독립 저장소에서 공개할 수 있도록 준비한다. 단순히 현재 작업 트리에서 민감 파일을 삭제하면 과거 커밋이나 PR 참조를 통해 이전 데이터가 남을 수 있으므로, 접근 가능한 Git 이력 전체를 감사 대상으로 삼는다.

기존 비공개 저장소와 협업 기록을 보존하고, 별도 로컬 복제본에서 민감정보를 정제한다. 의도된 삭제·치환 외의 파일 및 커밋 관계를 보존하며, 정제 이후 기능 회귀와 신규 저장소의 원격 무결성을 확인하는 것을 완료 조건으로 설정했다. 실제 공개 여부와 라이선스 결정은 별도 승인 사항이다.

## 3. Work Performed

### 3.1 Repository Security Audit

Kali Linux의 로컬 환경에서 원본 저장소를 mirror 방식으로 복제하고 Git 객체 무결성 및 참조 구성을 확인했다. 원본과 정제 작업용 복제본을 분리하고 정제 작업용 복제본의 원격 연결을 제거했다.

| 감사 범위 | 수량 |
| --- | ---: |
| 도달 가능한 커밋 | 951 |
| 일반 브랜치 | 181 |
| PR head 및 merge 참조 | 295 |
| 전체 참조 | 476 |
| 최초 Git Blob | 2,292 |
| UTF-8 텍스트 / 바이너리 분류 | 2,248 / 44 |

Git 이력의 diff 기반 Gitleaks 검사와 고유 Blob의 원문 추출 검사(파일명 대신 객체별로 검사)를 각각 수행했다. 최초 raw Blob 검사량은 약 31.45 MB였다. 두 검사에서 인증정보 패턴 검출은 0건이었다.

자동 검사의 한계를 보완하기 위해 Blob과 역사적 파일 경로의 대응 관계를 조사하고 바이너리, 절대 경로, 주소·계정번호 형태의 문자열, Git 작성자/커미터 이메일을 별도로 분류했다. IP나 숫자 형식의 일치 자체를 민감정보로 단정하지 않고 후보의 문맥을 검토했다. 인프라 후보의 최종 판단은 작업자 확인에 근거한다. 사용자 지정 개인정보 검색어 목록은 별도로 구성하지 않았으며, 해당 범주의 전수 검사를 통과했다는 뜻은 아니다.

### 3.2 History Sanitization

원본 복제본과 분리된 로컬 저장소에서 git-filter-repo를 사용해 두 차례에 걸쳐 이력을 재작성했다.

첫 단계에서는 제출용 문서, 불필요한 Python bytecode 및 공개 여부를 확인하지 않은 역사적 캡처 등 총 43개의 지정 Blob을 제거했다. 제출 자료 디렉터리는 역사적 경로 기준으로도 제거했다. 현재 UI에 필요한 리소스는 보존했다.

두 번째 단계에서는 확인된 개인 이메일 및 일부 사용자 식별 문자열을 치환하고, GitHub noreply 주소를 이용한 mailmap으로 개인 Gmail 작성자/커미터 메타데이터를 정제했다. 파일 본문과 커밋 메시지에도 지정된 문자열 치환을 적용했다.

핵심 옵션 및 작업 원칙:

- `--strip-blobs-with-ids`, 경로 필터 및 `--invert-paths`로 제거 범위를 지정했다.
- `--mailmap`, `--replace-text`, `--replace-message`로 메타데이터와 본문을 정제했다.
- `--prune-empty never`, `--prune-degenerate never`로 빈 커밋과 병합 관계가 불필요하게 축소되지 않도록 설정했다.
- 원격 연결이 없는 별도 작업 복제본에서만 재작성을 수행했다. 원본 저장소에는 force push를 하지 않았다.

Git의 커밋 ID는 트리, 부모, 메시지, 메타데이터 등에 의존하므로 이력 정제 후 기존 SHA 및 기존 서명은 그대로 유지되지 않는다. 보존 대상은 기존 커밋 ID 자체가 아니라 대응되는 커밋의 구조와 승인된 변경을 제외한 내용이다.

제거된 원문, 대상 객체 ID, 실제 주소, 개인정보 치환표, 원본 감사 보고서는 이 문서에 포함하지 않는다.

### 3.3 Integrity Verification & Regression Testing

정제 전후의 commit-map을 이용하여 전체 커밋을 대응시키고, 참조 집합 및 각 참조의 대상, 순서를 포함한 부모 관계를 비교했다. 각 커밋의 파일 트리에서 경로·모드·객체 유형·내용을 확인했다. 제거 대상과 지정 문자열 치환을 적용한 기대 결과 외의 차이를 별도로 계산했다.

검증 과정의 주요 Git 조회 명령은 `git rev-list --all --parents`, `git for-each-ref`, `git ls-tree -r -z`, `git cat-file --batch-all-objects`이다. 제거 대상 Blob의 잔존 여부와 지정 치환 문자열의 Blob 및 Commit 잔존 여부도 확인했다.

정제된 main을 새 작업 디렉터리로 clone하여 Detection/Correlation, Backend API·Parser·Normalizer·Ingestion 및 Lab 회귀 테스트를 실행했다. JSON Schema와 BASE-001 대응 검사도 별도로 수행했다. Frontend는 npm 의존성 설치, 테스트 체인, lint 및 Vite production build를 실행했다.

마지막으로 정제된 저장소의 모든 Blob을 임시 디렉터리로 추출해 Gitleaks raw scan을 재실행했으며, 현재 Markdown 문서에 제거된 문서 파일명을 참조하는 후보가 있는지 검사했다. 원격 연결은 추가하지 않았다.

### 3.4 Public Repository Migration

기존 비공개 저장소 자체의 공개 전환 대신 정제된 이력을 별도의 Attack-Tracer 저장소로 이전했다. 원본 PR, Issue, 과거 Actions 실행 기록은 신규 저장소로 복제하지 않았다.

| 이력 범위 (문서 수정 전 기준) | 커밋 수 |
| --- | ---: |
| 정제 복제본 전체 | 951 |
| 일반 브랜치에서 도달 가능 | 857 |
| main에서 도달 가능 | 723 |
| main 외 일반 브랜치에서만 추가 도달 가능 | 134 |
| PR 참조 등을 통해서만 추가 도달 가능 | 94 |

신규 저장소는 Private으로 생성하고 main ref만 명시적으로 push했다. `git push --mirror` 또는 원본 저장소에 대한 강제 갱신은 사용하지 않았다. 최초 push는 PAT의 workflow 권한 부족으로 거부됐고, 이후 저장소 쓰기 권한 오류도 발생했다. 대상 저장소 접근 범위와 Contents/Workflows 권한을 수정한 후 push에 성공했다. 인증정보 자체는 기록하지 않았다.

원격 main이 정제 기준과 일치하고 원본 main과 공개 상태가 유지되는 것을 GitHub 조회로 확인했다. 신규 저장소의 661개 파일 중 docs/ 파일 276개 및 docs/progress/ 파일 72개를 확인했다(이 기록 추가 전 기준).

README, USER_GUIDE, demo/README의 프로젝트 명칭과 설치 주소를 신규 저장소에 맞추고 원본 검증 기록과 정제 후 검증 범위를 구분했다. PR #1로 세 문서만 변경했으며 병합 후 Git tree가 검토한 후보와 일치했다. 신규 저장소의 Disposable Local Demo CI도 성공했다. 기존 기능 코드 및 Workflow 정의는 변경하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 최초 Git 객체 무결성 | 원본 복제본 fsck | Passed |
| 최초 Secret 검사 | Git history 및 2,292개 raw Blob 검사 | Passed (검출 0건) |
| 커밋 대응 및 참조 | 전체 951개 커밋, 476개 ref 대응 확인 | Passed |
| 부모 관계 | commit-map 기반 순서 포함 비교 | Passed |
| 파일 보존 | 전체 역사적 트리 및 예상 치환 내용 비교 | Passed (예상 외 변경 0건) |
| 지정 Blob 제거 | 대상 43개 잔존 검사 | Passed (0건 잔존) |
| 개인 Gmail 메타데이터 | 작성자/커미터 이메일 검사 | Passed (0건 잔존) |
| 지정 치환 문자열 | Blob 및 Commit 잔존 검사 | Passed (0건) |
| Detection / Correlation | Python unittest, 797 tests, 11.016 s | Passed (797/797) |
| Backend / Ingestion | pytest, 79 tests, 2.36 s, live PostgreSQL 제외 | Passed (79/79) |
| Lab | Python unittest, 31 tests, 0.027 s | Passed (31/31) |
| JSON 계약 | 예제 5개 및 정적 cross-reference | Passed |
| BASE-001 | Ground Truth 9건, Nginx 9건, Suricata HTTP 9건 및 상태 일치 | Passed (관측 대응 범위) |
| Frontend | npm test 이후 lint/build 실행, lint 3 warnings / 0 errors, Vite build 성공 | Passed (단위 테스트 수 미확인) |
| 최종 Git history Secret 검사 | 941 commits scanned, 약 29.15 MB, exit 0 | Passed (검출 0건) |
| 최종 raw Blob Secret 검사 | 2,248 Blobs, 약 27.81 MB, exit 0 | Passed (검출 0건) |
| 제거된 문서 파일명 참조 | 현재 main Markdown 후보 검사 | Passed (0건) |
| 원격 격리 및 이전 | 로컬 원격 없음, 지정 main push 및 원격 SHA 대조 | Passed |
| 인프라 후보 | 작업자 문맥 확인 | Passed (보고 기준) |
| 신규 저장소 Local Demo CI | PR #1 Disposable Local Demo | Passed |
| 전체 신규 CI / 실제 팀 DB / AWS 재실험 | 이번 정제 후 재수행하지 않음 | Not Tested |

Python 회귀 테스트 합계는 907개다. 로컬 수치와 결과는 작업자 터미널 출력 및 검사 결과 보고에 근거하며, 원격 SHA, 파일 트리, PR 및 신규 Local Demo CI 결과는 GitHub 조회를 통해 확인했다. Gitleaks가 출력한 history 스캔 커밋 수는 Git 그래프에서 계산한 전체 도달 가능 커밋 수와 구분한다. 정제된 검증 기준은 위 Related PR / Commit 항목에 연결했다.

## 5. Deliverables

- [Attack Tracer README](../../../README.md)
- [User Guide](../../../USER_GUIDE.md)
- [독립 합성 Local Demo](../../../demo/README.md)
- [문서 정비 PR #1](https://github.com/psalms5110/Attack-Tracer/pull/1)
- 원본 Private 저장소와 격리된 로컬 원본·정제 이력 (비공개 보존)
- 전체 Git 이력 감사, 민감정보 정제, 무결성 및 회귀 검증 결과의 공개 가능한 요약 (본 기록)

## 6. Issues & Limitations

- 초기 이력 재작성 도구의 fresh-clone 조건과 PAT 권한 오류를 해결했다. 원본 저장소를 변경하거나 보안 정책을 우회하기 위해 workflow 파일을 삭제하지 않았다.
- Gitleaks 검출 0건은 적용된 규칙과 검사 범위에서 검출이 없었다는 뜻이며, 모든 민감정보나 취약점의 부재를 보장하지 않는다. 사용자 지정 개인정보 검색어 전수 검사, 모든 바이너리의 내용 판독 및 모든 역사적 문서 링크의 유효성 확인은 수행하지 않았다.
- 현재 Markdown의 제거 파일명 후보 0건은 전체 링크 및 과거 스크린샷 참조 무결성을 보증하지 않는다. 기존 Private PR 및 SHA 링크는 역사적 근거로 남아 외부에서는 접근할 수 없을 수 있다.
- 신규 Actions 정의 6개를 검토했지만 모든 실행 로그·외부 의존성 취약점·전체 신규 CI를 독립 검증한 것은 아니다. React lint 경고 3건은 기능 변경 범위에 포함하지 않았다.
- 이전은 main 이력으로 한정했으며 기존 PR·Issue·Actions·나머지 브랜치는 신규 저장소로 이전하지 않았다.
- 합성 및 회귀 검증은 실제 동일 Run의 전체 공격 인과관계, 독립 Ground Truth 기반 탐지 정확도 또는 운영 배포 보안성을 증명하지 않는다.

## 7. Next Steps & Dependencies

정제 및 저장소 이전은 완료했다. 팀원 소스 공개 동의와 권리 확인을 전제로 신규 저장소의 공개 여부를 결정하며 라이선스는 별도로 확정한다. 이번 작업에서 사용한 임시 PAT는 작업 종료 후 폐기한다. 기존 원본과 민감한 감사 자료는 공개하지 않는다. 실제 공개 전환을 이 기록의 완료 범위에 포함하지 않는다.

## 8. References

- [기존 기능 통합 및 검증 범위](final-witness-and-integration.md)
- [프로젝트 최종 검증 현황](../../history/project-status-2026-12-07.md)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [git-filter-repo](https://github.com/newren/git-filter-repo)
- [Git rev-list](https://git-scm.com/docs/git-rev-list)
- [Git cat-file](https://git-scm.com/docs/git-cat-file)

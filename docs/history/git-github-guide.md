# Git / GitHub 협업 가이드

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 팀원 전원이 동일한 방식으로 Git과 GitHub를 사용하기 위한 공통 협업 가이드이다.

본 프로젝트는 4명이 서로 다른 영역을 담당하지만, 최종 결과물은 하나의 Repository에서 통합된다. 따라서 개인별 작업을 안전하게 분리하면서도 변경 이력과 기여 내용을 명확하게 남기고, 공통 구조에 영향을 주는 변경을 팀 단위로 검토할 수 있는 협업 방식이 필요하다.

본 문서는 GitHub를 처음 사용하는 팀원도 프로젝트 작업을 시작할 수 있도록 다음 내용을 포함한다.

```text
Git과 GitHub의 기본 개념
        ↓
Repository 접근 및 초기 설정
        ↓
Branch를 이용한 작업 분리
        ↓
Commit과 Push
        ↓
Pull Request와 Review
        ↓
main Merge
        ↓
다음 작업 시작
```

프로젝트에서는 복잡한 Git Flow보다 네 명이 이해하고 계속 지킬 수 있는 단순한 Workflow를 우선한다.

---

# 2. 프로젝트의 Git / GitHub 운영 원칙

본 프로젝트에서는 다음 원칙을 공통 규칙으로 사용한다.

```text
1. GitHub 계정은 팀원별로 각각 사용한다.

2. main Branch에서 직접 개발하지 않는다.

3. 작업을 시작할 때 최신 main에서 새로운 Task Branch를 만든다.

4. 하나의 Branch는 하나의 명확한 작업을 담당한다.

5. 의미 있는 변경 단위로 Commit한다.

6. 작업 결과는 자신의 Branch에 Push한다.

7. main 반영 전 Pull Request를 생성한다.

8. 다른 팀원의 Review를 거친 후 Merge한다.

9. 공통 Schema, Database, API, Correlation 등
   여러 역할에 영향을 주는 변경은 관련 담당자와 함께 검토한다.

10. Secret, Password, Token, Private Key, 실제 운영 Log 등은
    Repository에 Commit하지 않는다.
```

GitHub는 단순한 파일 백업 공간이 아니다.

본 프로젝트에서는 다음 역할을 함께 담당한다.

```text
소스 코드 관리
문서 관리
변경 이력 관리
팀원별 기여 기록
작업 검토
통합 관리
문제 및 작업 추적
```

---

# 3. Git과 GitHub의 차이

처음 사용할 때 가장 먼저 구분해야 하는 부분이다.

## 3.1 Git

Git은 컴퓨터에 설치하여 사용하는 Version Control System이다.

파일이 어떻게 변경되었는지 기록하고 이전 상태를 추적할 수 있게 한다.

```text
내 컴퓨터

Working Files
     ↓
Git
     ↓
Commit History
```

Git은 인터넷이 없어도 기본적인 Commit과 Branch 작업을 수행할 수 있다.

---

## 3.2 GitHub

GitHub는 Git Repository를 인터넷을 통해 공유하고 협업할 수 있도록 제공하는 서비스이다.

```text
팀원 A Local Repository ─┐
                         │
팀원 B Local Repository ─┼──→ GitHub Repository
                         │
팀원 C Local Repository ─┤
                         │
팀원 D Local Repository ─┘
```

즉,

```text
Git
→ 변경 이력을 관리하는 도구

GitHub
→ Git Repository를 공유하고 협업하는 공간
```

이라고 이해하면 된다.

---

# 4. 프로젝트에서 자주 사용하는 Git 용어

## Repository

프로젝트 파일과 Git 변경 이력을 포함하는 저장소이다.

본 프로젝트의 Repository는 다음과 같은 하나의 프로젝트 전체를 의미한다.

```text
2026-fall-semester-capstone/
```

---

## Local Repository

각 팀원의 컴퓨터에 존재하는 Repository이다.

```text
Kali
Ubuntu
Windows PC
macOS
```

등 각 환경에 Clone된 프로젝트가 Local Repository이다.

---

## Remote Repository

GitHub에 존재하는 공용 Repository이다.

Git에서는 일반적으로 이 Remote Repository의 이름을 `origin`이라고 부른다.

```text
Local Repository
      │
      │ push / pull
      ▼
origin
      │
      ▼
GitHub Repository
```

---

## Branch

프로젝트의 특정 상태에서 별도의 작업 공간을 만드는 기능이다.

예를 들어 `main`에 안정적인 프로젝트가 있다고 할 때 Nginx Parser를 개발하려면 다음과 같이 별도 Branch를 만든다.

```text
main
 │
 └─ feat/nginx-parser
```

`feat/nginx-parser`에서 작업하는 동안 `main`은 직접 변경되지 않는다.

---

## Commit

파일의 변경 내용을 Git History에 하나의 의미 있는 단위로 기록하는 것이다.

```text
파일 수정
  ↓
Commit
  ↓
변경 이력 생성
```

Commit은 단순한 저장 버튼이 아니라,

```text
누가
언제
무엇을
왜 변경했는가
```

를 추적하는 기록이다.

---

## Push

Local Repository의 Commit을 GitHub에 올리는 작업이다.

```text
Local Branch
    │
    │ git push
    ▼
GitHub Branch
```

---

## Pull

GitHub의 변경 내용을 Local Repository로 가져오는 작업이다.

```text
GitHub
   │
   │ git pull
   ▼
Local Repository
```

---

## Pull Request

작업 Branch의 변경 내용을 `main`에 반영하기 전에 팀원에게 검토를 요청하는 기능이다.

```text
Task Branch
     │
     ▼
Pull Request
     │
     ▼
Review
     │
     ▼
Merge
     │
     ▼
main
```

Pull Request를 줄여서 `PR`이라고 부른다.

---

## Merge

두 Branch의 변경 내용을 합치는 작업이다.

본 프로젝트에서는 일반적으로 Pull Request Review가 완료된 뒤 Task Branch를 `main`에 Merge한다.

---

# 5. Repository 기본 구성

프로젝트 전체 Repository는 역할별 작업과 공통 문서를 분리하여 관리한다.

권장 구조는 다음과 같다.

```text
2026-fall-semester-capstone/
│
├─ README.md
├─ .gitignore
│
├─ .github/
│  └─ pull_request_template.md
│
├─ docs/
│  ├─ project-overview.md
│  ├─ scope.md
│  ├─ git-github-guide.md
│  │
│  └─ roles/
│     ├─ telemetry-lab-guide.md
│     ├─ backend-data-guide.md
│     ├─ detection-correlation-guide.md
│     └─ frontend-visualization-guide.md
│
├─ lab/
│
├─ backend/
│
├─ detection/
│
├─ correlation/
│
├─ frontend/
│
└─ tests/
   └─ fixtures/
```

실제 구현 과정에서 구조는 조정할 수 있다.

Git은 빈 Directory를 추적하지 않으므로 실제 파일이 생기기 전까지 모든 Directory를 미리 만들 필요는 없다.

---

# 6. Repository 접근 권한

프로젝트 진행 기간에는 Repository를 Private으로 운영하는 것을 기본 방향으로 한다.

Repository Owner는 팀원 세 명을 Collaborator로 초대한다.

```text
Repository Owner
       │
       ├─ Team Member A
       ├─ Team Member B
       └─ Team Member C
```

Collaborator로 등록된 팀원은 Repository를 Clone하고 변경 내용을 Push할 수 있다.

팀원은 서로의 GitHub 계정을 공유하지 않는다.

```text
팀원 A
→ GitHub Account A

팀원 B
→ GitHub Account B

팀원 C
→ GitHub Account C

팀원 D
→ GitHub Account D
```

이 원칙은 개인별 기여 이력을 확인하는 데도 중요하다.

프로젝트 종료 후 Repository를 공개하여 결과물로 활용할 경우에는 공개 전에 Secret, Token, 실제 Log, 개인정보, 라이선스 문제 등을 다시 검토한다.

---

# 7. 처음 한 번만 하는 Local Git 설정

각 팀원은 자신이 실제 개발에 사용할 컴퓨터에서 Git을 설정한다.

Linux / Kali / Ubuntu / macOS에서는 Terminal을 사용하고, Windows에서는 PowerShell 또는 Git Bash를 사용할 수 있다.

## 7.1 Git 설치 확인

```bash
git --version
```

Git Version이 표시되면 사용할 수 있는 상태이다.

---

## 7.2 Commit 작성자 이름 설정

```bash
git config --global user.name "GitHub사용자명 또는 이름"
```

예:

```bash
git config --global user.name "example-user"
```

이 값은 GitHub 로그인 ID를 설정하는 명령이 아니다.

Commit에 기록될 작성자 정보를 설정하는 것이다.

---

## 7.3 Commit Email 설정

```bash
git config --global user.email "GitHub에 연결된 이메일"
```

GitHub는 Local Git Commit의 Email 정보를 이용하여 해당 Commit을 GitHub 계정과 연결할 수 있다.

개인 Email 노출을 원하지 않는 경우 GitHub에서 제공하는 `noreply` Email을 사용할 수 있다.

설정 확인:

```bash
git config --global user.name
git config --global user.email
```

각 팀원은 자신의 GitHub 계정과 연결되는 Email을 사용해야 한다.

다른 팀원의 Email이나 계정을 대신 사용하지 않는다.

---

# 8. Repository Clone

GitHub에 있는 프로젝트를 자신의 컴퓨터로 처음 받아올 때 `clone`을 사용한다.

GitHub Repository에서 `Code` 메뉴의 HTTPS 주소를 확인한 뒤 다음과 같이 실행한다.

```bash
git clone https://github.com/OWNER/2026-fall-semester-capstone.git
```

Clone이 끝나면 Repository Directory로 이동한다.

```bash
cd 2026-fall-semester-capstone
```

Remote Repository 확인:

```bash
git remote -v
```

정상적인 경우 `origin`이 GitHub Repository를 가리킨다.

---

# 9. HTTPS 인증과 Personal Access Token

본 프로젝트에서는 GitHub HTTPS 방식 사용을 기본으로 한다.

Private Repository에서 `push` 등의 인증이 필요한 경우 GitHub 계정 Password를 Git 명령 인증 Password로 사용하지 않는다.

GitHub는 Git HTTPS 인증에서 계정 Password 대신 Personal Access Token 등을 사용한다.

인증 입력 예:

```text
Username:
→ GitHub Username

Password:
→ GitHub 로그인 Password가 아니라 Personal Access Token
```

가능하면 Fine-grained Personal Access Token을 사용하고 프로젝트 Repository에 필요한 최소 권한만 부여한다.

Git 명령으로 Repository 내용을 읽고 Push하는 용도라면 프로젝트 Repository를 선택하고 필요한 Contents 권한만 허용하는 방향으로 구성한다.

Token은 Password와 동일하게 취급한다.

다음 위치에 기록하지 않는다.

```text
README
Markdown 문서
Source Code
.env.example
Issue
Pull Request
Commit Message
Screenshot
Chat Log
Remote URL
```

Token이 노출된 경우 Repository에서 문자열만 삭제하고 끝내지 말고 해당 Token을 즉시 폐기한 뒤 새 Token을 발급한다.

---

# 10. Branch 운영 방식

본 프로젝트에서는 복잡한 Git Flow를 사용하지 않는다.

기본 구조는 매우 단순하게 유지한다.

```text
main
 │
 ├─ task branch A
 ├─ task branch B
 └─ task branch C
```

## 10.1 main

`main`은 프로젝트의 공식 통합 Branch이다.

다음 상태를 목표로 한다.

```text
main
→ Review가 끝난 변경만 포함
→ 가능한 한 실행 또는 통합 가능한 상태
→ 직접 개발 금지
```

---

## 10.2 Task Branch

새로운 기능, 환경 구성, 문서, 테스트 등을 수행할 때마다 최신 `main`에서 새로운 Branch를 만든다.

```text
main
 │
 ├─ feat/nginx-parser
 │
 ├─ chore/nginx-telemetry
 │
 ├─ feat/correlation-engine
 │
 └─ feat/attack-timeline
```

하나의 역할별 영구 Branch를 만들지 않는다.

피해야 하는 방식:

```text
main
├─ lab
├─ backend
├─ detection
└─ frontend
```

이 Branch를 학기 내내 계속 사용하는 방식은 변경 범위가 커지고 Merge가 어려워질 수 있다.

권장 방식:

```text
main
├─ chore/nginx-telemetry
├─ feat/nginx-parser
├─ feat/web-attack-detection
└─ feat/attack-timeline
```

작업이 끝나면 Merge하고 Branch도 종료한다.

---

# 11. Branch 이름 규칙

Branch 이름은 작업 내용을 보고 무엇을 하는 Branch인지 알 수 있도록 작성한다.

프로젝트에서는 다음 Prefix를 기본으로 사용한다.

```text
feat/
→ 새로운 기능

fix/
→ 오류 수정

chore/
→ 환경 구성, 설정, 유지관리

docs/
→ 문서 작업

test/
→ 테스트 및 검증

refactor/
→ 기능 변경 없이 코드 구조 개선
```

예:

```text
chore/dvwa-lab-setup
chore/nginx-telemetry
feat/nginx-parser
feat/event-normalization
feat/web-attack-detection
feat/correlation-engine
feat/incident-api
feat/attack-timeline
fix/auditd-parser
docs/update-event-schema
test/scenario-b
```

Branch 이름은 가능한 한 다음 형태를 유지한다.

```text
소문자
영문
하이픈(-)으로 단어 구분
작업 내용이 드러나는 짧은 이름
```

---

# 12. 프로젝트에서 가장 많이 사용하는 작업 흐름

이 부분이 실제 프로젝트에서 가장 자주 반복되는 과정이다.

```text
최신 main 확인
      ↓
Task Branch 생성
      ↓
파일 수정
      ↓
변경 내용 확인
      ↓
Commit
      ↓
Push
      ↓
Pull Request
      ↓
Review
      ↓
Merge
      ↓
main 최신화
```

각 단계를 순서대로 설명한다.

---

# 13. 1단계 — 최신 main 받기

새로운 작업을 시작하기 전에 먼저 `main`을 최신 상태로 만든다.

```bash
git switch main
```

현재 Branch 확인:

```bash
git branch
```

예:

```text
* main
```

GitHub의 최신 변경 내용을 가져온다.

```bash
git pull origin main
```

이 단계를 생략하고 오래된 `main`에서 Branch를 만들면 다른 팀원의 변경과 충돌할 가능성이 커진다.

---

# 14. 2단계 — 작업 Branch 생성

최신 `main`에서 작업 Branch를 만든다.

예를 들어 Nginx Parser 작업이라면:

```bash
git switch -c feat/nginx-parser
```

확인:

```bash
git branch
```

예:

```text
  main
* feat/nginx-parser
```

`*`가 현재 작업 중인 Branch를 의미한다.

Git Version이나 팀원의 익숙한 방식에 따라 다음 명령도 같은 용도로 사용할 수 있다.

```bash
git checkout -b feat/nginx-parser
```

프로젝트에서는 둘 중 하나를 팀원이 이해하고 사용하면 된다.

---

# 15. 3단계 — 작업 중 상태 확인

파일을 수정한 후 가장 자주 사용하는 명령이 `git status`이다.

```bash
git status
```

현재 어떤 파일이 변경되었는지 확인할 수 있다.

가능하면 Commit하기 전에 다음 명령으로 실제 변경 내용도 확인한다.

```bash
git diff
```

`git status`와 `git diff`를 자주 확인하는 습관을 권장한다.

---

# 16. 4단계 — Staging

Git은 변경된 모든 파일을 자동으로 Commit하지 않는다.

Commit에 포함할 파일을 먼저 선택하는 단계가 필요하다.

이를 Staging이라고 한다.

특정 파일 추가:

```bash
git add backend/app/parsers/nginx_parser.py
```

여러 파일 추가:

```bash
git add backend/app/parsers/nginx_parser.py backend/tests/parsers/test_nginx_parser.py
```

현재 Directory 아래의 변경을 모두 추가할 수도 있다.

```bash
git add .
```

다만 초보자는 `git add .`를 습관적으로 실행하기 전에 반드시 `git status`를 확인한다.

Token, `.env`, Log, 임시 파일 등이 포함되지 않았는지 먼저 확인한다.

Staging된 변경 확인:

```bash
git diff --staged
```

---

# 17. 5단계 — Commit

Staging된 변경을 Commit한다.

```bash
git commit -m "feat: add Nginx log parser"
```

Commit Message는 변경 내용을 짧게 설명해야 한다.

권장 형식:

```text
type: 변경 내용
```

예:

```text
feat: add Nginx log parser
fix: handle missing source IP
chore: configure Nginx telemetry
docs: document common event schema
test: add correlation test cases
refactor: separate parser and normalizer
```

피해야 하는 예:

```text
수정
fix
fix2
test
asdf
최종
진짜최종
최종2
```

Commit 수를 늘리는 것이 목적이 아니다.

하나의 Commit은 하나의 의미 있는 변경 단위를 표현하도록 한다.

---

# 18. Commit을 어느 정도로 나누어야 하는가

너무 큰 Commit:

```text
Nginx Parser
Database
API
README
Frontend
모두 한 Commit
```

이 경우 무엇이 왜 바뀌었는지 확인하기 어렵다.

너무 작은 Commit:

```text
오타 하나
공백 수정
변수 하나 변경
매번 Commit
```

이 역시 History를 불필요하게 복잡하게 만든다.

권장 기준:

```text
Parser 기본 기능 완료
→ Commit

Parser Test 추가
→ Commit

문서 업데이트
→ Commit
```

작업의 의미가 하나의 설명으로 표현되는 단위를 기준으로 한다.

---

# 19. 6단계 — Push

Local Branch의 Commit을 GitHub에 올린다.

Branch를 처음 Push할 때:

```bash
git push -u origin feat/nginx-parser
```

`-u`를 한 번 설정하면 이후 같은 Branch에서는 다음처럼 사용할 수 있다.

```bash
git push
```

Push 이후 GitHub 웹페이지에서 해당 Branch를 확인할 수 있다.

Push하지 않은 Local Branch는 GitHub 웹페이지에 나타나지 않는다.

---

# 20. 7단계 — Pull Request 생성

작업이 완료되면 GitHub에서 Pull Request를 만든다.

기본 방향:

```text
base
→ main

compare
→ 현재 작업 Branch
```

예:

```text
main
← feat/nginx-parser
```

PR 제목은 작업 내용을 알 수 있도록 작성한다.

예:

```text
feat: add Nginx log parser
```

PR 본문에는 최소한 다음 내용을 적는다.

```markdown
## Summary

이번 작업의 목적과 내용을 설명한다.

## Changes

- 변경한 기능
- 추가한 파일
- 수정한 구조

## Verification

- 어떤 방식으로 확인했는지
- Test 결과

## Impact

- 다른 역할 또는 공통 구조에 영향이 있는지
- 추가로 확인해야 할 사항
```

---

# 21. Pull Request Review

PR은 단순히 Merge 버튼을 누르기 위한 형식적인 절차가 아니다.

다른 팀원이 변경 내용을 확인하는 단계이다.

Review 시 다음 항목을 확인한다.

```text
작업 목적과 실제 변경 내용이 일치하는가?

불필요한 파일이 포함되지 않았는가?

Secret이나 개인정보가 포함되지 않았는가?

공통 Schema 또는 API를 임의로 변경하지 않았는가?

다른 역할의 기능을 깨뜨리지 않는가?

Test 또는 확인 방법이 설명되어 있는가?

관련 문서가 필요한 경우 함께 변경되었는가?
```

작업 작성자 외 최소 한 명이 확인하는 방식을 기본 팀 규칙으로 권장한다.

공통 구조를 변경하는 PR은 관련 담당자의 Review를 받는다.

---

# 22. 여러 역할에 영향을 주는 변경

다음 항목은 특정 역할 담당자 혼자 변경하지 않는다.

```text
Common Event Schema
Database Schema
API Contract
Event Naming
Detection Result Model
Incident Model
Correlation Reason
Evidence 구조
Timestamp 기준
공통 Directory 구조
```

예:

```text
Backend 담당자가 Event Schema 변경
        │
        ├─ Detection Rule 영향
        └─ Frontend API 영향
```

이 경우 관련 담당자에게 PR Review를 요청한다.

```text
작성자
   ↓
Pull Request
   ↓
영향받는 담당자 Review
   ↓
합의
   ↓
Merge
```

---

# 23. Merge 방식

본 프로젝트에서는 초보자가 이해하기 쉽고 개인별 Commit 이력을 보존하기 위해 일반적인 Pull Request Merge 방식을 기본으로 권장한다.

GitHub에서 제공되는 Merge 방식 중 팀이 별도 결정을 하지 않았다면 일반 Merge를 사용한다.

```text
Task Branch Commits
        ↓
Pull Request
        ↓
Merge Commit
        ↓
main
```

이 방식은 작업 Branch에서 만든 Commit 작성자와 변경 흐름을 비교적 명확하게 유지할 수 있다.

`Squash and merge`, `Rebase and merge` 등 다른 방식을 사용할 수도 있지만 팀 전체가 차이를 이해하기 전에는 Merge 방식을 자주 바꾸지 않는다.

---

# 24. Merge 이후 Local 정리

PR이 `main`에 Merge되면 다음 작업을 시작하기 전에 Local `main`을 최신화한다.

```bash
git switch main
git pull origin main
```

완료된 Local Branch는 삭제할 수 있다.

```bash
git branch -d feat/nginx-parser
```

GitHub Remote Branch도 Merge 후 삭제하는 것을 권장한다.

GitHub PR 화면에서 `Delete branch`를 사용하거나 필요하면 다음 명령을 사용할 수 있다.

```bash
git push origin --delete feat/nginx-parser
```

삭제한 Branch의 작업 이력은 Merge된 Commit과 Pull Request에 남는다.

---

# 25. 새로운 작업을 시작하는 전체 예시

Backend 담당자가 Nginx Parser를 만드는 상황을 예로 들면 다음과 같다.

```bash
git switch main
git pull origin main

git switch -c feat/nginx-parser
```

코드를 작성한다.

```bash
git status
git diff
```

작업 파일을 Staging한다.

```bash
git add backend/
```

변경 확인:

```bash
git diff --staged
```

Commit:

```bash
git commit -m "feat: add Nginx log parser"
```

GitHub에 Push:

```bash
git push -u origin feat/nginx-parser
```

이후 GitHub에서 PR을 생성한다.

```text
feat/nginx-parser
        ↓
PR
        ↓
Review
        ↓
main Merge
```

Merge 완료 후:

```bash
git switch main
git pull origin main
git branch -d feat/nginx-parser
```

다음 작업을 시작한다.

---

# 26. 작업 중 main이 변경된 경우

자신의 Branch에서 작업하는 동안 다른 팀원의 PR이 `main`에 Merge될 수 있다.

작업이 짧다면 대부분 큰 문제가 없지만, 오래 진행된 Branch라면 PR 전에 최신 `main` 변경을 반영하는 것이 좋다.

현재 Task Branch에서:

```bash
git fetch origin
```

GitHub의 최신 정보만 가져온다.

그다음:

```bash
git merge origin/main
```

현재 Branch에 최신 `main`을 반영한다.

충돌이 없다면 작업을 계속하고 Push한다.

충돌이 발생하면 다음 Conflict 항목을 참고한다.

초보 단계에서는 공유 Branch의 History를 재작성할 수 있는 복잡한 Rebase Workflow보다 Merge 기반 업데이트를 우선한다.

---

# 27. Merge Conflict란 무엇인가

두 사람이 같은 파일의 같은 부분을 다르게 수정하면 Git이 어떤 내용을 선택해야 할지 자동으로 판단하지 못할 수 있다.

이를 Merge Conflict라고 한다.

예:

```text
Team Member A
→ event-schema.md의 timestamp 수정

Team Member B
→ 같은 줄의 timestamp 수정
```

Git은 충돌 부분을 다음과 같은 Marker로 표시할 수 있다.

```text
<<<<<<< HEAD
현재 Branch 내용
=======
다른 Branch 내용
>>>>>>> origin/main
```

이 Marker를 그대로 Commit하면 안 된다.

---

# 28. Conflict 해결 기본 순서

먼저 상태를 확인한다.

```bash
git status
```

Conflict가 발생한 파일을 확인한다.

파일 내용을 열어 다음 내용을 결정한다.

```text
현재 Branch 내용을 유지할 것인가?

main 내용을 유지할 것인가?

두 내용을 합칠 것인가?
```

수정 후 Conflict Marker가 모두 제거되었는지 확인한다.

그다음:

```bash
git add <해결한파일>
git commit
```

그리고:

```bash
git push
```

공통 Event Schema, Database, API 등 중요한 파일에서 Conflict가 발생했다면 혼자 임의로 선택하지 말고 관련 담당자와 함께 확인한다.

---

# 29. Conflict를 줄이는 방법

Conflict는 완전히 없앨 수 없지만 크게 줄일 수 있다.

```text
작업 시작 전 main 최신화

Branch를 너무 오래 유지하지 않기

하나의 Branch에 너무 많은 기능 넣지 않기

공통 파일 변경 전 담당자에게 알리기

작은 PR을 자주 Merge하기

같은 파일을 여러 명이 동시에 크게 수정하지 않기
```

---

# 30. Issue 사용 방향

GitHub Issue는 해야 할 작업, 문제, 개선 사항을 기록하는 기능이다.

모든 작은 수정에 Issue를 만들 필요는 없지만 다음과 같은 작업에는 사용을 권장한다.

```text
새로운 주요 기능
Lab 환경 구성
Parser 추가
Detection Rule 추가
API 변경
Scenario Test
발견된 Bug
통합 과정에서 발견된 문제
```

Issue에는 다음 내용을 간단히 기록한다.

```text
작업 목적
담당자
완료 조건
관련 역할
필요한 선행 작업
```

예:

```text
Title:
Add Suricata EVE parser

Goal:
Suricata EVE JSON을 Common Event Schema로 변환한다.

Done:
- alert parsing
- flow parsing
- normalization
- tests
```

PR과 Issue가 관련된 경우 PR 본문에서 Issue를 연결할 수 있다.

예:

```text
Closes #12
```

해당 PR이 Merge되면 연결된 Issue를 자동으로 종료할 수 있다.

---

# 31. Pull Request Template

팀 전체가 비슷한 형식으로 PR을 작성할 수 있도록 다음 파일 사용을 권장한다.

```text
.github/pull_request_template.md
```

예:

```markdown
## Summary

이 PR에서 수행한 작업을 간단히 설명한다.

## Changes

- 변경 내용 1
- 변경 내용 2

## Verification

- 확인 방법
- Test 결과

## Impact

- 다른 역할에 미치는 영향
- Schema / API / DB 변경 여부

## Checklist

- [ ] main이 아닌 Task Branch에서 작업했다.
- [ ] 불필요한 파일을 포함하지 않았다.
- [ ] Secret / Password / Token을 포함하지 않았다.
- [ ] 필요한 Test 또는 동작 확인을 완료했다.
- [ ] 필요한 문서를 함께 수정했다.
```

이 Template은 단순한 형식 통일보다 Review 시 확인해야 할 항목을 놓치지 않도록 하는 역할이 더 중요하다.

---

# 32. 역할별 GitHub 주의사항

모든 역할은 동일한 Git Workflow를 사용하지만, Commit하면 안 되는 데이터와 다른 역할에 영향을 주는 요소가 다르다.

---

## 32.1 Telemetry / Lab

주요 Version Control 대상:

```text
Lab 구성 문서
프로젝트용 Nginx 설정
Suricata 설정 변경 사항
auditd Rule
Scenario 문서
Ground Truth
민감정보가 제거된 Sample Log
```

특히 Commit하지 말아야 할 항목:

```text
VM Disk Image
ISO
실제 Server Password
SSH Private Key
Tailscale Auth Key
Tailscale Share Link
대용량 전체 Raw Log
PCAP 원본
실제 Cookie / Session
```

주의할 점:

```text
/etc/nginx
/etc/suricata
/etc/audit
```

등 Server에 존재하는 기본 설정 전체를 무조건 Repository에 복사하지 않는다.

프로젝트에서 변경한 설정과 재현에 필요한 부분만 정리한다.

Lab 환경 변경으로 Sample Log 형식이 바뀌는 경우 Backend / Detection 담당자에게 알린다.

---

## 32.2 Backend / Data

주요 Version Control 대상:

```text
Parser
Normalizer
Database Model
Migration
API
Test
Schema 문서
```

주의가 필요한 변경:

```text
Common Event Schema
Database Schema
API Response
Timestamp 형식
Evidence 관계
```

이 항목들은 다른 역할에 직접적인 영향을 준다.

따라서 관련 변경은 단독으로 Merge하지 않고 Detection / Frontend 등 영향을 받는 담당자에게 Review를 요청한다.

Database Credential, `.env`, 실제 Password는 Commit하지 않는다.

---

## 32.3 Detection / Correlation

주요 Version Control 대상:

```text
Detection Rule
Correlation Rule
Rule Test
Incident Reconstruction Logic
Rule Specification
Evaluation 결과
```

Rule에 특정 팀원의 Tailscale IP, 개인 계정명, 임시 Test 값 등을 하드코딩하지 않는다.

Rule Threshold나 Time Window를 변경했다면 이유와 Test 결과를 Commit 또는 관련 문서에 남긴다.

공통 Event Field가 부족한 경우 Detection 코드에서 임의 Field를 만들기보다 Backend와 Schema 변경을 협의한다.

---

## 32.4 Frontend / Visualization

주요 Version Control 대상:

```text
Source Code
Component
Page
API Client
Visualization
Test
UI 문서
```

Commit하지 않을 항목:

```text
node_modules/
build/
dist/
.env
Local API Secret
Editor Cache
```

Backend API와 맞지 않는 임시 Response 구조를 장기간 별도로 유지하지 않는다.

API Contract가 변경되는 경우 Backend 담당자와 함께 확인한다.

---

# 33. 공통 파일을 변경할 때의 규칙

다음과 같은 파일은 여러 역할에 영향을 줄 가능성이 크다.

```text
README.md
docs/project-overview.md
docs/scope.md
Common Event Schema
Database Schema
API Specification
.gitignore
Repository Directory Structure
공통 Config Template
```

이러한 파일을 변경할 때는 PR의 `Impact` 항목에 변경 범위를 명시한다.

예:

```text
Impact

Common Event Schema의 `event_action` Naming을 변경함.

영향:
- Detection Rule
- Incident API
- Frontend Event Detail
```

관련 담당자의 Review를 받은 뒤 Merge한다.

---

# 34. .gitignore

`.gitignore`는 Git이 추적하지 않아야 할 파일을 정의한다.

본 프로젝트에서는 최소 다음 항목을 고려한다.

```gitignore
# Environment / Secret
.env
.env.*
!.env.example
*.key
*.pem

# Python
__pycache__/
*.py[cod]
.venv/

# Node / Frontend
node_modules/
dist/
build/

# Logs / Raw Data
*.log
!tests/fixtures/**/*.log
logs/
data/raw/
*.pcap
*.pcapng

# Virtual Machines / Images
*.vdi
*.vmdk
*.qcow2
*.ova
*.iso

# Editors / OS
.vscode/
.idea/
.DS_Store
```

프로젝트 진행에 필요한 Sample Log는 민감정보를 제거한 뒤 `tests/fixtures/` 등에 제한적으로 저장한다.

`.gitignore`에 있다고 해서 Secret 관리가 자동으로 해결되는 것은 아니다.

Commit 전에 항상 `git status`를 확인한다.

---

# 35. Repository에 절대 Commit하지 않을 정보

다음 정보는 역할과 관계없이 Commit하지 않는다.

```text
GitHub Personal Access Token

Tailscale Auth Key

Tailscale Invite / Share Link

SSH Private Key

Password

Database Credential

.env

실제 Session Cookie

API Secret

실제 개인정보

민감정보가 포함된 전체 Raw Log

불필요한 대용량 Packet Capture

VM Disk Image
```

Secret이 이미 Commit된 경우 단순히 다음 Commit에서 파일을 삭제하는 것만으로 충분하지 않을 수 있다.

Git History에 값이 남을 수 있기 때문이다.

우선 해당 Credential을 폐기하고 새 값으로 교체한 뒤 팀과 Repository History 처리 방법을 검토한다.

---

# 36. Contribution을 명확하게 남기는 방법

본 프로젝트에서는 교수자가 GitHub를 통해 팀원별 작업 내용을 확인할 수 있으므로 실제 기여자가 자신의 계정으로 Commit하는 것이 중요하다.

각 팀원은 다음을 지킨다.

```text
자신의 GitHub Account 사용

자신의 Git Commit Email 사용

자신의 작업은 자신이 Commit

자신의 Task Branch에서 작업

자신의 PR 또는 실제 참여 내역을 남김

다른 사람 대신 Commit하지 않음
```

Commit 수가 많다고 기여도가 높은 것은 아니다.

다음이 더 중요하다.

```text
어떤 기능을 구현했는가?

어떤 파일을 변경했는가?

어떤 문제를 해결했는가?

어떤 PR을 작성했는가?

Review에 어떻게 참여했는가?

문서와 Test를 어떻게 남겼는가?
```

---

# 37. main 보호 방향

가능한 경우 `main`에 직접 Push하지 못하도록 GitHub의 Branch Protection 또는 Ruleset 기능을 사용하는 것을 권장한다.

권장 방향:

```text
main 직접 Push 제한

Merge 전 Pull Request 사용

가능한 경우 최소 1명 Review

Force Push 금지

Branch 삭제 제한 또는 신중하게 사용
```

다만 GitHub 계정 유형이나 Repository 설정에 따라 사용할 수 있는 보호 기능 범위가 다를 수 있다.

해당 기능을 사용할 수 없는 경우에도 팀 규칙으로 동일한 Workflow를 유지한다.

---

# 38. Force Push 사용 금지 원칙

다음 명령은 Git History를 강제로 덮어쓸 수 있다.

```bash
git push --force
```

본 프로젝트에서는 `main`에 Force Push를 사용하지 않는다.

Task Branch에서도 특별한 이유가 없으면 사용하지 않는다.

특히 초보 단계에서는 History를 강제로 바꾸기보다 새 Commit으로 수정하는 방식을 우선한다.

---

# 39. 잘못 Staging한 파일 빼기

파일을 수정한 내용은 유지하면서 Staging에서만 제외하려면:

```bash
git restore --staged <파일>
```

예:

```bash
git restore --staged .env
```

그 후 `.gitignore`를 확인한다.

---

# 40. 아직 Commit하지 않은 변경을 버릴 때

다음 명령은 파일의 수정 내용을 되돌린다.

```bash
git restore <파일>
```

예:

```bash
git restore README.md
```

이 명령은 해당 파일의 아직 Commit되지 않은 수정 내용을 잃을 수 있으므로 반드시 변경 내용을 확인한 뒤 사용한다.

---

# 41. 이미 Push된 Commit에 문제가 있는 경우

공유된 Commit을 실수로 만들었다고 해서 바로 `reset --hard`나 Force Push를 사용하지 않는다.

가능하면 다음 방식으로 처리한다.

```text
작은 코드 오류
→ 새로운 수정 Commit 생성

공통 구조 오류
→ 팀원에게 알림
→ 별도 Fix Branch / PR

Secret 노출
→ Credential 즉시 폐기
→ 팀 단위로 History 정리 검토
```

공유된 Git History는 혼자 임의로 재작성하지 않는다.

---

# 42. 자주 사용하는 확인 명령

현재 상태 확인:

```bash
git status
```

현재 Branch 확인:

```bash
git branch
```

Remote 확인:

```bash
git remote -v
```

Commit History 간단히 확인:

```bash
git log --oneline
```

Branch까지 함께 보기:

```bash
git log --oneline --graph --decorate --all
```

아직 Staging하지 않은 변경 확인:

```bash
git diff
```

Staging된 변경 확인:

```bash
git diff --staged
```

GitHub의 최신 정보 가져오기:

```bash
git fetch origin
```

---

# 43. 자주 발생하는 상황

## 상황 1 — GitHub 웹에 Branch가 보이지 않음

Local에서 Branch만 만들고 아직 Push하지 않은 경우이다.

```bash
git push -u origin <branch-name>
```

를 실행하면 GitHub에서도 확인할 수 있다.

---

## 상황 2 — Password Authentication 오류

HTTPS Git 인증에서 GitHub 로그인 Password를 입력한 경우 발생할 수 있다.

```text
Username
→ GitHub Username

Password 입력란
→ Personal Access Token
```

을 사용한다.

---

## 상황 3 — Repository를 찾을 수 없음

다음 항목을 확인한다.

```text
Repository URL 오타

Private Repository 접근 권한

Collaborator 초대 수락 여부

현재 로그인한 GitHub 계정

Token의 Repository 접근 범위
```

Clone URL은 직접 입력하기보다 GitHub의 `Code` 메뉴에서 복사하는 것을 권장한다.

---

## 상황 4 — Commit이 GitHub 내 계정 기여로 보이지 않음

Local Git의 Email이 GitHub 계정과 연결되지 않았을 가능성이 있다.

확인:

```bash
git config user.email
```

또는:

```bash
git config --global user.email
```

GitHub 계정에 연결된 Email 또는 GitHub에서 제공하는 `noreply` Email을 사용한다.

---

## 상황 5 — 다른 팀원의 변경이 내 컴퓨터에 없음

`main`으로 이동한 뒤:

```bash
git pull origin main
```

을 실행한다.

---

## 상황 6 — Branch를 잘못 만들었음

아직 작업하지 않았다면 최신 `main` 상태를 확인한 후 Branch를 다시 만들 수 있다.

이미 Commit이나 Push가 있다면 삭제부터 하지 말고 현재 작업 상태를 먼저 팀원에게 공유한다.

---

# 44. 작업 전 / 작업 후 체크리스트

## 작업 시작 전

```text
[ ] 올바른 GitHub 계정을 사용하고 있는가?
[ ] Repository Directory 안에 있는가?
[ ] 현재 Branch를 확인했는가?
[ ] main을 최신 상태로 Pull했는가?
[ ] 새 작업용 Branch를 만들었는가?
```

---

## Commit 전

```text
[ ] git status를 확인했는가?
[ ] 불필요한 파일이 포함되지 않았는가?
[ ] Secret / Password / Token이 없는가?
[ ] git diff 또는 git diff --staged를 확인했는가?
[ ] Commit Message가 변경 내용을 설명하는가?
```

---

## Pull Request 전

```text
[ ] 작업 목적이 완료되었는가?
[ ] 필요한 Test를 수행했는가?
[ ] main 변경과 충돌하지 않는가?
[ ] 관련 문서를 수정했는가?
[ ] 다른 역할에 영향이 있는지 확인했는가?
[ ] PR 설명을 작성했는가?
```

---

## Merge 후

```text
[ ] main으로 이동했는가?
[ ] 최신 main을 Pull했는가?
[ ] 완료된 Local Branch를 정리했는가?
[ ] 다음 작업은 새로운 Branch에서 시작하는가?
```

---

# 45. 팀 전체 Workflow

프로젝트에서 모든 역할은 다음 흐름을 공통으로 사용한다.

```text
Task / Issue 결정
       │
       ▼
최신 main Pull
       │
       ▼
Task Branch 생성
       │
       ▼
개발 / 설정 / 문서 작업
       │
       ▼
Commit
       │
       ▼
Push
       │
       ▼
Pull Request
       │
       ▼
Team Review
       │
       ▼
Merge
       │
       ▼
main 최신화
       │
       ▼
다음 Task Branch
```

역할이 달라도 Git Workflow는 달라지지 않는다.

```text
Lab
Backend
Detection / Correlation
Frontend
```

모두 동일한 방식으로 작업 이력을 남긴다.

---

# 46. 프로젝트에서 권장하는 작업 예시

```text
main
 │
 ├─ chore/dvwa-lab-setup
 │      └─ Merge
 │
 ├─ chore/nginx-telemetry
 │      └─ Merge
 │
 ├─ feat/nginx-parser
 │      └─ Merge
 │
 ├─ feat/event-schema
 │      └─ Merge
 │
 ├─ feat/web-attack-detection
 │      └─ Merge
 │
 ├─ feat/correlation-engine
 │      └─ Merge
 │
 ├─ feat/incident-api
 │      └─ Merge
 │
 └─ feat/attack-timeline
        └─ Merge
```

여러 역할이 동시에 서로 다른 Branch에서 작업할 수 있다.

```text
                main
          ┌──────┼──────┐
          │      │      │
         Lab   Backend  Frontend
          │      │      │
          └─ PR ─┼─ PR ─┘
                 │
              Review
                 │
               main
```

---

# 47. 문서화와 Git

프로젝트 문서 역시 Source Code와 같은 방식으로 관리한다.

다음과 같은 주요 문서는 변경 이력을 남긴다.

```text
Project Overview
Scope
Role Guides
Git / GitHub Guide
Event Schema
Database Schema
API Specification
Detection Rule Specification
Scenario Documentation
Evaluation Results
```

구현 내용이 변경되었는데 문서는 이전 상태로 남아 있지 않도록 한다.

가능하면 기능 변경과 관련 문서 변경을 같은 PR에 포함한다.

---

# 48. README의 역할

Repository 최상위 `README.md`는 처음 Repository를 방문한 사람이 프로젝트 전체를 이해할 수 있는 시작점이다.

README에는 최소한 다음 내용을 포함하는 것을 권장한다.

```text
프로젝트 이름
프로젝트 목적
전체 Architecture
주요 기능
사용 기술
Repository 구조
팀 역할
설치 / 실행 개요
주요 결과 또는 Screenshot
관련 문서 링크
```

세부 기술 설명은 README에 모두 넣기보다 `docs/`의 문서로 연결한다.

---

# 49. Issues와 문서를 과도하게 만들지 않는 기준

GitHub의 기능을 많이 사용하는 것이 좋은 협업을 의미하지는 않는다.

다음 기준을 유지한다.

```text
작은 오타 수정
→ 별도 Issue 불필요

하나의 명확한 기능
→ Task Branch + PR

여러 역할이 얽힌 변경
→ Issue 또는 사전 논의 + PR

중요한 설계 결정
→ 관련 docs 업데이트

반복 가능한 작업 환경
→ 해당 영역 README 작성
```

프로젝트 규모에 맞는 단순한 운영을 유지한다.

---

# 50. Repository 공개 전 점검

프로젝트 종료 후 Repository를 공개하거나 결과물로 활용하려면 다음 항목을 다시 점검한다.

```text
[ ] Git History에 Token이나 Password가 없는가?
[ ] 실제 IP 또는 개인정보를 불필요하게 공개하지 않는가?
[ ] Sample Log에 Cookie / Session / 계정 정보가 없는가?
[ ] 대용량 불필요 파일이 없는가?
[ ] README와 실행 방법이 최신 상태인가?
[ ] 역할 및 기여 내용이 정확한가?
[ ] 라이선스가 필요한 외부 코드 또는 자료를 확인했는가?
[ ] 공식 출처와 참고 자료가 정리되어 있는가?
```

현재 파일만 확인하지 말고 과거 Commit History에 Secret이 남지 않았는지도 검토한다.

---

# 51. 초보자를 위한 최소 명령 세트

처음에는 아래 명령을 이해하는 것만으로 대부분의 팀 작업을 진행할 수 있다.

Repository 처음 받기:

```bash
git clone <repository-url>
```

Repository로 이동:

```bash
cd <repository>
```

상태 확인:

```bash
git status
```

현재 Branch 확인:

```bash
git branch
```

main으로 이동:

```bash
git switch main
```

최신 main 받기:

```bash
git pull origin main
```

새 Branch 만들기:

```bash
git switch -c <branch-name>
```

변경 파일 선택:

```bash
git add <file>
```

Commit:

```bash
git commit -m "type: message"
```

GitHub에 Branch 올리기:

```bash
git push -u origin <branch-name>
```

이후 Push:

```bash
git push
```

변경 확인:

```bash
git diff
```

History 확인:

```bash
git log --oneline
```

이 명령들의 흐름을 먼저 익힌 뒤 필요한 기능을 추가로 학습한다.

---

# 52. 팀원별 기본 작업 루틴

실제 프로젝트 진행 중에는 다음 순서만 습관화해도 대부분의 Git 문제를 줄일 수 있다.

```text
1. 작업할 내용 확인

2. main 이동

3. main Pull

4. 새로운 Task Branch 생성

5. 작업

6. git status 확인

7. git diff 확인

8. 필요한 파일만 git add

9. Commit

10. Push

11. Pull Request

12. Review

13. Merge

14. main Pull

15. 다음 Task Branch 생성
```

이 Workflow를 프로젝트 종료까지 반복한다.

---

# 53. 프로젝트 Git / GitHub 운영의 최종 목표

GitHub를 사용하는 목적은 단순히 교수자에게 Commit 수를 보여주기 위한 것이 아니다.

본 프로젝트에서는 다음을 최종 목표로 한다.

```text
누가 어떤 작업을 했는지 확인할 수 있다.

왜 파일이 변경되었는지 확인할 수 있다.

개별 작업이 main을 직접 망가뜨리지 않는다.

다른 역할에 영향을 주는 변경을 사전에 검토할 수 있다.

문제 발생 시 변경 이력을 추적할 수 있다.

코드와 문서가 함께 관리된다.

최종 프로젝트가 하나의 일관된 Repository로 남는다.
```

프로젝트 종료 시 Repository 자체가 다음 내용을 보여줄 수 있어야 한다.

```text
프로젝트의 구조
        ↓
팀원별 작업 과정
        ↓
기능 개발 과정
        ↓
설계 변경 과정
        ↓
테스트와 검증
        ↓
최종 결과
```

Git과 GitHub는 이 과정을 기록하고 팀의 작업을 통합하기 위한 공통 기반으로 사용한다.

---

# 54. 참고 자료

Git 및 GitHub 사용 중 세부 기능이 필요한 경우 GitHub 공식 문서를 우선 참고한다.

- [GitHub Docs — About remote repositories](https://docs.github.com/en/get-started/git-basics/about-remote-repositories)
- [GitHub Docs — Branches](https://docs.github.com/en/pull-requests/reference/branches)
- [GitHub Docs — Pull requests](https://docs.github.com/en/pull-requests)
- [GitHub Docs — Inviting collaborators to a personal repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)
- [GitHub Docs — Setting your commit email address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address)
- [GitHub Docs — Managing personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [GitHub Docs — About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

GitHub의 화면 구성과 일부 설정 위치는 변경될 수 있으므로, 실제 설정 시에는 현재 GitHub 공식 문서를 함께 확인한다.

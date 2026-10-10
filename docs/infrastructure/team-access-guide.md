# Team Access Guide

## AWS Lab Server Onboarding

본 문서는 팀원이 AWS Lab Server에 접속하기 위한 공통 절차를 정리한다.

접근 구조:

```text
Team Member PC
      │
      │ Tailscale
      ▼
Private Tailnet
      │
      │ SSH Public Key
      ▼
Individual Linux Account
      │
      ▼
capstone-lab
```

---

## 1. 기본 원칙

각 팀원은 다음을 개별적으로 사용한다.

```text
Tailscale Account
Linux Account
SSH Key Pair
```

공유하지 않는 것:

```text
SSH Private Key
AWS PEM Key
Linux Password
Tailscale Auth Key
```

서버 관리자가 필요한 것은 팀원의 SSH Public Key뿐이다.

---

## 2. Tailscale 참여

관리자가 전달한 1회용 초대 링크를 사용하여 Tailnet에 참여한다.

절차:

```text
초대 링크 접속
      ↓
본인 계정으로 로그인
      ↓
Tailnet 참여
      ↓
Tailscale Client 설치
      ↓
동일 계정으로 Client 로그인
```

참여가 완료되면 관리자가 Tailscale Admin Console에서 User / Machine 등록 상태를 확인한다.

---

## 3. SSH Key 생성

### Windows PowerShell

```powershell
ssh-keygen -t ed25519
```

Public Key 확인:

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub
```

### macOS / Linux

```bash
ssh-keygen -t ed25519
```

Public Key 확인:

```bash
cat ~/.ssh/id_ed25519.pub
```

생성되는 파일:

```text
id_ed25519
→ Private Key
→ 공유 금지

id_ed25519.pub
→ Public Key
→ 서버 관리자에게 전달
```

Public Key는 대략 다음 형식이다.

```text
ssh-ed25519 AAAA... user@computer
```

---

## 4. Server-side Public Key 등록

이 작업은 서버 관리자가 수행한다.

예시:

```bash
sudo install -d -m 700 -o <username> -g <username> /home/<username>/.ssh
sudo nano /home/<username>/.ssh/authorized_keys
sudo chown <username>:<username> /home/<username>/.ssh/authorized_keys
sudo chmod 600 /home/<username>/.ssh/authorized_keys
```

`authorized_keys`에 팀원이 전달한 Public Key 한 줄 전체를 등록한다.

---

## 5. SSH 접속

Tailscale이 Connected 상태여야 한다.

```bash
ssh <username>@<TAILSCALE_SERVER_IP>
```

별도 Key File을 사용하는 경우:

```bash
ssh -i ~/.ssh/<key_name> <username>@<TAILSCALE_SERVER_IP>
```

Windows PuTTY를 사용하는 경우 OpenSSH Public Key는 서버에 등록하고, 사용자의 Private Key는 PuTTY에서 사용하는 형식으로 본인 PC에만 보관한다.

---

## 6. Key Passphrase와 Linux Password 차이

```text
SSH Key Passphrase
→ 사용자의 Private Key File을 보호하는 암호

Linux Account Password
→ Linux 계정의 Password

sudo Password
→ sudo 실행 시 Linux Account Password를 확인하는 경우 사용
```

이 셋은 같은 개념이 아니다.

팀원 일반 계정은 Password Login을 사용하지 않고 SSH Public Key Authentication을 사용한다.

---

## 7. SSH Policy

현재 방향:

```text
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
```

즉 Remote SSH 로그인에서 Password 인증을 사용하지 않는다.

---

## 8. 권한

기본 Team Member:

```text
capstone group
sudo 없음
```

관리자 계정만 필요한 경우 sudo 권한을 가진다.

팀원 전체를 `docker` Group에 넣지 않는다.

Docker Group은 사실상 높은 시스템 권한을 제공할 수 있기 때문에 필요성이 확인된 사용자에게만 별도로 검토한다.

---

## 9. Directory

```text
/home/<username>
→ 개인 개발 공간

/opt/capstone-lab/shared
→ 팀 공용 공간

/opt/capstone-lab/dvwa
→ 관리자용 Lab Infrastructure
```

Source Code는 개인 Home Directory에서 Repository를 Clone하여 Git / GitHub로 협업한다.

---

## 10. 접속 확인

접속 후:

```bash
whoami
hostname
groups
```

확인할 것:

```text
본인 Linux username
capstone-lab
capstone group
```

Tailscale Server 접근 확인:

```bash
curl -I http://<TAILSCALE_SERVER_IP>
```

DVWA가 정상 동작하면 Nginx를 통해 Redirect 응답이 나타날 수 있다.

---

## 11. 문제 발생 시 전달할 정보

Private Key 자체를 보내지 않는다.

관리자에게 다음만 전달한다.

```text
운영체제
Tailscale 연결 여부
SSH 명령
Error Message
Public Key Fingerprint 또는 Public Key
```

절대 전달하지 않는 것:

```text
Private Key Content
Password
Token
Secret
```

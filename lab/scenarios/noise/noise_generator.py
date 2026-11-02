from datetime import datetime, timezone
import random
import time
import requests

# AWS 실습 서버 Tailscale IP (마크다운 링크 및 대괄호 제거)
TARGET_URL = "http://100.76.245.18"

# 정상 페이지, 로그인/로그아웃, 무작위 404 경로 혼합
PATHS = [
    "/",
    "/about.php",
    "/login.php",
    "/logout.php",
    "/vulnerabilities/fi/",
    "/nonexistent-page-alpha",
    "/assets/style.css",
    "/contact.php",
]


def generate_noise(request_count=60):
    start_time = datetime.now(timezone.utc).isoformat()
    print(f"[*] NOISE-001 실험 시작 시각 (UTC): {start_time}")
    print(f"[*] 대상 서버: {TARGET_URL} (총 {request_count}회 요청 예정)\n")

    for i in range(1, request_count + 1):
        path = random.choice(PATHS)
        url = f"{TARGET_URL}{path}"

        try:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NoiseClient/1.0"
                )
            }
            response = requests.get(url, headers=headers, timeout=5)
            print(
                f"[{i}/{request_count}] GET {path} -> Status Code:"
                f" {response.status_code}"
            )
        except requests.exceptions.RequestException as e:
            print(f"[{i}/{request_count}] GET {path} -> Connection Error: {e}")

        # 사람이 브라우징하는 듯한 무작위 딜레이 (0.5초 ~ 2.0초)
        time.sleep(random.uniform(0.5, 2.0))

    end_time = datetime.now(timezone.utc).isoformat()
    print(f"\n[*] NOISE-001 실험 종료 시각 (UTC): {end_time}")
    print(
        "[*] 노이즈 트래픽 전송이 완료되었습니다. 위 UTC 시각을"
        " ground-truth.csv에 기록하세요."
    )


if __name__ == "__main__":
    generate_noise(60)
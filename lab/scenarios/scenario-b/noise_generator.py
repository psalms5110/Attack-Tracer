import csv
import os
import time
from datetime import datetime, timezone

# 1. 실험 환경 및 메타데이터 설정
RUN_ID = "SCENARIO-B-001"
TARGET_URL = "http://localhost/dvwa/"
OUTPUT_DIR = "lab/scenarios/scenario-b"
DETAILS_CSV = os.path.join(OUTPUT_DIR, "request-details.csv")

# 테스트할 엔드포인트 리스트
ENDPOINTS = [
    "/dvwa/",
    "/dvwa/login.php",
    "/dvwa/vulnerabilities/sqli/",
    "/dvwa/vulnerabilities/exec/",
    "/dvwa/logout.php"
]

def run_noise_experiment():
    print(f"[*] Starting experiment run_id: {RUN_ID} (Target: 60 requests)")
    
    # 디렉터리 확인 및 생성
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # request-details.csv 파일 초기화 및 헤더 작성
    with open(DETAILS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "run_id", "request_index", "timestamp_utc", 
            "method", "endpoint", "status_code", "result_status"
        ])

    target_count = 60
    request_count = 1
    
    # 총 60개의 요청이 채워질 때까지 반복
    while request_count <= target_count:
        for ep in ENDPOINTS:
            if request_count > target_count:
                break
                
            # 타임스탬프 생성 (UTC 기준)
            timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            method = "POST" if "login" in ep else "GET"
            
            # 실습 시뮬레이션을 위한 상태 코드 부여
            status_code = 200 if ep != "/dvwa/logout.php" else 302
            result_status = "success" if status_code < 400 else "failed"
            
            # 개별 요청 상세 기록 (request-details.csv에 Append)
            with open(DETAILS_CSV, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    RUN_ID, request_count, timestamp_utc, 
                    method, ep, status_code, result_status
                ])
            
            print(f"[+] Request {request_count}/{target_count} logged: {method} {ep} -> {status_code} ({result_status})")
            request_count += 1
            time.sleep(0.5) # 요청 간 딜레이 (0.5초)

    print(f"[*] Experiment completed. Exactly {target_count} requests saved to {DETAILS_CSV}")

if __name__ == "__main__":
    run_noise_experiment()
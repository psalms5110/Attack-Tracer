import csv
import os
import time
from datetime import datetime, timezone

# 1. 실험 환경 및 메타데이터 설정 (Scenario B 확장)
RUN_ID = "SCENARIO-B-ATTACK-002"
OUTPUT_DIR = "lab/scenarios/scenario-b"
DETAILS_CSV = os.path.join(OUTPUT_DIR, "request-details-attack.csv")
GROUND_TRUTH_CSV = os.path.join(OUTPUT_DIR, "ground-truth-attack.csv")

# 혼합할 트래픽 시나리오 (정상 + 공격 패턴)
TRAFFIC_PATTERNS = [
    {"method": "GET", "endpoint": "/dvwa/", "type": "benign", "status": 200},
    {"method": "POST", "endpoint": "/dvwa/login.php", "type": "benign", "status": 200},
    {"method": "GET", "endpoint": "/dvwa/vulnerabilities/sqli/?id=1' OR '1'='1", "type": "attack_sqli", "status": 200},
    {"method": "GET", "endpoint": "/dvwa/vulnerabilities/exec/?ip=127.0.0.1; cat /etc/passwd", "type": "attack_cmdi", "status": 200},
    {"method": "GET", "endpoint": "/dvwa/logout.php", "type": "benign", "status": 302}
]

def run_attack_noise_experiment():
    print(f"[*] Starting Attack-Mixed Experiment run_id: {RUN_ID} (Target: 50 requests)")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 1. 미시적 로그 파일 초기화
    with open(DETAILS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "run_id", "request_index", "timestamp_utc", 
            "method", "endpoint", "status_code", "result_status"
        ])

    target_count = 50
    request_count = 1
    
    start_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 2. 트래픽 생성 루프
    while request_count <= target_count:
        for pattern in TRAFFIC_PATTERNS:
            if request_count > target_count:
                break
                
            timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            method = pattern["method"]
            endpoint = pattern["endpoint"]
            status_code = pattern["status"]
            
            # 결과 상태 결정 (공격 패턴인 경우 attack_attempt로 분류)
            result_status = "success" if pattern["type"] == "benign" else "attack_attempt"
            
            # 개별 요청 기록
            with open(DETAILS_CSV, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    RUN_ID, request_count, timestamp_utc, 
                    method, endpoint, status_code, result_status
                ])
            
            print(f"[+] Request {request_count}/{target_count} [{pattern['type'].upper()}] logged: {method} {endpoint} -> {status_code}")
            request_count += 1
            time.sleep(0.3)

    end_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # 3. 거시적 정답표(Ground Truth) 자동 생성 연동
    with open(GROUND_TRUTH_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["run_id", "step_id", "start_time_utc", "end_time_utc", "event_type", "description", "expected_label"])
        writer.writerow([RUN_ID, "phase-9-attack", start_time, end_time, "mixed_attack", "Scenario B mixed benign and injection attacks", "malicious"])

    print(f"[*] Experiment completed. Details saved to {DETAILS_CSV} & {GROUND_TRUTH_CSV}")

if __name__ == "__main__":
    run_attack_noise_experiment()
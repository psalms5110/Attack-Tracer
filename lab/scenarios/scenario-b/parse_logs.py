import csv
import re
from datetime import datetime

# Nginx 로그 파싱용 정규식
log_pattern = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<url>\S+) \S+" (?P<status>\d+) \S+'
)

run_id = "SCENARIO-B-001"
log_file_path = "lab/samples/nginx/baseline-001.log"
output_csv = "lab/scenarios/scenario-b/request-details.csv"

parsed_requests = []

# 1. 실제 로그 읽기 및 파싱
with open(log_file_path, "r", encoding="utf-8") as f:
    for idx, line in enumerate(f, start=1):
        match = log_pattern.match(line)
        if match:
            data = match.groupdict()
            # 시간 형식 변환 (ISO 8601 UTC)
            dt = datetime.strptime(data["time"].split(" ")[0], "%d/%b/%Y:%H:%M:%S")
            time_utc = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            
            # 7개 컬럼 규격에 맞게 데이터 매핑
            parsed_requests.append({
                "run_id": run_id,
                "request_index": idx,
                "timestamp_utc": time_utc,
                "method": data["method"],
                "endpoint": data["url"],
                "status_code": int(data["status"]),
                "result_status": "success" if int(data["status"]) < 400 else "failed"
            })

# 2. request-details.csv에 7개 컬럼 규격으로 저장
fieldnames = ["run_id", "request_index", "timestamp_utc", "method", "endpoint", "status_code", "result_status"]

with open(output_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(parsed_requests)

print(f"[*] 총 {len(parsed_requests)}개의 로그가 규격에 맞게 {output_csv}에 저장되었습니다.")
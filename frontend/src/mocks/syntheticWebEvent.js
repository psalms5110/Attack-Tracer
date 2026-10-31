// API Event 응답(EventView)의 가상 데이터예요. (evt_synthetic_web_001)
// raw_ref / raw_event / source_fields 는 API Event에 포함되지 않아요. (api-contract.md 3장)
// docs/specs/schemas/event-view.schema.json 과 한 번 대조해 보세요.
export const syntheticWebEvent = {
  schema_version: '0.1.0',
  event_id: 'evt_synthetic_web_001',
  timestamp: '2026-10-14T15:00:01Z',
  source_type: 'nginx',
  event_category: 'web',
  event_action: 'http_request',
  host: null,
  user: null,
  process: null,
  src_ip: '192.0.2.30',
  src_port: null,
  dst_ip: null,
  dst_port: null,
  http: {
    method: 'GET',
    url_path: '/vulnerabilities/sqli/?id=1%27',
    status_code: 200,
  },
};
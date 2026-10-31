
export const detections = [
  {
    schema_version: '0.1.0',
    detection_id: 'det_synthetic_001',
    rule_id: 'DET-002',
    rule_version: '0.1.0',
    detected_at: '2026-10-14T15:00:02Z',
    detection_type: 'web_attack_attempt',
    severity: 'medium',
    confidence: null,
    reason: '가상 테스트 요청에 SQL Injection 의심 입력 패턴이 포함됨. 성공 여부는 확인되지 않음.',
    event_ids: ['evt_synthetic_web_001'],
    matched_fields: {
      'http.url_path': '/vulnerabilities/sqli/?id=1%27',
    },
    assessment: 'attack_attempt',
  },
];

export const eventsResponse = {
  items: [
    {
      schema_version: '0.1.0',
      event_id: 'evt_base001_nginx_001',
      timestamp: '2026-10-14T12:48:02Z',
      source_type: 'nginx',
      event_category: 'web',
      event_action: 'http_request',
      host: null,
      user: null,
      process: null,
      src_ip: '192.0.2.10',
      src_port: null,
      dst_ip: null,
      dst_port: null,
      http: {
        method: 'GET',
        url_path: '/',
        status_code: 200,
      },
    },
  ],
  total: 1,
  limit: 20,
  offset: 0,
};
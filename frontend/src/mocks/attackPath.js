
export const attackPath = {
  incident_id: 'inc_synthetic_001',
  nodes: [
    { node_id: 'node_client', entity_type: 'ip', label: '192.0.2.30' },
    { node_id: 'node_web', entity_type: 'service', label: 'DVWA HTTP' },
  ],
  edges: [
    {
      edge_id: 'edge_001',
      from_node: 'node_client',
      to_node: 'node_web',
      relation: 'http_request',
      evidence_kind: 'observed',
      event_ids: ['evt_synthetic_web_001'],
      reason_id: null,
    },
  ],
};
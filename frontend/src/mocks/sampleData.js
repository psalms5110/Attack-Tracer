import { eventsResponse } from './events';
import { syntheticWebEvent } from './syntheticWebEvent';
import { detections } from './detections';
import { incidents } from './incidents';
import { attackPath } from './attackPath';
import timeline from './mockTimeline.json';

// Sample-mode lookup pool for detail pages. Detail API calls
// (GET /events/{id}, /detections/{id}, /incidents/{id}) are connected in Phase 10.
export const sampleEvents = [...eventsResponse.items, syntheticWebEvent];
export const sampleDetections = detections;
export const sampleIncidents = incidents;

// Incident ID → sample Timeline / Attack Path response (null = none stored).
const byIncident = (item) => (item && item.incident_id ? { [item.incident_id]: item } : {});
const timelines = byIncident(timeline);
const attackPaths = byIncident(attackPath);
export const getSampleTimeline = (incidentId) => timelines[incidentId] ?? null;
export const getSampleAttackPath = (incidentId) => attackPaths[incidentId] ?? null;

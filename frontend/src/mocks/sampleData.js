import { eventsResponse } from './events';
import { syntheticWebEvent } from './syntheticWebEvent';
import { detections } from './detections';
import { incidents } from './incidents';

// Sample-mode lookup pool for detail pages. Detail API calls
// (GET /events/{id}, /detections/{id}, /incidents/{id}) are connected in Phase 10.
export const sampleEvents = [...eventsResponse.items, syntheticWebEvent];
export const sampleDetections = detections;
export const sampleIncidents = incidents;

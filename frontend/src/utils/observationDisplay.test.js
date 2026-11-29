import test from 'node:test';
import assert from 'node:assert/strict';
import { readEventDisplay, eventActionLabel, relationLabel } from './observationDisplay.js';
import { fetchControlledEventDetail } from './eventsApi.js';
const event = { event_id:'e1', timestamp:'2026-11-30T00:00:00Z', source_type:'nginx',
  event_category:'web', action_code:'http_request', http_method:'GET', http_status:302 };
test('controlled Event permits only fixed fields and compatible action and HTTP values', () => {
  assert.deepEqual(readEventDisplay(event,'e1'), event);
  for (const item of [{...event, url_path:'/private'}, {...event, action_code:'private'},
    {...event, source_type:'auditd'}, {...event, event_category:'host'},
    {...event, http_method:'private'}, {...event, http_status:true},
    {...event, http_status:600}, {...event, event_id:'e2'}, {...event, action_code:null}]) {
    assert.throws(() => readEventDisplay(item,'e1'));
  }
});
test('only known labels with the correct category or evidence kind are emitted', () => {
  assert.equal(eventActionLabel('host','process_exec'),'Process execution observed');
  assert.equal(eventActionLabel('web','private'),null);
  assert.equal(eventActionLabel('web','flow'),null);
  assert.equal(relationLabel('inferred','candidate_web_precedes_host'),'Web / Host association (inferred)');
  assert.equal(relationLabel('observed','candidate_web_precedes_host'),null);
  assert.equal(relationLabel('inferred','private'),null);
});
test('controlled Event detail uses a single safe GET and rejects added fields', async () => {
  const fake = async (url, options) => {
    assert.equal(url,'/api/v1/events/e1/display');
    assert.equal(options.method,'GET');
    return {ok:true, headers:{get:()=> 'application/json'}, json:async()=>event};
  };
  assert.deepEqual(await fetchControlledEventDetail({eventId:'e1',fetchImpl:fake}),event);
  await assert.rejects(fetchControlledEventDetail({eventId:'e1',fetchImpl:async()=>({
    ok:true,headers:{get:()=> 'application/json'},json:async()=>({...event,raw_ref:{}})
  })}));
});

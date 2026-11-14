"""Pure synthetic scenarios; never substitute for Lab Ground Truth."""
import copy
from datetime import datetime, timedelta, timezone
import json
import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from detection_engine.recon_web import correlate_recon_web

BASE = datetime(2026, 11, 14, 10, 0, tzinfo=timezone.utc)

def event(eid, offset, source='suricata', action='flow', port=0, flow_id=None):
    stamp = (BASE + timedelta(seconds=offset)).isoformat().replace('+00:00', 'Z')
    return {
        'schema_version': '0.1.0', 'event_id': eid, 'timestamp': stamp,
        'source_type': source, 'event_category': 'network' if action == 'flow' else 'web',
        'event_action': action, 'src_ip': '192.0.2.10', 'dst_ip': '192.0.2.20',
        'dst_port': port if action == 'flow' else 80,
        'source_fields': {'proto': 'TCP', 'flow_id': flow_id},
        'raw_ref': {'source_id': 'verified-lab-collection-a', 'record_locator': 'synthetic#' + eid},
        'http': None if action == 'flow' else {'method': 'GET', 'url_path': '/vulnerabilities/sqli/?id=1%27', 'status_code': 200},
    }

def det(did, rule, ids):
    return {
        'schema_version': '0.1.0', 'detection_id': did,
        'rule_id': rule, 'rule_version': '0.1.0',
        'detection_type': 'network_recon' if rule == 'DET-001' else 'web_attack_attempt',
        'assessment': 'suspicious_activity',
        'event_ids': ids,
        'matched_fields': {'time_window_seconds': 60, 'unique_dst_port_count': 4} if rule == 'DET-001' else {},
    }

class CorrelationGateTests(unittest.TestCase):
    def setUp(self):
        self.events = [event('r'+str(i), i*2, port=p, flow_id=i) for i,p in enumerate((22,80,443,8000),1)]
        self.events.append(event('web', 100, action='http_request'))
        self.detections = [det('det_recon', 'DET-001', [x['event_id'] for x in self.events[:4]]), det('det_web','DET-002',['web'])]
        self.manifest = {
            'schema_version':'0.1.0', 'run_id':'synthetic-one-run', 'verification_ref':'private/synthetic-evidence-ref',
            'event_ids': [x['event_id'] for x in self.events],
            'identity_mapping_checked':True, 'clock_alignment_checked':True,
        }

    def run_gate(self, **kwargs):
        return correlate_recon_web(self.events,self.detections,verified_run=self.manifest,**kwargs)

    def test_positive_evidence_gated_candidate(self):
        result=self.run_gate()
        self.assertEqual(len(result),1)
        item=result[0]
        self.assertEqual(item['relation_type'], 'candidate_recon_precedes_web')
        self.assertEqual(item['evidence_kind'], 'inferred')
        self.assertEqual(item['detection_ids'],['det_recon','det_web'])
        self.assertEqual(len(item['event_ids']),5)
        self.assertNotIn('incident_id',item)
        self.assertEqual(item['matching_criteria']['observed_gap_seconds'],92.0)
        self.assertNotIn('192.0.2.10',json.dumps(item))
        self.assertNotIn('id=1%27',json.dumps(item))
        self.assertNotIn('private/',json.dumps(item))

    def test_no_manifest_is_no_match(self):
        self.assertEqual(correlate_recon_web(self.events,self.detections),[])

    def test_same_source_id_or_ip_alone_is_no_match(self):
        self.assertEqual(correlate_recon_web(self.events,self.detections,verified_run=None),[])

    def test_incomplete_attestation_is_rejected(self):
        for key in ('identity_mapping_checked','clock_alignment_checked'):
            m=dict(self.manifest, **{key:False})
            with self.assertRaisesRegex(ValueError,'unverified'):
                correlate_recon_web(self.events,self.detections,verified_run=m)

    def test_manifest_missing_proof_for_any_event_is_no_match(self):
        m=dict(self.manifest,event_ids=['web','r1','r2','r3'])
        self.assertEqual(correlate_recon_web(self.events,self.detections,verified_run=m),[])

    def test_manifest_missing_web_is_no_match(self):
        m=dict(self.manifest,event_ids=['r1','r2','r3','r4'])
        self.assertEqual(correlate_recon_web(self.events,self.detections,verified_run=m),[])

    def test_wrong_run_reference_does_not_link_independently(self):
        m=dict(self.manifest,event_ids=['r1','r2','r3','r4'],run_id='RECON-001')
        self.assertEqual(correlate_recon_web(self.events,self.detections,verified_run=m),[])

    def test_before_recon_or_after_window_is_no_match(self):
        for offset in (1, 2001):
            ev=copy.deepcopy(self.events)
            ev[-1]['timestamp']=(BASE+timedelta(seconds=offset)).isoformat().replace('+00:00','Z')
            self.assertEqual(correlate_recon_web(ev,self.detections,verified_run=self.manifest),[])

    def test_different_src_or_dst_is_no_match(self):
        for field in ('src_ip','dst_ip'):
            ev=copy.deepcopy(self.events)
            ev[-1][field]='192.0.2.99'
            self.assertEqual(correlate_recon_web(ev,self.detections,verified_run=self.manifest),[])

    def test_missing_web_destination_is_error_not_guess(self):
        ev=copy.deepcopy(self.events)
        ev[-1]['dst_ip']=None
        with self.assertRaisesRegex(ValueError,'IP address'):
            correlate_recon_web(ev,self.detections,verified_run=self.manifest)

    def test_invalid_recon_unique_ports_is_rejected(self):
        ev=copy.deepcopy(self.events)
        ev[2]['dst_port']=ev[1]['dst_port']
        with self.assertRaisesRegex(ValueError,'inconsistent'):
            correlate_recon_web(ev,self.detections,verified_run=self.manifest)

    def test_invalid_recon_flow_id_is_rejected(self):
        ev=copy.deepcopy(self.events)
        ev[2]['source_fields']['flow_id']=ev[1]['source_fields']['flow_id']
        with self.assertRaisesRegex(ValueError,'inconsistent'):
            correlate_recon_web(ev,self.detections,verified_run=self.manifest)

    def test_different_recon_source_ids_are_rejected(self):
        ev=copy.deepcopy(self.events)
        ev[1]['raw_ref']['source_id']='a-different-collection'
        with self.assertRaisesRegex(ValueError,'inconsistent'):
            correlate_recon_web(ev,self.detections,verified_run=self.manifest)

    def test_unverified_or_fake_detection_is_rejected(self):
        d=copy.deepcopy(self.detections)
        d[0]['assessment']='confirmed_activity'
        with self.assertRaisesRegex(ValueError,'unsupported'):
            correlate_recon_web(self.events,d,verified_run=self.manifest)

    def test_missing_referenced_event_is_error(self):
        with self.assertRaisesRegex(ValueError,'missing Event'):
            correlate_recon_web(self.events[:-1],self.detections,verified_run=self.manifest)

    def test_ambiguous_two_web_detections_are_not_guessed(self):
        ev=copy.deepcopy(self.events)
        web2=copy.deepcopy(ev[-1]);web2['event_id']='web2';web2['timestamp']=(BASE+timedelta(seconds=110)).isoformat().replace('+00:00','Z')
        ev.append(web2)
        d=self.detections+[det('det_web2','DET-002',['web2'])]
        m=dict(self.manifest,event_ids=self.manifest['event_ids']+['web2'])
        self.assertEqual(correlate_recon_web(ev,d,verified_run=m),[])

    def test_deterministic_reordering(self):
        self.assertEqual(self.run_gate(),correlate_recon_web(list(reversed(self.events)),list(reversed(self.detections)),verified_run=self.manifest))

    def test_bad_time_window_input_fails(self):
        for w in (0, -1, 3601, True, float('nan'),float('inf')):
            with self.subTest(w=w):
                with self.assertRaises(ValueError):
                    self.run_gate(window_seconds=w)

    def test_scope_version_fields_and_duplicates_rejected(self):
        for updates in ({'schema_version':'0.0.1'},{'event_ids':['r1','r1']},{'verification_ref':''}):
            with self.assertRaises(ValueError):
                correlate_recon_web(self.events,self.detections,verified_run=dict(self.manifest,**updates))

    def test_validation_does_not_mutate_input(self):
        before=copy.deepcopy([self.events,self.detections,self.manifest])
        self.run_gate()
        self.assertEqual(before,[self.events,self.detections,self.manifest])

if __name__=='__main__':
    unittest.main()

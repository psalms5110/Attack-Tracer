"""DET-001 differential tests against frozen #151 greedy search."""
from copy import deepcopy
from datetime import timedelta
import random
import unittest
from unittest.mock import patch
import detection_engine.recon as recon_module
from reference_det001_eager import eager_detect_det001

from detection_engine.recon import detect_det001
from reference_det001 import reference_detect_det001
from test_incident_integration import BASE, flow, stamp


def record(i, port, fid, seconds, partition="test"):
    row = flow(i+1, port)
    eid = f"diff_{i:06d}"
    row.update(event_id=eid, timestamp=stamp(seconds),
               source_fields={"proto":"TCP","flow_id":fid},
               raw_ref={"source_id":partition,"record_locator":eid})
    return row


class ReconWindowBoundTests(unittest.TestCase):
    def compare(self, events, **kwargs):
        before = deepcopy(events)
        expected = reference_detect_det001(events, detected_at=BASE, **kwargs)
        actual = detect_det001(events, detected_at=BASE, **kwargs)
        self.assertEqual(expected, actual)
        self.assertEqual(expected, eager_detect_det001(events, detected_at=BASE, **kwargs))
        self.assertEqual(before, events)
        self.assertEqual(actual, detect_det001(list(reversed(events)), detected_at=BASE, **kwargs))
        return actual

    def test_dense_negative_and_positive(self):
        self.assertEqual(self.compare([record(i,443,i,0) for i in range(512)]), [])
        self.assertEqual(len(self.compare([record(i,8000+i%4,i,0) for i in range(128)])),32)

    def test_bound_is_necessary_not_sufficient_and_greedy_order_preserved(self):
        # Distinct ports/flows each reach two, but the first choice blocks both
        # later observations. The reference retries the next start.
        rows = [record(0,80,1,0),record(1,80,2,0),record(2,81,1,0)]
        result = self.compare(rows,min_ports=2)
        self.assertEqual([r["event_ids"] for r in result],[["diff_000001","diff_000002"]])
        # Distinct sets alone cannot establish a greedy candidate.
        rows = [record(0,80,1,0),record(1,81,1,0),record(2,82,2,0),record(3,82,3,0)]
        self.assertEqual(self.compare(rows,min_ports=3), [])

    def test_inclusive_boundary_and_separated_windows(self):
        rows = [record(i,8000+i,i,t) for i,t in enumerate((0,1,2,60))]
        self.assertEqual(len(self.compare(rows)),1)
        rows[-1]["timestamp"] = stamp(60.000001)
        self.assertEqual(self.compare(rows),[])
        # Port diversity exists across the group but never inside one window.
        rows = [record(i,8000+i%4,i,(i//16)*61) for i in range(64)]
        for i,r in enumerate(rows):
            r["dst_port"] = 8000+i//16
        self.assertEqual(self.compare(rows),[])

    def test_randomized_differential(self):
        rng = random.Random(5110)
        for trial in range(600):
            rows = []
            for i in range(rng.randint(0,75)):
                fid = rng.randrange(1,18)
                if rng.randrange(2):
                    fid = str(fid)
                r = record(i,8000+rng.randrange(12),fid,
                           rng.choice([0,1,2,5,60,60.000001,61,120]),
                           partition=str(rng.randrange(1,4)))
                if rng.randrange(9)==0:
                    r["source_fields"]["proto"]="UDP"
                if rng.randrange(10)==0:
                    r["src_ip"]="192.0.2.99"
                rows.append(r)
            rng.shuffle(rows)
            with self.subTest(trial=trial):
                self.compare(rows,min_ports=rng.randint(2,12),
                             window_seconds=rng.choice([0.000001,1,5,60,600]))

    def test_positive_fast_path_does_not_construct_bound(self):
        rows = [record(i,8000+i%4,i+1,0) for i in range(129)]
        with patch.object(recon_module, "_eligible_starts", wraps=recon_module._eligible_starts) as bound:
            actual = detect_det001(rows, detected_at=BASE)
            self.assertEqual(len(actual),32)
            bound.assert_not_called()
        self.assertEqual(actual,reference_detect_det001(rows,detected_at=BASE))

    def test_mixed_group_constructs_only_suffix_bound_once(self):
        rows = [record(i,8000+i,i+1,0) for i in range(4)]
        rows += [record(i,443,i+1,61) for i in range(4,20)]
        rows += [record(i,8000+i%4,i+1,122) for i in range(20,24)]
        expected = reference_detect_det001(rows,detected_at=BASE)
        with patch.object(recon_module, "_eligible_starts", wraps=recon_module._eligible_starts) as bound:
            actual = detect_det001(rows,detected_at=BASE)
            self.assertEqual(actual,expected)
            self.assertEqual(len(actual),2)
            bound.assert_called_once()
            self.assertEqual(bound.call_args.args[0][0][1],"diff_000005")
            self.assertEqual(len(bound.call_args.args[0]),19)

    def test_short_group_and_tail_still_validate_inputs(self):
        rows = [record(i,443,i+1,0) for i in range(3)]
        with patch.object(recon_module, "_eligible_starts", wraps=recon_module._eligible_starts) as bound:
            self.assertEqual(detect_det001(rows,detected_at=BASE),[])
            bound.assert_not_called()
        rows[-1]["timestamp"] = "invalid"
        with self.assertRaises(ValueError):
            detect_det001(rows,detected_at=BASE)

    def test_invalid_input_still_rejected_before_bound(self):
        base = record(0,443,1,0)
        for rows in ([base,base], [base,dict(record(1,443,2,0),timestamp="bad")]):
            for fn in (reference_detect_det001,detect_det001):
                with self.assertRaises(ValueError):
                    fn(rows,detected_at=BASE)


if __name__ == "__main__":
    unittest.main()

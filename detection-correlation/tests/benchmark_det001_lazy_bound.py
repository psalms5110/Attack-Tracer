"""Three-way same-run DET-001 comparison; descriptive synthetic timing only."""
from __future__ import annotations
import argparse
import gc
import json
import os
import platform
from statistics import median
from time import perf_counter_ns

from benchmark_det001_window_bound import workloads
from benchmark_scenario_b_stages import MAX_FLOWS, flow_workload
from reference_det001 import reference_detect_det001
from reference_det001_eager import eager_detect_det001
from detection_engine.recon import detect_det001
from test_incident_integration import BASE, stamp


def mixed_workload(size):
    rows = flow_workload(size, "dense_four_ports")
    # Positive prefix, dense negative middle, positive suffix in same group.
    # Distinct observation windows ensure the negative middle cannot borrow
    # diversity from the positive regions.
    a, b = size//4, size-size//4
    for i,row in enumerate(rows):
        if a<=i<b:
            row["dst_port"]=443
            row["timestamp"]=stamp(61)
        elif i>=b:
            row["timestamp"]=stamp(122)
    return rows


def benchmark(sizes,repeats=3):
    if (not isinstance(sizes,(list,tuple)) or not 1<=len(sizes)<=3
            or len(set(sizes))!=len(sizes)
            or any(type(n) is not int or not 16<=n<=MAX_FLOWS for n in sizes)
            or type(repeats) is not int or not 1<=repeats<=5):
        raise ValueError("invalid benchmark configuration")
    operations={"original":reference_detect_det001,
                "eager":eager_detect_det001,"lazy":detect_det001}
    names=tuple(operations)
    results=[]
    for size in sorted(sizes):
        for kind,events in [*workloads(size),("mixed_positive_negative",mixed_workload(size))]:
            expected=operations["original"](events,detected_at=BASE)
            for name in names[1:]:
                if operations[name](events,detected_at=BASE)!=expected:
                    raise ValueError("warmup result differs")
            if kind=="mixed_positive_negative" and size%16==0 and len(expected)!=size//8:
                raise ValueError("unexpected mixed fixture count")
            samples={name:[] for name in names}
            for i in range(repeats):
                # Three runs rotate each method through each position once.
                offset=i%len(names)
                for name in names[offset:]+names[:offset]:
                    gc.collect()
                    start=perf_counter_ns()
                    actual=operations[name](events,detected_at=BASE)
                    elapsed=perf_counter_ns()-start
                    if elapsed<=0 or actual!=expected:
                        raise ValueError("measured result differs")
                    samples[name].append(elapsed)
            med={name:median(values) for name,values in samples.items()}
            results.append(dict(workload=kind,event_count=size,detection_count=len(expected),
                                samples_ns=samples,median_ns=med,
                                speedup_vs_original=med["original"]/med["lazy"],
                                reduction_vs_original_percent=100*(1-med["lazy"]/med["original"]),
                                reduction_vs_eager_percent=100*(1-med["lazy"]/med["eager"])))
    return dict(schema_version="1.0",dataset_kind="synthetic",repeats=repeats,
                warmups_per_operation=1,output_equality_checked=True,
                environment=dict(python=platform.python_version(),os=platform.system(),
                                 machine=platform.machine(),logical_cpu_count=os.cpu_count()),
                database_written=False,real_lab_measured=False,results=results)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes",type=int,nargs="+",default=[128,512,2048])
    parser.add_argument("--repeats",type=int,default=3)
    args=parser.parse_args()
    print("PERF_DET001_LAZY="+json.dumps(benchmark(args.sizes,args.repeats),sort_keys=True,allow_nan=False))

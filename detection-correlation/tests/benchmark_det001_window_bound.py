"""Paired same-run comparison against frozen #151 search; no latency SLA."""
from __future__ import annotations
import argparse
import gc
import json
import platform
import os
from statistics import median
from time import perf_counter_ns

from benchmark_scenario_b_stages import flow_workload, MAX_FLOWS
from reference_det001 import reference_detect_det001
from detection_engine.recon import detect_det001
from test_incident_integration import BASE, stamp


def workloads(size):
    for kind in ("dense_single_port","dense_four_ports","isolated_groups"):
        yield kind,flow_workload(size,kind)
    rows = flow_workload(size,"dense_single_port")
    for i,row in enumerate(rows):
        # Globally >=4 ports but each port occupies a disjoint time group.
        part = min(3, i*4//size)
        row["dst_port"] = 8000+part
        row["timestamp"] = stamp(61*part)
    yield "separated_port_windows", rows


def benchmark(sizes, repeats=3):
    if (not 1<=len(sizes)<=3 or len(set(sizes))!=len(sizes)
            or any(type(n) is not int or not 4<=n<=MAX_FLOWS for n in sizes)
            or type(repeats) is not int or not 1<=repeats<=5):
        raise ValueError("invalid comparison configuration")
    rows = []
    operations = {"reference":reference_detect_det001,"optimized":detect_det001}
    for size in sorted(sizes):
        for kind,events in workloads(size):
            expected = operations["reference"](events, detected_at=BASE)
            if operations["optimized"](events, detected_at=BASE)!=expected:
                raise ValueError("warmup output differs")
            samples = {name:[] for name in operations}
            for i in range(repeats):
                # Alternate order to reduce systematic warm/cache bias.
                order = ("reference","optimized") if i%2==0 else ("optimized","reference")
                for name in order:
                    gc.collect()
                    start=perf_counter_ns()
                    actual=operations[name](events,detected_at=BASE)
                    elapsed=perf_counter_ns()-start
                    if elapsed<=0 or actual!=expected:
                        raise ValueError("measured output differs")
                    samples[name].append(elapsed)
            med={name:median(values) for name,values in samples.items()}
            rows.append(dict(workload=kind,event_count=size,detection_count=len(expected),
                             samples_ns=samples,median_ns=med,
                             speedup=med["reference"]/med["optimized"],
                             reduction_percent=100*(med["reference"]-med["optimized"])/med["reference"]))
    return dict(schema_version="1.0",dataset_kind="synthetic",repeats=repeats,
                warmups_per_operation=1,output_equality_checked=True,
                environment=dict(python=platform.python_version(),os=platform.system(),
                                 machine=platform.machine(),logical_cpu_count=os.cpu_count()),
                database_written=False,real_lab_measured=False,results=rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes",type=int,nargs="+",default=[128,512,2048])
    parser.add_argument("--repeats",type=int,default=3)
    args=parser.parse_args()
    print("PERF_PAIRED="+json.dumps(benchmark(args.sizes,args.repeats),sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()

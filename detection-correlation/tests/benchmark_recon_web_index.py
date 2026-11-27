"""Same-run comparison for dense/partitioned Recon-Web candidates."""
from __future__ import annotations
import argparse
import gc
import json
import os
import platform
from statistics import median
from time import perf_counter_ns

from benchmark_scenario_b_stages import correlation_workload
from test_recon_web_index import partitioned_fixture
from detection_engine.recon_web import correlate_recon_web
from reference_recon_web import reference_correlate_recon_web


def benchmark(sizes,repeats=3):
    if (not 1<=len(sizes)<=4 or len(set(sizes))!=len(sizes)
            or any(type(n) is not int or not 1<=n<=128 for n in sizes)
            or type(repeats) is not int or not 1<=repeats<=5):
        raise ValueError("invalid comparison configuration")
    results=[]
    for n in sorted(sizes):
        for kind in ("dense_competing","partitioned_unique"):
            if kind=="dense_competing":
                events,dets,manifest=correlation_workload(n)
            else:
                events,dets,manifest=partitioned_fixture(n)
            ops={"reference":reference_correlate_recon_web,"indexed":correlate_recon_web}
            def call(name):
                return ops[name](events,dets,verified_run=manifest)
            expected=call("reference")
            expected_count = n if kind == "partitioned_unique" else int(n == 1)
            if len(expected) != expected_count:
                raise ValueError(f"unexpected reference count: {kind}, size={n}, "
                                 f"expected={expected_count}, actual={len(expected)}")
            if call("indexed") != expected:
                raise ValueError(f"indexed/reference output differs: {kind}, size={n}")
            samples={name:[] for name in ops}
            for i in range(repeats):
                for name in (("reference","indexed") if i%2==0 else ("indexed","reference")):
                    gc.collect()
                    start=perf_counter_ns()
                    actual=call(name)
                    elapsed=perf_counter_ns()-start
                    if elapsed<=0 or actual!=expected:
                        raise ValueError("measured output differs")
                    samples[name].append(elapsed)
            med={k:median(v) for k,v in samples.items()}
            results.append(dict(workload=kind,candidates_per_side=n,emitted=len(expected),
                                eligible_pairs=n*n if kind=="dense_competing" else n,
                                samples_ns=samples,median_ns=med,
                                speedup=med["reference"]/med["indexed"],
                                reduction_percent=100*(1-med["indexed"]/med["reference"])))
    return dict(schema_version="1.0",dataset_kind="synthetic",output_equality_checked=True,
                repeats=repeats,environment=dict(python=platform.python_version(),os=platform.system(),
                machine=platform.machine(),logical_cpu_count=os.cpu_count()),
                results=results,database_written=False,real_lab_measured=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes",type=int,nargs="+",default=[1,16,64,128])
    parser.add_argument("--repeats",type=int,default=3)
    args=parser.parse_args()
    print("PERF_RECON_WEB="+json.dumps(benchmark(args.sizes,args.repeats),sort_keys=True,allow_nan=False))

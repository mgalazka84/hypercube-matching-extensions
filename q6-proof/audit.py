#!/usr/bin/env python3
"""Regenerate, stream and independently verify every path-cover certificate."""
import argparse
import csv
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

from replay import verify_port_orbits

ROOT = Path(__file__).resolve().parent
HEADER = "required,extra,labelled_maximal_matchings,representatives,path_covers"

def build(directory, source, compiler, standard):
    executable = directory / source
    subprocess.run([compiler, "-O3", "-std=" + standard, str(ROOT / (source + ".cpp")),
                    "-o", str(executable)], check=True)
    return executable

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1, help="number of concurrent pipelines")
    parser.add_argument("--output", type=Path, help="write the verified counts to this CSV file")
    parser.add_argument("--compiler", default=os.environ.get("CXX","c++"))
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    with (ROOT / "ports.csv").open(newline="") as stream:
        jobs = [(row["required"], row["extra"]) for row in csv.DictReader(stream)]
    coverage = verify_port_orbits(jobs)
    print(f"Checked {len(jobs)} distinct orbits covering {coverage} labelled port sets.", flush=True)
    with tempfile.TemporaryDirectory() as work:
        directory=Path(work)
        census_exe=build(directory,"count_maximal",args.compiler,"c++20")
        emit=build(directory,"verify_interface",args.compiler,"c++17")
        audit=build(directory,"check_stream",args.compiler,"c++17")
        # This independent enumerator chooses partners on the even side of Q5.
        census=directory / "census.txt"
        archived=(ROOT / "census.txt").read_text(encoding="ascii")
        masks=[row.split()[0] for row in archived.splitlines()]
        with census.open("w") as out:
            subprocess.run([str(census_exe), *masks], stdout=out, check=True)
        if census.read_text(encoding="ascii") != archived:
            raise RuntimeError("Independent maximal-matching census mismatch")
        def verify(row):
            with subprocess.Popen([str(emit),*row,"--emit"],stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as generator:
                try:
                    check = subprocess.run([str(audit),*row,str(census)], stdin=generator.stdout,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                finally:
                    generator.stdout.close()
                diagnostics=generator.stderr.read().decode()
                rc=generator.wait()
            if rc or check.returncode:
                raise RuntimeError(f"{row}: generator {rc}: {diagnostics}; verifier: {check.stderr}")
            verified=check.stdout.strip()
            fields=verified.split(",")
            gen=diagnostics.strip().split(",")
            if len(fields)!=5 or fields[:2]!=list(row) or len(gen)!=7 or fields[2:]!=gen[4:]:
                raise RuntimeError(f"Independently computed counts disagree for {row}")
            print(verified,flush=True)
            return verified
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            result=list(pool.map(verify,jobs))
    report=HEADER+"\n"+"\n".join(result)+"\n"
    reference=ROOT / "audited.csv"
    if reference.is_file() and reference.read_text(encoding="ascii") != report:
        raise RuntimeError("Audit differs from the reference run")
    if args.output:
        args.output.write_text(report,encoding="ascii")
    print("All labelled local maximal matchings and all required pairings are covered.",flush=True)
if __name__=="__main__":
    main()

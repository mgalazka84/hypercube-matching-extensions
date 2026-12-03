#!/usr/bin/env python3
"""Verify the boundary orbits and repeat the finite Q5 checks."""
import argparse
import csv
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
HEADER = "required,extra,stabilizer,auxiliary_pairings,maximal,representatives,cycles"

def mask(labels):
    return sum(1 << x for x in labels)

def verify_port_orbits(rows):
    permutations = []
    for order in itertools.permutations(range(5)):
        permutations.append([sum(((v >> i) & 1) << j for i, j in enumerate(order))
                             for v in range(32)])
    covered = set()
    for required, extra in rows:
        positions = [v for v in range(32) if int(required, 16) >> v & 1]
        images = {mask([v ^ shift for v in (table[x] for x in positions)])
                  for table in permutations for shift in range(32)}
        if covered.intersection(images):
            raise ValueError(f"duplicate port orbit {required}")
        covered.update(images)
    needed = {mask(vertices)
              for count in (2, 3, 4)
              for vertices in itertools.combinations(range(32), count)
              if count != 2 or (vertices[0] ^ vertices[1]).bit_count() % 2 == 0}
    if covered != needed:
        raise ValueError(f"port catalogue mismatch ({len(covered ^ needed)} sets)")
    return len(covered)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1, help="parallel port configurations")
    parser.add_argument("--compiler", default="c++", help="C++17 compiler")
    parser.add_argument("--output", type=Path, help="write the full CSV result")
    args = parser.parse_args()
    with (ROOT / "ports.csv").open(newline="") as stream:
        rows = [(row["required"], row["extra"]) for row in csv.DictReader(stream)]
    coverage = verify_port_orbits(rows)
    print(f"Verified {len(rows)} orbits covering {coverage} port sets.", flush=True)
    with tempfile.TemporaryDirectory() as work:
        executable = Path(work) / "verify_interface"
        subprocess.run([args.compiler, "-O3", "-std=c++17", str(ROOT / "verify_interface.cpp"),
                        "-o", str(executable)], check=True)
        def run_case(row):
            run = subprocess.run([str(executable), *row], check=True, stdout=subprocess.PIPE,
                                 encoding="utf-8")
            line = run.stdout.strip()
            fields = line.split(",")
            if len(fields) != 7 or fields[:2] != list(row):
                raise ValueError(f"unexpected verifier output {line!r}")
            if any(int(count) <= 0 for count in fields[2:]):
                raise ValueError(f"missing checks for {row}")
            print(line, flush=True)
            return line
        with ThreadPoolExecutor(max_workers=args.jobs) as executor:
            data = list(executor.map(run_case, rows))
    report = HEADER + "\n" + "\n".join(data) + "\n"
    expected = ROOT / "expected.csv"
    if expected.exists() and report != expected.read_text(encoding="utf-8"):
        raise ValueError("the computed CSV differs from expected.csv")
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    print("All local interface checks passed.", flush=True)

if __name__ == "__main__":
    main()

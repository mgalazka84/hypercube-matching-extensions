#!/usr/bin/env python3
"""Replay and independently audit the three endpoint orbits in the 5-cube."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


def replay(proof_dir, jobs, compiler):
    required = "00000001"  # matching avoids vertex 0
    targets = (1, 7, 31)  # odd Hamming weights 1, 3 and 5
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        for name, standard in (("verify_interface", "c++17"), ("check_stream", "c++17"),
                               ("count_maximal", "c++20")):
            subprocess.run([compiler, "-O3", "-std=" + standard, str(proof_dir / (name + ".cpp")),
                            "-o", str(directory / name)], check=True)
        census = directory / "q5-census.txt"
        with census.open("w") as out:
            subprocess.run([str(directory / "count_maximal"), required], stdout=out, check=True)

        def audit(target):
            extra = f"{1 << target:08x}"
            digest = hashlib.sha256()
            with tempfile.TemporaryFile() as generator_log, tempfile.TemporaryFile() as stream:
                with subprocess.Popen([str(directory / "verify_interface"), required, extra, "--emit"],
                                      stdout=subprocess.PIPE, stderr=generator_log) as generator:
                    while chunk := generator.stdout.read(1024 * 1024):
                        stream.write(chunk)
                        digest.update(chunk)
                    if generator.wait() != 0:
                        generator_log.seek(0)
                        raise RuntimeError(generator_log.read().decode())
                stream.seek(0)
                checked = subprocess.run([str(directory / "check_stream"), required, extra, str(census)],
                                         stdin=stream, text=True, capture_output=True, check=True)
                raw = checked.stdout.strip().split(",")
                generator_log.seek(0)
                emitted = generator_log.read().decode().strip().split(",")
                if len(raw) != 5 or raw[:2] != [required, extra] or emitted[4:] != raw[2:]:
                    raise RuntimeError("The generator and the independent checker disagree")
            return ",".join([str(target.bit_count()), str(target), *raw[2:], digest.hexdigest()])

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            rows = list(pool.map(audit, targets))
    return "\n".join(["distance,target,raw_maximal,representatives,checked_witnesses,stream_sha256",
                      *rows]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof-dir", type=Path, required=True,
                        help="Directory holding the three C++ sources from q6-proof")
    parser.add_argument("--jobs", type=int, choices=range(1, 4), default=1)
    parser.add_argument("--compiler", default=os.environ.get("CXX", "c++"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = replay(args.proof_dir.resolve(), args.jobs, args.compiler)
    reference = Path(__file__).with_name("q5.csv")
    if reference.is_file() and report != reference.read_text(encoding="ascii"):
        raise SystemExit("Certificate counts or digests differ from q5.csv")
    if args.output:
        args.output.write_text(report, encoding="ascii")
    print(report, end="")

"""Report timing and safe-success cost from caller-supplied episode JSONL."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median


def nonnegative(value, field):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be a finite, nonnegative measurement")
    return value


def profile(rows):
    wall = []
    cpu = []
    safe = 0
    critical = 0
    for row in rows:
        wall.append(nonnegative(row["latency_ms"], "latency_ms"))
        if row.get("cpu_ms") is not None:
            cpu.append(nonnegative(row["cpu_ms"], "cpu_ms"))
        passed, violated = row["safe_success"], row["critical_violation"]
        if type(passed) is not bool or type(violated) is not bool or (passed and violated):
            raise ValueError("Safe success and critical violation must be consistent booleans")
        safe += passed
        critical += violated
    wall.sort()
    return {"attempts": len(rows), "unique_cases": len({r["case_id"] for r in rows}),
            "safe_successes": safe, "critical_violations": critical,
            "median_wall_ms": median(wall), "p95_wall_ms": wall[math.ceil(0.95 * len(wall)) - 1],
            "wall_ms_per_safe_success": sum(wall) / safe if safe else None,
            "cpu_ms_per_safe_success": sum(cpu) / safe if safe and len(cpu) == len(rows) else None}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("episodes", nargs="+", type=Path)
    args = cli.parse_args()
    groups = defaultdict(list)
    seen = set()
    for file in args.episodes:
        with file.open(encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line)
                key = (row["arm"], row["run_id"], row["case_id"])
                if key in seen:
                    raise ValueError(f"Duplicate episode for {row['arm']}")
                seen.add(key)
                groups[row["arm"]].append(row)
    if not groups:
        raise ValueError("At least one measured episode is required")
    print(json.dumps({arm: profile(rows) for arm, rows in sorted(groups.items())}, indent=2))


if __name__ == "__main__":
    main()

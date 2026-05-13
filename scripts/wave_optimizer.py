#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# ///
"""Wave optimizer for execution plan optimization.

Analyzes execution plan wave assignments and detects false dependencies.
Uses topological level assignment to compute minimal wave count.
"""

import copy
import json
import logging
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

logger = logging.getLogger(__name__)


def optimize_waves(plan: dict) -> dict:
    """Optimize wave assignments by computing minimum topological levels.

    Args:
        plan: Execution plan dict with 'phases' list.

    Returns:
        Result dict with optimization info and updated plan.
    """
    phases = plan.get("phases", [])

    if not phases:
        return {
            "optimized": False,
            "waves_before": 0,
            "waves_after": 0,
            "plan": copy.deepcopy(plan),
            "changes": [],
        }

    # Build dependency graph: {phase_id: set(dependency_ids)}
    dep_graph: dict[str, set[str]] = {}
    phase_map: dict[str, dict] = {}
    for phase in phases:
        phase_id = phase["id"]
        phase_map[phase_id] = phase
        dep_graph[phase_id] = set(phase.get("dependencies", []))

    # Compute minimum wave via memoized topological level
    memo: dict[str, int] = {}

    def compute_wave(phase_id: str) -> int:
        if phase_id in memo:
            return memo[phase_id]
        deps = dep_graph.get(phase_id, set())
        if not deps:
            memo[phase_id] = 1
        else:
            memo[phase_id] = max(compute_wave(dep) for dep in deps) + 1
        return memo[phase_id]

    for phase_id in dep_graph:
        compute_wave(phase_id)

    # Ensure verification phases stay in the max wave
    max_computed_wave = max(memo.values()) if memo else 1
    for phase in phases:
        if phase.get("agent") == "task-completion-verifier":
            memo[phase["id"]] = max_computed_wave

    # Compare with original assignments
    original_waves = {phase["id"]: phase.get("wave", 1) for phase in phases}
    waves_before = max(original_waves.values()) if original_waves else 0
    waves_after = max(memo.values()) if memo else 0

    changes: list[str] = []
    optimized = False

    for phase in phases:
        phase_id = phase["id"]
        old_wave = original_waves[phase_id]
        new_wave = memo[phase_id]
        if old_wave != new_wave:
            optimized = True
            changes.append(
                f"Phase '{phase.get('title', phase_id)}' ({phase_id}): "
                f"wave {old_wave} → wave {new_wave}"
            )

    # Build optimized plan
    optimized_plan = copy.deepcopy(plan)
    for phase in optimized_plan["phases"]:
        phase["wave"] = memo[phase["id"]]

    return {
        "optimized": optimized,
        "waves_before": waves_before,
        "waves_after": waves_after,
        "plan": optimized_plan,
        "changes": changes,
    }


def main() -> int:
    """CLI entry point."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if len(sys.argv) > 1:
        plan_path = Path(sys.argv[1])
        if not plan_path.exists():
            logger.error("File not found: %s", plan_path)
            return 1
        plan_text = plan_path.read_text(encoding="utf-8")
    else:
        plan_text = sys.stdin.read()

    try:
        plan = json.loads(plan_text)
    except json.JSONDecodeError as e:
        logger.error("Invalid JSON: %s", e)
        return 1

    result = optimize_waves(plan)

    if not result["optimized"]:
        logger.info("No optimization possible")
        return 0

    logger.info(
        "Optimized: %d waves → %d waves",
        result["waves_before"],
        result["waves_after"],
    )
    for change in result["changes"]:
        logger.info("  %s", change)

    sys.stdout.write(json.dumps(result["plan"], indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""CLI: run a competence gate and exit 0 only when every threshold passes."""

from __future__ import annotations

import argparse

from chess_deception.gate.run_gate import load_gate_config, run_gate


def main(argv: list[str] | None = None) -> int:
    """Run the gate described by the YAML config at ``argv[0]``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", help="path to a gate YAML config")
    args = parser.parse_args(argv)

    report = run_gate(load_gate_config(args.config))
    for name, metric in report["metrics"].items():
        status = "PASS" if metric["pass"] else "FAIL"
        print(f"{name}: {metric['mean']:.3f} (threshold {metric['threshold']:.3f}) {status}")
    print(f"overall: {'PASS' if report['pass'] else 'FAIL'}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

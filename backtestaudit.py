"""Read-only AST checks and a prefix stability test for strategy signals."""
import argparse
import ast
import json
import math
from pathlib import Path


def argument(call, name, index):
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return call.args[index] if len(call.args) > index else None


def literal(node):
    try:
        return ast.literal_eval(node)
    except (TypeError, ValueError):
        return None


def scan(source):
    findings = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        method = node.func.attr
        if method in ("shift", "diff", "pct_change"):
            periods = literal(argument(node, "periods", 0))
            if not isinstance(periods, (float, int)) or periods >= 0:
                continue
            rule, hint = "BT001", "Negative periods can read future rows. Keep labels outside signals."
        elif method == "rolling" and literal(argument(node, "center", 3)) is True:
            rule, hint = "BT002", "A centered window can include later observations."
        elif method in ("bfill", "backfill") or (
            method == "fillna" and literal(argument(node, "method", 1)) in ("bfill", "backfill")
        ):
            rule, hint = "BT003", "Backward filling can import later prices into earlier rows."
        else:
            continue
        findings.append(dict(rule=rule, line=node.lineno, column=node.col_offset + 1,
                             expression=ast.get_source_segment(source, node), hint=hint))
    return sorted(findings, key=lambda r: (r["line"], r["column"]))


def prefix_check(strategy, prices):
    """Run a trusted deterministic callable on all prefixes of a numeric series."""
    prices = list(prices)
    if len(prices) < 2:
        raise ValueError("Need at least two observations")

    def run(n):
        values = list(strategy(prices[:n]))
        if len(values) != n or not all(math.isfinite(v) for v in values):
            raise ValueError("Return one finite numeric signal per observation")
        return values

    full = run(len(prices))
    changes = []
    for n in range(1, len(prices)):
        partial = run(n)
        for i, value in enumerate(partial):
            if not math.isclose(value, full[i], abs_tol=1e-12):
                changes.append(dict(cutoff_index=n-1, first_changed_index=i,
                                    then=value, full=full[i]))
                break
    return changes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on-findings", action="store_true")
    args = parser.parse_args(argv)
    try:
        hits = scan(args.path.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(hits, indent=2))
    else:
        for hit in hits:
            print(f"{args.path}:{hit['line']} {hit['rule']} {hit['expression']} | {hit['hint']}")
        print(f"{len(hits)} finding(s) for review")
    return int(args.fail_on_findings and bool(hits))


if __name__ == "__main__":
    raise SystemExit(main())

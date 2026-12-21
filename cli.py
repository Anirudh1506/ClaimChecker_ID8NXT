"""Command-line interface for ClaimCheck."""
import argparse
import json
from pathlib import Path
import sys

from checker import check_answer


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Check an AI reply against a policy using local files.",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples
  python3 cli.py --demo
  python3 cli.py --reference policy.txt --answer reply.txt --json""",
    )
    parser.add_argument("--demo", action="store_true", help="check bundled examples")
    parser.add_argument("--reference", type=Path, help="UTF-8 policy file")
    parser.add_argument("--answer", type=Path, help="UTF-8 reply file")
    parser.add_argument("--json", action="store_true", help="print a JSON array of reports")
    args = parser.parse_args(argv)
    if args.demo:
        if args.reference or args.answer:
            parser.error("--demo cannot be combined with input files")
    elif not (args.reference and args.answer):
        parser.error("use --demo or provide both --reference and --answer")
    return args


def read_text(path):
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path} has invalid encoding. Save it as UTF-8.") from exc
    except OSError as exc:
        raise ValueError(f"Cannot read {path} ({exc.strerror}). Check the path and permissions.") from exc
    if not text.strip():
        raise ValueError(f"{path} is blank. Provide nonempty text.")
    return text


def build_reports(args):
    if not args.demo:
        results = check_answer(read_text(args.reference), read_text(args.answer))
        return [{"id": "input", "results": results}]

    path = Path(__file__).resolve().with_name("examples.json")
    cases = json.loads(read_text(path))
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected a nonempty list of cases.")
    reports = []
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or not all(
            isinstance(case.get(key), str) and case[key].strip()
            for key in ("id", "reference", "answer")
        ):
            raise ValueError(f"Check id, reference and answer in case {index}.")
        results = check_answer(case["reference"], case["answer"])
        reports.append({"id": case["id"], "results": results})
    return reports


def print_reports(reports):
    for report in reports:
        print(f"ClaimCheck | {report['id']}")
        for number, row in enumerate(report["results"], 1):
            print(f"  {number}. [{row['verdict'].upper()}] {row['claim']}")
            print(f"     Evidence: {row['evidence'] or 'None'}")
            print(f"     Reason:   {row['reason']}")
        print()


def main(argv=None):
    args = parse_args(argv)
    try:
        reports = build_reports(args)
    except ValueError as exc:
        source = "Check examples.json. " if args.demo else ""
        print(f"Error: {source}{exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
    else:
        print_reports(reports)
    return 0


if __name__ == "__main__":
    sys.exit(main())

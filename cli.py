"""Command-line interface for ClaimCheck."""
import argparse
import json
from pathlib import Path
import re
import sys

from checker import check_answer


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Check an AI reply against a policy using local files.",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples
  python3 cli.py --demo
  python3 cli.py --reference policy.txt --answer reply.txt --json
  python3 cli.py --batch --reference policies.txt --answer replies.txt

Start each batch reply with @@ ID on its own line. Use matching policy
headers or one unmarked policy for all replies.""",
    )
    parser.add_argument("--demo", action="store_true", help="check bundled examples")
    parser.add_argument("--reference", type=Path, help="UTF-8 policy file")
    parser.add_argument("--answer", type=Path, help="UTF-8 reply file")
    parser.add_argument("--json", action="store_true", help="print a JSON array of reports")
    parser.add_argument("--batch", action="store_true", help="pair text records by ID")
    args = parser.parse_args(argv)
    if args.demo:
        if args.reference or args.answer or args.batch:
            parser.error("--demo cannot be combined with input files or --batch")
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


def records(text, path):
    """Return None for an unmarked document, otherwise ordered ID-to-text pairs."""
    lines = text.splitlines()
    headers = [i for i, line in enumerate(lines) if line.lstrip().startswith("@@")]
    if not headers:
        return None
    if any(line.strip() for line in lines[:headers[0]]):
        raise ValueError(f"{path}: move text before the first header into a record.")
    entries = {}
    for start, end in zip(headers, headers[1:] + [len(lines)]):
        match = re.fullmatch(r"@@[ \t]+([\w.-]+)", lines[start].strip())
        if not match:
            raise ValueError(f"{path}:{start+1}: use @@ ID with letters, digits, _, . or -.")
        key = match[1]
        if key in entries:
            raise ValueError(f"{path}: duplicate ID {key}. Use unique IDs.")
        body = "\n".join(lines[start+1:end]).strip()
        if not body:
            raise ValueError(f"{path}: provide text for {key}.")
        entries[key] = body
    return entries


def file_reports(args):
    policy, reply = read_text(args.reference), read_text(args.answer)
    return text_reports(policy, reply, args.batch, args.reference, args.answer)


def text_reports(policy, reply, batch=False, policy_name="Policy", reply_name="Reply"):
    policies = records(policy, policy_name)
    replies = records(reply, reply_name)
    if not batch:
        if policies or replies:
            raise ValueError("Record headers detected. Use --batch or remove the headers.")
        return [{"id": "input", "results": check_answer(policy, reply)}]
    if not replies:
        raise ValueError(f"{reply_name}: start each answer with @@ ID on its own line.")
    if policies and policies.keys() != replies.keys():
        missing = sorted(replies.keys() - policies.keys())
        extra = sorted(policies.keys() - replies.keys())
        raise ValueError(f"Match record IDs. Missing policies: {missing}. Missing replies: {extra}.")
    return [
        {"id": key, "results": check_answer(policies[key] if policies else policy, body)}
        for key, body in replies.items()
    ]


def build_reports(args):
    if not args.demo:
        return file_reports(args)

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

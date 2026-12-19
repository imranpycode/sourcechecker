"""Run a check without the web server, database, or third-party packages."""
import argparse
import json
import sys
from pathlib import Path
from backend.checker import check_answer


def main():
    parser = argparse.ArgumentParser(description="Check answer claims against a reference document.")
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--answer", required=True, type=Path)
    parser.add_argument("--required-facts", type=Path, help="UTF-8 text file, one required fact per line")
    parser.add_argument("--json", action="store_true", help="Print structured JSON")
    args = parser.parse_args()
    try:
        facts = args.required_facts.read_text(encoding="utf-8-sig").splitlines() if args.required_facts else []
        result = check_answer(args.reference.read_text(encoding="utf-8-sig"),
                              args.answer.read_text(encoding="utf-8-sig"), [f for f in facts if f.strip()])
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(2, f"Error: {exc}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for claim in result["claims"]:
            print(f'{claim["claim_order"]}. [{claim["verdict"]}] {claim["claim_text"]}')
            print(f'   {claim["reason"]}')
            if claim["evidence_text"]:
                print(f'   Evidence: {claim["evidence_text"]}')
        for fact in result["fact_checks"]:
            print(f'Required fact [{fact["status"]}]: {fact["fact_text"]}')


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()

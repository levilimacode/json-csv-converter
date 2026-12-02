import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List


def flatten_dict(data: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
    items: Dict[str, Any] = {}
    for key, value in data.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else str(key)
        if isinstance(value, dict):
            items.update(flatten_dict(value, new_key, sep=sep))
        elif isinstance(value, list):
            items[new_key] = json.dumps(value, ensure_ascii=False)
        else:
            items[new_key] = value
    return items


def load_json_records(input_path: Path) -> List[Dict[str, Any]]:
    raw_text = input_path.read_text(encoding="utf-8")
    parsed = json.loads(raw_text)

    if isinstance(parsed, list):
        if not parsed:
            return []
        if not all(isinstance(item, dict) for item in parsed):
            raise ValueError("JSON list must contain objects (dictionaries).")
        return parsed

    if isinstance(parsed, dict):
        return [parsed]

    raise ValueError("Top-level JSON value must be a list of objects or a single object.")


def convert_json_to_csv(input_path: Path, output_path: Path, sep: str = ".") -> int:
    records = load_json_records(input_path)
    if not records:
        output_path.write_text("", encoding="utf-8")
        return 0

    flattened_rows = [flatten_dict(record, sep=sep) for record in records]

    fieldnames: List[str] = []
    seen = set()
    for row in flattened_rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)

    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in flattened_rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})

    return len(flattened_rows)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Flatten nested JSON objects and convert data into a CSV file."
    )
    parser.add_argument("input_json", help="Path to the input JSON file.")
    parser.add_argument(
        "-o",
        "--output",
        default="output.csv",
        help="Path to the output CSV file (default: output.csv).",
    )
    parser.add_argument(
        "--sep",
        default=".",
        help="Separator used for nested keys (default: '.').",
    )

    args = parser.parse_args()
    input_path = Path(args.input_json)
    output_path = Path(args.output)

    if not input_path.exists() or not input_path.is_file():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        count = convert_json_to_csv(input_path, output_path, sep=args.sep)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Error processing JSON: {exc}", file=sys.stderr)
        return 1

    print(f"Converted {count} record(s) to '{output_path}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Batch-generate weekly log TEX/PDF files from a single template.

Usage:
  python generate_weekly_logs.py --data weekly_data.json --output-dir out --compile

The script:
  1) loads a list of week entries from JSON (keys match the template fields),
  2) substitutes values into 周记模板.tex.template,
  3) writes one TEX per week under the output directory,
  4) optionally runs pdflatex to produce PDFs.

Only standard library modules are used.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple, Any

# Fields and whether the value should be wrapped in braces in the TEX template.
FIELD_STYLE = {
    "college": "plain",
    "week": "plain",
    "major": "plain",
    "title": "braced",
    "student": "plain",
    "id": "plain",
    "advisor": "plain",
    "work": "braced",
    "issue": "braced",
    "plan": "braced",
    "opinion": "braced",
}

TEMPLATE_PATH = Path("周记模板.tex.template")


def load_data(path: Path) -> Tuple[Dict[str, str], List[Dict[str, str]], Path | None]:
    """
    Load JSON. Expected format:
    {
      "common": {college, major, title, student, id, advisor, signature?},
      "weeks": [{week, work, issue, plan, opinion}, ...]
    }
    Falls back to legacy list-of-weeks (all fields present) if provided.
    """
    data: Any = json.loads(path.read_text(encoding="utf-8"))

    if isinstance(data, dict) and "weeks" in data:
        common = data.get("common", {})
        weeks = data["weeks"]
        if not isinstance(weeks, list):
            raise ValueError("`weeks` must be a list")
        signature = common.get("signature")
    elif isinstance(data, list):
        # Legacy mode: every entry contains all fields; signature defaults to sign.jpg
        common = {}
        weeks = data
        signature = None
    else:
        raise ValueError("JSON must be an object with `weeks`, or a list of week entries")

    return common, weeks, Path(signature) if signature else None


def _wrap(field: str, value: str) -> str:
    """Wrap value in braces if the template expects it."""
    if FIELD_STYLE[field] == "braced":
        return "{" + value + "}"
    return value


def build_week_block(entry: Dict[str, str], sign_name: str | None) -> str:
    """Create the \\WeeklyLogEntry block populated with field values."""
    for field in FIELD_STYLE:
        if field not in entry:
            raise KeyError(f"missing field '{field}' in data entry (week {entry.get('week')})")
    if sign_name:
        sign_snippet = (
            r"\\[0.6cm]"
            r"\makebox[\linewidth][r]{指导教师（签名）：\hspace{0.8em}"
            r"\raisebox{-0.4cm}{\includegraphics[width=2.8cm]{" + sign_name + r"}}}"
        )
    else:
        sign_snippet = (
            r"\\[0.6cm]"
            r"\makebox[\linewidth][r]{指导教师（签名）：\hspace{0.8em}\makebox[3cm][c]{}}"
        )
    lines = ["\\WeeklyLogEntry{%"]
    for field in FIELD_STYLE:
        val = _wrap(field, entry[field])
        if field == "opinion":
            val = "{" + entry[field] + sign_snippet + "}"
        lines.append(f"{field} = {val},")
    lines[-1] = lines[-1].rstrip(",")  # no trailing comma on the last line
    lines.append("}")
    return "\n".join(lines) + "\n"


def inject_week_block(template: str, week_block: str) -> str:
    """
    Replace the original \\WeeklyLogEntry{...} block (the sample data right
    before \\begin{document}) with the rendered block.
    """
    start = template.find("\\WeeklyLogEntry{")
    if start == -1:
        raise ValueError("Could not find \\WeeklyLogEntry in template")
    begin_doc = template.find("\\begin{document}", start)
    if begin_doc == -1:
        raise ValueError("Could not find \\begin{document} in template")
    prefix = template[:start]
    suffix = template[begin_doc:]
    return prefix + week_block + suffix


def fill_template(template: str, entry: Dict[str, str], sign_name: str | None) -> str:
    block = build_week_block(entry, sign_name)
    return inject_week_block(template, block)


def compile_pdf(tex_file: Path) -> None:
    cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_file.name]
    subprocess.run(cmd, cwd=tex_file.parent, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate weekly logs from a single template.")
    parser.add_argument("--data", type=Path, default=Path("weekly_data.json"), help="JSON data file")
    parser.add_argument("--output-dir", type=Path, default=Path("generated_logs"), help="Directory for generated TEX/PDF files")
    parser.add_argument("--compile", action="store_true", help="Also run pdflatex for each TEX")
    args = parser.parse_args()

    if not TEMPLATE_PATH.exists():
        raise SystemExit("周记模板.tex.template not found in current directory")

    common, weeks, signature_path = load_data(args.data)
    if not weeks:
        raise SystemExit("No week entries found in data file")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    sign_dest_name: str | None = None
    if signature_path:
        sign_dest_name = signature_path.name
        sign_source = signature_path if signature_path.is_absolute() else args.data.parent / signature_path
        if sign_source.exists():
            shutil.copy2(sign_source, args.output_dir / sign_dest_name)
        else:
            print(f"Warning: signature image '{sign_source}' not found; opinion will omit signature.")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    for entry in weeks:
        merged = {**common, **entry}
        week_no = int(merged["week"])
        tex_name = f"week{week_no:02d}.tex"
        tex_path = args.output_dir / tex_name
        tex_content = fill_template(template, merged, sign_dest_name)
        tex_path.write_text(tex_content, encoding="utf-8")
        if args.compile:
            compile_pdf(tex_path)

    print(f"Generated {len(weeks)} TEX files in {args.output_dir}")
    if args.compile:
        print("PDF compilation finished.")


if __name__ == "__main__":
    main()

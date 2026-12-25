#!/usr/bin/env python3
"""Build the reports website from every student's weekly-progress.json.

    python3 scripts/build_site.py OUTPUT_FOLDER

Writes index.html and reports.json to OUTPUT_FOLDER. Exits with status 1,
writing nothing, if the registry or any weekly-progress.json is broken.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

from sync_reports import REPOSITORY_ROOT, Student, load_students, write_text_file


def describe_student(student: Student) -> dict:
    return {
        "name": student.progress["student_name"],
        "role": student.role,
        "last_updated": student.progress["last_updated"],
        "entries": student.progress["entries"],
    }


def build_site(root: Path, output_folder: Path) -> list[str]:
    """Write the website and return a description of every problem found."""
    problems: list[str] = []
    students = load_students(root, problems)
    if problems:
        return problems

    output_folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / "website" / "index.html", output_folder / "index.html")
    reports = [describe_student(student) for student in students]
    write_text_file(output_folder / "reports.json", json.dumps(reports, ensure_ascii=False))
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the PRISM Lab reports website.")
    parser.add_argument("output_folder", type=Path)
    arguments = parser.parse_args()

    problems = build_site(REPOSITORY_ROOT, arguments.output_folder)
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

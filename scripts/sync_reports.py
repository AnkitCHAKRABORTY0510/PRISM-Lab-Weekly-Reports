#!/usr/bin/env python3
"""Turn each student's UPDATE.md into report history, READMEs and a dashboard.

    python3 scripts/sync_reports.py          Update the generated files.
    python3 scripts/sync_reports.py --check  Validate only; write nothing.

Exits with status 1 when any problem is found. In normal mode a mistake in one
UPDATE.md does not stop the other students' reports from being saved, but a
broken registry or weekly-progress.json stops the run before anything is written.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
LAB_TIMEZONE = timezone(timedelta(hours=5, minutes=30))  # IST has no daylight saving.
STALE_AFTER_DAYS = 7
MAXIMUM_DAYS_AHEAD = 7

FOLDER_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HTML_COMMENT_PATTERN = re.compile(r"<!--.*?-->", re.DOTALL)
SECTION_PATTERN = re.compile(
    r"(?:[-*+]\s+|#+\s*)?\**(week of|completed|next week|blockers)\s*\**\s*:\s*\**\s*(.*)",
    re.IGNORECASE,
)
DIVIDER_PATTERN = re.compile(r"-{3,}|\*{3,}|_{3,}")
LIST_ITEM_PATTERN = re.compile(r"\s*(?:[-*+]|\d+[.)])(?:\s+(.*))?")

DATE_PLACEHOLDER = "yyyy-mm-dd"
ITEM_PLACEHOLDERS = {"", "...", "…"}
NO_BLOCKER_WORDS = {"none", "no", "nil", "na", "n/a", "no blockers"}
ENTRY_LIST_FIELDS = ("work_completed", "plan_for_next_week", "blockers")


class ReportError(Exception):
    """A mistake in a student's or the lab's files, worded for its author."""


@dataclass
class Student:
    """A registry member together with their saved progress."""

    folder: Path
    role: str
    progress: dict


# --- Reading UPDATE.md ------------------------------------------------------


def split_into_week_blocks(update_text: str) -> list[list[str]]:
    """Split an UPDATE.md into one list of lines per "Week of:" block."""
    visible_text = HTML_COMMENT_PATTERN.sub("", update_text)
    week_blocks: list[list[str]] = [[]]
    has_seen_week = False

    for line in visible_text.splitlines():
        if DIVIDER_PATTERN.fullmatch(line.strip()):
            continue
        section_match = SECTION_PATTERN.fullmatch(line.rstrip())
        is_week_line = section_match is not None and section_match.group(1).lower() == "week of"
        if is_week_line and has_seen_week:
            week_blocks.append([])
        has_seen_week = has_seen_week or is_week_line
        week_blocks[-1].append(line)

    return week_blocks


def split_into_sections(week_lines: list[str]) -> dict[str, list[str]]:
    """Group the items of one week under their lowercase section names."""
    sections: dict[str, list[str]] = {}
    current_items = None
    follows_blank_line = False

    for line in week_lines:
        if not line.strip():
            follows_blank_line = True
            continue

        section_match = SECTION_PATTERN.fullmatch(line.rstrip())
        if section_match:
            section_name = section_match.group(1).lower()
            if section_name in sections:
                raise ReportError(f'"{section_name.capitalize()}:" appears more than once')
            inline_value = section_match.group(2).strip()
            current_items = [inline_value] if inline_value else []
            sections[section_name] = current_items
        elif current_items is not None:
            add_line_to_items(line, current_items, follows_blank_line)
        elif not line.startswith("#"):
            raise ReportError(f'unexpected text before "Week of:": {line.strip()!r}')
        follows_blank_line = False

    return sections


def add_line_to_items(line: str, items: list[str], follows_blank_line: bool) -> None:
    """Add a list item or paragraph, or join a wrapped line to the item above."""
    item_match = LIST_ITEM_PATTERN.fullmatch(line.rstrip())
    if item_match:
        items.append((item_match.group(1) or "").strip())
    elif follows_blank_line or not items:
        items.append(line.strip())
    else:
        items[-1] = f"{items[-1]} {line.strip()}".strip()


def parse_all_weeks(update_text: str, today: date) -> list[dict]:
    """Return the entry fields of every filled-in week in an UPDATE.md."""
    updates: dict[str, dict] = {}
    for week_lines in split_into_week_blocks(update_text):
        try:
            update = parse_week(week_lines, today)
        except ReportError as error:
            first_line = next((line.strip() for line in week_lines if line.strip()), "empty file")
            raise ReportError(f"[{first_line}] {error}") from error
        if update is None:
            continue
        # Usually a copied block whose date was not changed. Picking one of
        # them would silently lose the other.
        if update["week"] in updates:
            raise ReportError(
                f"two reports are for the same week ({updates[update['week']]['week_of']} "
                f"and {update['week_of']}); change the date of the new one"
            )
        updates[update["week"]] = update
    return list(updates.values())


def parse_week(week_lines: list[str], today: date) -> dict | None:
    """Return one week as entry fields, or None if the template is unfilled."""
    sections = split_into_sections(week_lines)
    for section_name in ("week of", "completed", "next week", "blockers"):
        if section_name not in sections:
            raise ReportError(f'missing "{section_name.capitalize()}:" section')

    completed = remove_placeholders(sections["completed"])
    next_week = remove_placeholders(sections["next week"])
    blockers = [
        blocker
        for blocker in remove_placeholders(sections["blockers"])
        if blocker.lower().rstrip(".") not in NO_BLOCKER_WORDS
    ]
    week_text = " ".join(sections["week of"])

    has_date = week_text.lower() not in ("", DATE_PLACEHOLDER)
    if not (has_date or completed or next_week or blockers):
        return None

    week_of = parse_week_date(week_text, today)
    if not completed:
        raise ReportError('"Completed:" needs at least one item')
    if not next_week:
        raise ReportError('"Next week:" needs at least one item')

    return {
        "week": iso_week_label(week_of),
        "week_of": week_of.isoformat(),
        "work_completed": completed,
        "plan_for_next_week": next_week,
        "blockers": blockers,
    }


def remove_placeholders(items: list[str]) -> list[str]:
    return [item for item in items if item not in ITEM_PLACEHOLDERS]


def parse_week_date(week_text: str, today: date) -> date:
    week_of = parse_iso_date(week_text, '"Week of:"')
    # A mistyped future date would stay the "latest week" until that date came.
    if week_of > today + timedelta(days=MAXIMUM_DAYS_AHEAD):
        raise ReportError(f'"Week of:" is too far in the future: {week_text}')
    return week_of


def parse_iso_date(text: object, field_name: str) -> date:
    # The pattern check is needed because fromisoformat also accepts "20261225".
    if isinstance(text, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass  # Impossible dates such as 2026-02-30 get the same message below.
    raise ReportError(f"{field_name} must be a real date like 2026-12-25, not {text!r}")


def iso_week_label(day: date) -> str:
    iso_year, iso_week, _ = day.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


# --- Loading and validating saved JSON --------------------------------------


def load_json_object(path: Path) -> dict:
    try:
        content = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ReportError("file is missing") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ReportError(f"invalid JSON: {error}") from error
    if not isinstance(content, dict):
        raise ReportError("must contain a JSON object")
    return content


def validate_progress(progress: dict) -> None:
    require_text(progress, "student_name")
    if progress.get("last_updated") != "":
        parse_iso_date(progress.get("last_updated"), "last_updated")

    entries = progress.get("entries")
    if not isinstance(entries, list):
        raise ReportError('"entries" must be a list')

    seen_weeks = set()
    for entry in entries:
        validate_entry(entry)
        if entry["week"] in seen_weeks:
            raise ReportError(f"more than one entry for week {entry['week']}")
        seen_weeks.add(entry["week"])


def validate_entry(entry: object) -> None:
    if not isinstance(entry, dict):
        raise ReportError("every entry must be a JSON object")

    week_of = parse_iso_date(entry.get("week_of"), "week_of")
    if entry.get("week") != iso_week_label(week_of):
        raise ReportError(f'"week" must be {iso_week_label(week_of)} for week_of {week_of}')
    parse_iso_date(entry.get("submission_date"), "submission_date")

    for field_name in ENTRY_LIST_FIELDS:
        items = entry.get(field_name)
        is_text_list = isinstance(items, list) and all(isinstance(item, str) for item in items)
        if not is_text_list:
            raise ReportError(f'"{field_name}" in week {entry["week"]} must be a list of text')


def require_text(json_object: object, field_name: str) -> str:
    value = json_object.get(field_name) if isinstance(json_object, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ReportError(f'"{field_name}" must be non-empty text')
    return value


def load_registry_members(registry_path: Path) -> list[dict]:
    members = load_json_object(registry_path).get("members")
    if not isinstance(members, list):
        raise ReportError('"members" must be a list')

    seen_folders = set()
    for member in members:
        for field_name in ("name", "role", "folder"):
            require_text(member, field_name)
        folder_name = member["folder"]
        if not FOLDER_PATTERN.fullmatch(folder_name):
            raise ReportError(f"folder {folder_name!r} must be lowercase-with-hyphens")
        if folder_name in seen_folders:
            raise ReportError(f"folder {folder_name!r} is listed twice")
        seen_folders.add(folder_name)
    return members


def load_students(root: Path, problems: list[str]) -> list[Student]:
    """Load every registered student, adding one problem per unreadable file."""
    students_folder = root / "students"
    try:
        members = load_registry_members(students_folder / "student-registry.json")
    except ReportError as error:
        problems.append(f"students/student-registry.json: {error}")
        return []

    students = []
    for member in members:
        folder = students_folder / member["folder"]
        progress_path = folder / "weekly-progress.json"
        try:
            progress = load_json_object(progress_path)
            validate_progress(progress)
            # Later steps rely on the last entry being the latest week.
            progress["entries"].sort(key=lambda entry: entry["week_of"])
            students.append(Student(folder, member["role"], progress))
        except ReportError as error:
            problems.append(f"{progress_path.relative_to(root)}: {error}")
    return students


def find_unregistered_folders(root: Path, students: list[Student]) -> list[str]:
    registered_folders = {student.folder for student in students}
    return [
        f"{folder.relative_to(root)}: folder is not listed in student-registry.json"
        for folder in sorted((root / "students").iterdir())
        if folder.is_dir() and folder not in registered_folders
    ]


# --- Applying updates -------------------------------------------------------


def apply_student_update(student: Student, today: date) -> bool:
    """Merge UPDATE.md into the student's history; return whether it changed.

    Weeks missing from UPDATE.md stay in the history. Content is compared
    instead of file times because a Git checkout gives every file a new
    modification time.
    """
    update_path = student.folder / "UPDATE.md"
    if not update_path.exists():
        return False
    try:
        update_text = update_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise ReportError("file must be saved as UTF-8 text") from error

    # Every week is parsed before any is saved, so a mistake changes nothing.
    updates = parse_all_weeks(update_text, today)
    changes = [save_week(student.progress["entries"], update, today) for update in updates]
    if not any(changes):
        return False

    student.progress["last_updated"] = today.isoformat()
    return True


def save_week(entries: list[dict], update: dict, today: date) -> bool:
    """Add or replace one week's entry; return whether anything changed."""
    saved_entry = next((entry for entry in entries if entry["week"] == update["week"]), None)
    if saved_entry is None:
        entries.append({**update, "submission_date": today.isoformat()})
        entries.sort(key=lambda entry: entry["week_of"])
    elif all(saved_entry[field] == value for field, value in update.items()):
        return False
    else:
        saved_entry.update(update, submission_date=today.isoformat())
    return True


# --- Generating Markdown ----------------------------------------------------


def render_student_readme(student: Student) -> str:
    progress = student.progress
    lines = [
        "<!-- Generated by scripts/sync_reports.py. Edit UPDATE.md instead. -->",
        f"# {progress['student_name']}",
        "",
        f"**Designation:** {student.role}",
        "",
        f"**Last updated:** {progress['last_updated'] or 'No report yet'}",
        "",
        "To report progress, edit [UPDATE.md](UPDATE.md).",
    ]
    for entry in reversed(progress["entries"]):
        lines += ["", f"## Week of {entry['week_of']} ({entry['week']})"]
        lines += render_entry_lists(entry)
    return "\n".join(lines) + "\n"


def render_entry_lists(entry: dict) -> list[str]:
    return [
        *render_item_list("Completed", entry["work_completed"]),
        *render_item_list("Next week", entry["plan_for_next_week"]),
        *render_item_list("Blockers", entry["blockers"]),
    ]


def render_item_list(heading: str, items: list[str]) -> list[str]:
    return ["", f"### {heading}", "", *(f"- {item}" for item in items or ["None"])]


def render_dashboard(students: list[Student], today: date) -> str:
    lines = [
        "<!-- Generated by scripts/sync_reports.py. Do not edit. -->",
        "# PRISM Lab Weekly Dashboard",
        "",
        f"Status as of {today.isoformat()}. "
        f"STALE means no update in more than {STALE_AFTER_DAYS} days, or no report yet.",
        "",
        "| Name | Latest Week | Last Updated | Status | Top Blocker | Report |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    lines += [render_dashboard_row(student, today) for student in students]
    lines += ["", "# Latest reports"]
    for student in students:
        lines += render_latest_report(student)
    return "\n".join(lines) + "\n"


def render_latest_report(student: Student) -> list[str]:
    """Return the student's newest report in full, or nothing if there is none."""
    if not student.progress["entries"]:
        return []
    latest_entry = student.progress["entries"][-1]
    return [
        "",
        f"## {student.progress['student_name']}",
        "",
        f"{student.role}. Week of {latest_entry['week_of']}.",
        *render_entry_lists(latest_entry),
    ]


def render_dashboard_row(student: Student, today: date) -> str:
    progress = student.progress
    latest_entry = progress["entries"][-1] if progress["entries"] else None
    latest_week = latest_entry["week_of"] if latest_entry else "—"
    blockers = latest_entry["blockers"] if latest_entry else []
    cells = [
        escape_table_cell(progress["student_name"]),
        latest_week,
        progress["last_updated"] or "—",
        "STALE" if is_stale(progress["last_updated"], today) else "OK",
        escape_table_cell(blockers[0]) if blockers else "—",
        f"[View](students/{student.folder.name}/README.md)",
    ]
    return f"| {' | '.join(cells)} |"


def is_stale(last_updated: str, today: date) -> bool:
    if not last_updated:
        return True
    days_since_update = (today - date.fromisoformat(last_updated)).days
    return days_since_update > STALE_AFTER_DAYS


def escape_table_cell(text: str) -> str:
    """Keep student text from splitting the table row or opening an HTML tag."""
    single_line_text = " ".join(text.split())
    return single_line_text.replace("<", "&lt;").replace("|", "&#124;")


# --- Running ----------------------------------------------------------------


def write_generated_files(root: Path, students: list[Student], today: date) -> None:
    for student in students:
        progress_text = json.dumps(student.progress, indent=4, ensure_ascii=False) + "\n"
        write_text_file(student.folder / "weekly-progress.json", progress_text)
        write_text_file(student.folder / "README.md", render_student_readme(student))
    write_text_file(root / "DASHBOARD.md", render_dashboard(students, today))


def write_text_file(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def sync_reports(root: Path, today: date, is_check_only: bool) -> list[str]:
    """Process all students and return a description of every problem found."""
    problems: list[str] = []
    students = load_students(root, problems)
    # Writing now would drop the unreadable students from the dashboard.
    can_write_files = not problems and not is_check_only
    if not problems:
        problems += find_unregistered_folders(root, students)

    for student in students:
        update_path = (student.folder / "UPDATE.md").relative_to(root)
        try:
            if apply_student_update(student, today):
                print(f"{update_path}: {'valid new update' if is_check_only else 'saved'}")
        except ReportError as error:
            problems.append(f"{update_path}: {error}")

    if can_write_files:
        write_generated_files(root, students, today)
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync PRISM Lab weekly reports.")
    parser.add_argument("--check", action="store_true", help="validate without writing files")
    arguments = parser.parse_args()

    today = datetime.now(LAB_TIMEZONE).date()
    problems = sync_reports(REPOSITORY_ROOT, today, arguments.check)
    for problem in problems:
        print(f"ERROR: {problem}", file=sys.stderr)
    if problems:
        return 1

    print("All reports are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

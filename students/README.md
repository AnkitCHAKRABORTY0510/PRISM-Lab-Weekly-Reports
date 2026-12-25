# Weekly Progress Submission Instructions

Every PRISM Lab member reports progress by editing one file: `UPDATE.md` in
their own folder under `students/`. You do not need to run any scripts.

## Reporting Deadline

Every Friday before 8:00 PM IST.

## How to Submit

1. Open `students/<your-folder>/UPDATE.md`. On GitHub, click the pencil icon.
2. Fill it in:

   ```markdown
   - Week of: 2026-12-25
   - Completed:
     - Finished the baseline experiments
   - Next week:
     - Write the results section
   - Blockers:
     - none
   ```

3. Commit to `main`, or open a pull request.

## Every New Week

Keep your old weeks. Add the new week above them, with its own date:

```markdown
- Week of: 2027-01-01
- Completed:
  - Wrote the results section
- Next week:
  - Revise the paper
- Blockers:
  - none

---

- Week of: 2026-12-25
- Completed:
  - Finished the baseline experiments
- Next week:
  - Write the results section
- Blockers:
  - none
```

GitHub Actions then adds the week to your `weekly-progress.json` history and
refreshes your folder's `README.md` and the lab [DASHBOARD.md](../DASHBOARD.md).

## Rules

- **Give each new week its own date.** Any date in the week works. Two blocks for
  the same week are rejected. Editing an old block updates that week's report.
- `Completed` and `Next week` need at least one item each. Write `none` under
  `Blockers` if you have none.
- Start every item with `- `. Plain paragraphs also work if you leave a blank line
  between them; each one becomes a separate point.
- Do not edit `weekly-progress.json`, your folder's `README.md` or `DASHBOARD.md`.
  They are generated.
- Do not modify another member's folder.
- If you work from a local clone, run `git pull` before editing, because the
  automation also commits to `main`.

If the **Sync weekly reports** run fails, open it in the Actions tab. The error
names the file and what to fix.

## Adding a Member

1. Add them to `student-registry.json` with a lowercase, hyphenated `folder`.
2. Create that folder with a copy of `templates/UPDATE-template.md` named
   `UPDATE.md`, and a `weekly-progress.json` containing:

   ```json
   {"student_name": "Full Name", "last_updated": "", "entries": []}
   ```

3. Add their folder and GitHub handle to `.github/CODEOWNERS`.

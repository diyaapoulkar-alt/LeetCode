"""Organize synced LeetCode folders by difficulty and regenerate root README.md."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLATFORM_DIR = ROOT / "LeetCode"
DIFFICULTIES = ("Easy", "Medium", "Hard")

LANGUAGE_MAP = {
    ".c": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".java": "Java",
    ".js": "JavaScript",
    ".kt": "Kotlin",
    ".py": "Python",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".scala": "Scala",
    ".sql": "SQL",
    ".swift": "Swift",
    ".ts": "TypeScript",
}

DIFFICULTY_BADGES = {
    "Easy": "![Easy](https://img.shields.io/badge/Easy-00b8a3?style=flat-square)",
    "Medium": "![Medium](https://img.shields.io/badge/Medium-ffc01e?style=flat-square)",
    "Hard": "![Hard](https://img.shields.io/badge/Hard-ff375f?style=flat-square)",
}


@dataclass(frozen=True)
class ProblemEntry:
    """Metadata for a single solved LeetCode problem folder."""

    number: str
    title: str
    difficulty: str
    leetcode_url: str
    solutions: tuple[tuple[str, str], ...]
    readme_rel_path: str


def parse_problem_readme(readme_path: Path) -> tuple[str, str, str]:
    """Extract problem title, difficulty, and LeetCode URL from a problem README."""
    text = readme_path.read_text(encoding="utf-8", errors="replace")

    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else readme_path.parent.name

    url_match = re.search(r"\[Problem\]\((https?://[^)]+)\)", text)
    leetcode_url = url_match.group(1).strip() if url_match else ""

    diff_match = re.search(r"^Difficulty:\s*(Easy|Medium|Hard)\b", text, re.MULTILINE)
    difficulty = diff_match.group(1) if diff_match else "Easy"

    return title, difficulty, leetcode_url


def move_from_platform_folder() -> None:
    """Move any newly synced folders from LeetCode/ into Easy/, Medium/, or Hard/."""
    if not PLATFORM_DIR.is_dir():
        return

    for item in sorted(PLATFORM_DIR.iterdir()):
        if not item.is_dir():
            continue
        readme = item / "README.md"
        difficulty = parse_problem_readme(readme)[1] if readme.is_file() else "Easy"
        target_parent = ROOT / difficulty
        target_parent.mkdir(exist_ok=True)
        target_dir = target_parent / item.name
        if target_dir.exists():
            shutil.copytree(item, target_dir, dirs_exist_ok=True)
            shutil.rmtree(item)
        else:
            shutil.move(str(item), str(target_dir))

    if PLATFORM_DIR.exists() and not any(PLATFORM_DIR.iterdir()):
        PLATFORM_DIR.rmdir()


def collect_solutions(problem_dir: Path) -> tuple[tuple[str, str], ...]:
    """Return (language, relative_posix_path) pairs for solution files in a folder."""
    found: list[tuple[str, str]] = []
    for file_path in sorted(problem_dir.iterdir()):
        if not file_path.is_file() or file_path.name.lower() == "readme.md":
            continue
        lang = LANGUAGE_MAP.get(file_path.suffix.lower(), file_path.suffix.lstrip(".") or "Code")
        rel_path = file_path.relative_to(ROOT).as_posix()
        found.append((lang, rel_path))
    return tuple(found)


def collect_problems() -> list[ProblemEntry]:
    """Scan difficulty directories and return sorted ProblemEntry objects."""
    entries: list[ProblemEntry] = []
    for difficulty in DIFFICULTIES:
        diff_dir = ROOT / difficulty
        if not diff_dir.is_dir():
            continue
        for problem_dir in sorted(diff_dir.iterdir()):
            if not problem_dir.is_dir():
                continue
            readme = problem_dir / "README.md"
            title, _, leetcode_url = (
                parse_problem_readme(readme)
                if readme.is_file()
                else (problem_dir.name, difficulty, "")
            )
            num_match = re.match(r"^(\d+)-", problem_dir.name)
            number = str(int(num_match.group(1))) if num_match else "-"
            readme_rel = readme.relative_to(ROOT).as_posix() if readme.is_file() else ""
            entries.append(
                ProblemEntry(
                    number=number,
                    title=title,
                    difficulty=difficulty,
                    leetcode_url=leetcode_url,
                    solutions=collect_solutions(problem_dir),
                    readme_rel_path=readme_rel,
                )
            )

    entries.sort(key=lambda e: (int(e.number) if e.number.isdigit() else 10**9, e.title))
    return entries


def build_readme(entries: list[ProblemEntry]) -> str:
    """Render the root README.md content from collected problems."""
    counts = {diff: sum(1 for e in entries if e.difficulty == diff) for diff in DIFFICULTIES}
    total = len(entries)
    languages = sorted({lang for e in entries for lang, _ in e.solutions})
    lang_summary = ", ".join(languages) if languages else "None yet"

    lines = [
        "# LeetCode Solutions",
        "",
        "A collection of accepted [LeetCode](https://leetcode.com/u/diyaapoulkar/) solutions, organized by difficulty and automatically synced from LeetCode.",
        "",
        f"![Total Solved](https://img.shields.io/badge/Solved-{total}-blue?style=flat-square) "
        f"![Easy](https://img.shields.io/badge/Easy-{counts['Easy']}-00b8a3?style=flat-square) "
        f"![Medium](https://img.shields.io/badge/Medium-{counts['Medium']}-ffc01e?style=flat-square) "
        f"![Hard](https://img.shields.io/badge/Hard-{counts['Hard']}-ff375f?style=flat-square)",
        "",
        "## Overview",
        "",
        f"- **Profile:** [diyaapoulkar on LeetCode](https://leetcode.com/u/diyaapoulkar/)",
        f"- **Total Solved:** {total} (Easy: {counts['Easy']}, Medium: {counts['Medium']}, Hard: {counts['Hard']})",
        f"- **Languages:** {lang_summary}",
        "",
        "## Folder Structure",
        "",
        "```text",
        "LeetCode/",
        "├── README.md",
        "├── Easy/",
        "│   └── <id>-<problem-slug>/",
        "│       ├── README.md",
        "│       └── Solution.<ext>",
        "├── Medium/",
        "│   └── <id>-<problem-slug>/",
        "└── Hard/",
        "    └── <id>-<problem-slug>/",
        "```",
        "",
        "## Solved Problems",
        "",
        "| # | Problem | Difficulty | Language | Solution |",
        "|---:|---|---|---|---|",
    ]

    for entry in entries:
        problem_cell = (
            f"[{entry.title}]({entry.leetcode_url})" if entry.leetcode_url else entry.title
        )
        diff_cell = DIFFICULTY_BADGES.get(entry.difficulty, entry.difficulty)
        lang_cell = ", ".join(lang for lang, _ in entry.solutions) or "-"
        sol_links = [f"[{lang}]({path})" for lang, path in entry.solutions]
        if entry.readme_rel_path:
            sol_links.append(f"[Notes]({entry.readme_rel_path})")
        sol_cell = " · ".join(sol_links) if sol_links else "-"
        lines.append(
            f"| {entry.number} | {problem_cell} | {diff_cell} | {lang_cell} | {sol_cell} |"
        )

    lines.append("")
    return "\n".join(lines)


def main() -> None:
    """Organize folders and update root README.md."""
    move_from_platform_folder()
    entries = collect_problems()
    (ROOT / "README.md").write_text(build_readme(entries), encoding="utf-8")


if __name__ == "__main__":
    main()

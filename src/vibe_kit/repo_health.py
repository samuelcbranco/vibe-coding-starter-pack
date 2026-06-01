from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path


SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "node_modules", "dist", "build", "__pycache__"}
DEPENDENCY_FILES = {
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Pipfile",
    "poetry.lock",
    "Cargo.toml",
    "go.mod",
    "Gemfile",
}
TODO_MARKERS = ("TODO", "FIXME", "HACK", "XXX")
TODO_FALSE_POSITIVE_LINES = ("TODO_MARKERS", "TODO_FALSE_POSITIVE_LINES")


@dataclass(frozen=True)
class Finding:
    level: str
    title: str
    detail: str


@dataclass(frozen=True)
class RepoReport:
    path: str
    score: int
    summary: dict[str, int | bool]
    findings: list[Finding]


def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def file_exists(root: Path, names: set[str]) -> bool:
    existing = {path.name.lower() for path in root.iterdir() if path.is_file()}
    return any(name.lower() in existing for name in names)


def read_text(path: Path, max_bytes: int = 200_000) -> str:
    try:
        if path.stat().st_size > max_bytes:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def scan_todos(files: list[Path], root: Path) -> list[str]:
    matches: list[str] = []
    for path in files:
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".exe"}:
            continue
        text = read_text(path)
        for line_number, line in enumerate(text.splitlines(), start=1):
            if any(ignored in line for ignored in TODO_FALSE_POSITIVE_LINES):
                continue
            if any(marker in line for marker in TODO_MARKERS):
                matches.append(f"{path.relative_to(root)}:{line_number} {line.strip()[:120]}")
                break
    return matches


def analyze(root: Path) -> RepoReport:
    root = root.resolve()
    files = iter_files(root)
    findings: list[Finding] = []

    has_readme = file_exists(root, {"README.md", "README.txt", "readme.md"})
    has_license = file_exists(root, {"LICENSE", "LICENSE.md", "COPYING"})
    dependency_files = sorted(path.name for path in files if path.name in DEPENDENCY_FILES)
    test_files = [path for path in files if "test" in path.name.lower() or "tests" in [part.lower() for part in path.parts]]
    workflow_files = [path for path in files if ".github" in path.parts and "workflows" in path.parts]
    large_files = [path for path in files if safe_size(path) > 1_000_000]
    todos = scan_todos(files, root)

    if not has_readme:
        findings.append(Finding("high", "Missing README", "Add a README with install, usage, examples, and screenshots."))
    else:
        readme = next((path for path in root.iterdir() if path.name.lower().startswith("readme")), None)
        readme_text = read_text(readme) if readme else ""
        for expected in ("install", "usage", "test"):
            if expected not in readme_text.lower():
                findings.append(Finding("medium", "README could be clearer", f"Add a '{expected}' section or example."))

    if not has_license:
        findings.append(Finding("medium", "Missing license", "Add a license so other developers know how they can use the project."))
    if not dependency_files:
        findings.append(Finding("medium", "No dependency manifest found", "Add pyproject.toml, package.json, go.mod, or the manifest for your stack."))
    if not test_files:
        findings.append(Finding("medium", "No tests found", "Add a small test suite that proves the main flow works."))
    if not workflow_files:
        findings.append(Finding("low", "No GitHub Actions workflow", "Add CI to run tests on every push."))
    if large_files:
        sample = ", ".join(str(path.relative_to(root)) for path in large_files[:5])
        findings.append(Finding("low", "Large files found", f"Consider moving these to releases or Git LFS: {sample}"))
    if todos:
        sample = "; ".join(todos[:5])
        findings.append(Finding("low", "Task markers found", sample))

    score = 100
    for finding in findings:
        score -= {"high": 25, "medium": 12, "low": 5}.get(finding.level, 5)
    score = max(score, 0)

    summary: dict[str, int | bool] = {
        "files": len(files),
        "has_readme": has_readme,
        "has_license": has_license,
        "dependency_files": len(dependency_files),
        "test_files": len(test_files),
        "workflow_files": len(workflow_files),
        "large_files": len(large_files),
        "todo_files": len(todos),
    }
    return RepoReport(path=str(root), score=score, summary=summary, findings=findings)


def safe_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def render_markdown(report: RepoReport) -> str:
    lines = ["# Repo Health Report", "", f"Path: `{report.path}`", f"Score: **{report.score}/100**", "", "## Summary", ""]
    for key, value in report.summary.items():
        lines.append(f"- {key.replace('_', ' ').title()}: `{value}`")
    lines.extend(["", "## Findings", ""])
    if not report.findings:
        lines.append("No issues found. Nice.")
    else:
        for finding in report.findings:
            lines.extend([f"### [{finding.level.upper()}] {finding.title}", "", finding.detail, ""])
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan a repository and produce a GitHub-ready health report.")
    parser.add_argument("root", help="Repository folder to scan.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    report = analyze(Path(args.root))
    if args.format == "json":
        print(json.dumps(asdict(report), indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".c",
    ".cpp",
    ".cs",
    ".css",
    ".csv",
    ".go",
    ".html",
    ".java",
    ".js",
    ".json",
    ".jsx",
    ".md",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".xml",
    ".yaml",
    ".yml",
}

SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "node_modules", "dist", "build", "__pycache__"}
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]{2,}")


@dataclass(frozen=True)
class SearchResult:
    path: str
    score: float
    snippet: str


def tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in TOKEN_PATTERN.finditer(text)]


def iter_files(root: Path, max_bytes: int = 250_000) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        try:
            if path.stat().st_size <= max_bytes:
                files.append(path)
        except OSError:
            continue
    return files


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1", errors="ignore")


def make_snippet(text: str, query_terms: set[str], width: int = 220) -> str:
    lowered = text.lower()
    positions = [lowered.find(term) for term in query_terms if lowered.find(term) >= 0]
    center = min(positions) if positions else 0
    start = max(0, center - width // 2)
    end = min(len(text), start + width)
    snippet = re.sub(r"\s+", " ", text[start:end]).strip()
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"


def search(root: Path, query: str, limit: int = 5) -> list[SearchResult]:
    query_terms = tokenize(query)
    if not query_terms:
        return []

    files = iter_files(root)
    documents: list[tuple[Path, str, Counter[str]]] = []
    document_frequency: Counter[str] = Counter()

    for path in files:
        text = read_text(path)
        counts = Counter(tokenize(text))
        if not counts:
            continue
        documents.append((path, text, counts))
        for term in set(counts):
            document_frequency[term] += 1

    total_docs = max(len(documents), 1)
    query_counter = Counter(query_terms)
    results: list[SearchResult] = []

    for path, text, counts in documents:
        score = 0.0
        for term, query_count in query_counter.items():
            if term not in counts:
                continue
            tf = 1 + math.log(counts[term])
            idf = math.log((1 + total_docs) / (1 + document_frequency[term])) + 1
            score += query_count * tf * idf
        if query.lower() in text.lower():
            score += 2.5
        if score <= 0:
            continue
        relative = str(path.relative_to(root)) if path.is_relative_to(root) else str(path)
        results.append(SearchResult(path=relative, score=round(score, 3), snippet=make_snippet(text, set(query_terms))))

    return sorted(results, key=lambda item: item.score, reverse=True)[:limit]


def render_markdown(results: list[SearchResult], root: Path, query: str) -> str:
    lines = [f"# Local Brain Results", "", f"Root: `{root}`", f"Query: `{query}`", ""]
    if not results:
        lines.append("No matches found.")
        return "\n".join(lines)
    for index, result in enumerate(results, start=1):
        lines.extend(
            [
                f"## {index}. {result.path}",
                "",
                f"Score: `{result.score}`",
                "",
                f"> {result.snippet}",
                "",
            ]
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search a local folder of notes, docs, and code.")
    parser.add_argument("root", help="Folder to search.")
    parser.add_argument("query", help="Search query.")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    results = search(root, args.query, limit=args.limit)
    if args.format == "json":
        print(json.dumps([asdict(result) for result in results], indent=2))
    else:
        print(render_markdown(results, root, args.query))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

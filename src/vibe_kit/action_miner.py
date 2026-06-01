from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


TASK_WORDS = {
    "todo",
    "to-do",
    "action",
    "please",
    "follow up",
    "need to",
    "needs to",
    "must",
    "should",
    "will",
    "draft",
    "send",
    "confirm",
    "review",
    "fix",
    "create",
    "write",
    "precisa",
    "devemos",
    "favor",
    "enviar",
    "confirmar",
    "revisar",
    "corrigir",
}

DECISION_WORDS = {
    "decision",
    "decided",
    "agreed",
    "approved",
    "ship",
    "locked",
    "decisao",
    "decidido",
    "aprovado",
    "fechado",
}

RISK_WORDS = {
    "risk",
    "blocker",
    "blocked",
    "delay",
    "dependency",
    "concern",
    "issue",
    "risco",
    "bloqueio",
    "atraso",
    "dependencia",
    "problema",
}

WAITING_WORDS = {"waiting on", "blocked by", "depends on", "aguardando", "depende de"}

DATE_PATTERN = re.compile(
    r"\b("
    r"today|tomorrow|eod|end of day|monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"segunda|terca|quarta|quinta|sexta|sabado|domingo|"
    r"\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?"
    r")\b",
    re.IGNORECASE,
)

OWNER_PATTERNS = [
    re.compile(r"\b(?:owner|responsavel|dono)\s*[:=-]?\s*(@?[A-Z][\w.-]+)", re.IGNORECASE),
    re.compile(r"\b([A-Z][a-zA-Z]+)\s+(?:will|owns|vai|deve|precisa)\b"),
    re.compile(r"\bby\s+(@?[A-Z][\w.-]+)\b"),
]


@dataclass(frozen=True)
class ExtractedItem:
    kind: str
    text: str
    owner: str | None = None
    due: str | None = None


@dataclass(frozen=True)
class ActionReport:
    tasks: list[ExtractedItem]
    decisions: list[ExtractedItem]
    risks: list[ExtractedItem]
    waiting: list[ExtractedItem]
    follow_up_draft: str


def normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip(" -\t\r\n"))


def split_notes(text: str) -> list[str]:
    chunks: list[str] = []
    for raw_line in text.splitlines():
        line = normalize_line(raw_line)
        if not line:
            continue
        if len(line) > 160:
            chunks.extend(normalize_line(part) for part in re.split(r"(?<=[.!?])\s+", line) if normalize_line(part))
        else:
            chunks.append(line)
    return chunks


def contains_any(text: str, words: Iterable[str]) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in words)


def find_owner(text: str) -> str | None:
    for pattern in OWNER_PATTERNS:
        match = pattern.search(text)
        if match:
            return match.group(1).strip("@")
    return None


def find_due(text: str) -> str | None:
    match = DATE_PATTERN.search(text)
    return match.group(1) if match else None


def item_from(kind: str, line: str) -> ExtractedItem:
    return ExtractedItem(kind=kind, text=line, owner=find_owner(line), due=find_due(line))


def extract_actions(text: str) -> ActionReport:
    tasks: list[ExtractedItem] = []
    decisions: list[ExtractedItem] = []
    risks: list[ExtractedItem] = []
    waiting: list[ExtractedItem] = []

    for line in split_notes(text):
        if contains_any(line, DECISION_WORDS):
            decisions.append(item_from("decision", line))
        if contains_any(line, RISK_WORDS):
            risks.append(item_from("risk", line))
        if contains_any(line, WAITING_WORDS):
            waiting.append(item_from("waiting", line))
        if contains_any(line, TASK_WORDS) or contains_any(line, WAITING_WORDS) or find_due(line) or find_owner(line):
            tasks.append(item_from("task", line))

    return ActionReport(
        tasks=dedupe_items(tasks),
        decisions=dedupe_items(decisions),
        risks=dedupe_items(risks),
        waiting=dedupe_items(waiting),
        follow_up_draft=build_follow_up(tasks, decisions, risks, waiting),
    )


def dedupe_items(items: list[ExtractedItem]) -> list[ExtractedItem]:
    seen: set[str] = set()
    unique: list[ExtractedItem] = []
    for item in items:
        key = f"{item.kind}:{item.text.lower()}"
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def build_follow_up(
    tasks: list[ExtractedItem],
    decisions: list[ExtractedItem],
    risks: list[ExtractedItem],
    waiting: list[ExtractedItem],
) -> str:
    lines = ["Hi team,", "", "Quick recap from the notes:"]
    if decisions:
        lines.append("")
        lines.append("Decisions:")
        lines.extend(f"- {item.text}" for item in decisions[:5])
    if tasks:
        lines.append("")
        lines.append("Next actions:")
        for item in tasks[:8]:
            owner = f" Owner: {item.owner}." if item.owner else ""
            due = f" Due: {item.due}." if item.due else ""
            lines.append(f"- {item.text}{owner}{due}")
    if risks or waiting:
        lines.append("")
        lines.append("Risks / waiting:")
        for item in (risks + waiting)[:6]:
            lines.append(f"- {item.text}")
    lines.append("")
    lines.append("Please reply with any corrections or missing owners.")
    return "\n".join(lines)


def render_markdown(report: ActionReport) -> str:
    sections = [
        ("Tasks", report.tasks),
        ("Decisions", report.decisions),
        ("Risks", report.risks),
        ("Waiting", report.waiting),
    ]
    lines = ["# Action Miner Report", ""]
    for title, items in sections:
        lines.extend([f"## {title}", ""])
        if not items:
            lines.extend(["No items found.", ""])
            continue
        for item in items:
            meta = []
            if item.owner:
                meta.append(f"owner: {item.owner}")
            if item.due:
                meta.append(f"due: {item.due}")
            suffix = f" ({', '.join(meta)})" if meta else ""
            lines.append(f"- {item.text}{suffix}")
        lines.append("")
    lines.extend(["## Follow-up Draft", "", report.follow_up_draft, ""])
    return "\n".join(lines)


def read_input(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract tasks, owners, dates, decisions, risks, and follow-ups.")
    parser.add_argument("source", help="Text file to read, or '-' for stdin.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    report = extract_actions(read_input(args.source))
    if args.format == "json":
        print(json.dumps(asdict(report), indent=2))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

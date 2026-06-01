from __future__ import annotations

import argparse

from . import action_miner, local_brain, repo_health


def main() -> int:
    parser = argparse.ArgumentParser(prog="vibe-kit", description="Run one of the Vibe Coding Starter Pack tools.")
    subparsers = parser.add_subparsers(dest="tool", required=True)

    subparsers.add_parser("action-miner", help="Extract tasks, decisions, risks, and follow-ups.")
    subparsers.add_parser("local-brain", help="Search a local folder.")
    subparsers.add_parser("repo-health", help="Scan a repository.")

    args, rest = parser.parse_known_args()
    if args.tool == "action-miner":
        return action_miner.main(rest)
    if args.tool == "local-brain":
        return local_brain.main(rest)
    if args.tool == "repo-health":
        return repo_health.main(rest)
    parser.error("Unknown tool")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

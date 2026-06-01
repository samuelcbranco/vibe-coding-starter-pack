# Vibe Coding Starter Pack

Three small, useful projects you can build fast, improve in public, and publish on GitHub:

1. **Action Miner** - turns pasted notes, emails, or meeting transcripts into tasks, decisions, risks, and a follow-up draft.
2. **Local Brain** - searches a folder of notes/code/docs with a simple local ranking engine.
3. **Repo Health** - scans a repository and generates a practical GitHub-ready health report.

Everything runs locally with Python and zero third-party dependencies.

## Quick start

```powershell
cd vibe-coding-starter-pack
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Run the examples:

```powershell
action-miner examples\meeting-notes.txt
local-brain examples "pricing launch"
repo-health .
```

## Usage

Each project is exposed as a tiny command line app:

- `action-miner` for notes, emails, and meeting recaps.
- `local-brain` for private local search across folders.
- `repo-health` for repository quality reports.

You can also run without installing:

```powershell
python -m vibe_kit.action_miner examples\meeting-notes.txt
python -m vibe_kit.local_brain examples "pricing launch"
python -m vibe_kit.repo_health .
```

## Project 1: Action Miner

Extracts:

- tasks
- owners
- due dates
- decisions
- risks
- waiting items
- a short follow-up draft

Examples:

```powershell
action-miner examples\meeting-notes.txt
action-miner examples\meeting-notes.txt --format json
Get-Content notes.txt | action-miner -
```

## Project 2: Local Brain

Searches text-like files in a folder and returns ranked snippets.

```powershell
local-brain C:\Users\Samuel\Documents "contract renewal"
local-brain . "authentication flow" --limit 10
local-brain . "pricing" --format json
```

Supported files include `.md`, `.txt`, `.py`, `.js`, `.ts`, `.json`, `.csv`, `.html`, `.css`, `.yml`, and more.

## Project 3: Repo Health

Checks:

- README quality
- license presence
- dependency manifests
- test files
- task markers in code comments
- large files
- common build artifacts
- GitHub workflow files

```powershell
repo-health .
repo-health . --format json
repo-health C:\path\to\repo > reports\health.md
```

## Test

```powershell
python -m unittest discover -s tests
```

## Publish on GitHub

If Git is installed:

```powershell
git init
git add .
git commit -m "Add vibe coding starter pack"
git branch -M main
git remote add origin https://github.com/YOUR_USER/vibe-coding-starter-pack.git
git push -u origin main
```

If Git is not installed, install Git from https://git-scm.com/downloads or use GitHub Desktop, then run the commands above from this folder.

## Good first improvements

- Add PDF support to Local Brain with an optional dependency.
- Add GitHub Actions that run the tests automatically.
- Add a small web UI for each tool.
- Add OpenAI support to Action Miner as an optional smarter extraction mode.
- Save Repo Health reports as badges or PR comments.

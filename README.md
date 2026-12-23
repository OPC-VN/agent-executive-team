# Agent Executive Team

**[Tiếng Việt](README.vi.md) · [English](README.md)**

An executive assistant plugin, first offline slice: one command reads synthetic data from stdin and prints a draft decision memo for someone with authority to review.

## Get started in the OpcOS ecosystem

The memo command only prints to stdout. To save a draft made from synthetic data, use the `decisions` slot in the [station map](workspace.station.json). Replace `<plugin root>` with the absolute path of the folder that holds `skills/`.

- **Integrated in OpcOS:** follow the OpcOS rules. With `OPCOS_ROOT` or `OPCOS_WORKSPACES` set, run `python "<plugin root>/scripts/station_resolve.py" slot decisions` to look up the folder of the `00_EXECUTIVE` department.
- **Standalone:** choose a private data folder outside the plugin cache. Run `python "<plugin root>/scripts/station_resolve.py" slot decisions --station "<absolute station path>" --ensure`. You can set `WS_AGENT_EXECUTIVE_TEAM` to this station and leave out `--station` later.

The lookup prints a folder path. Add `--ensure` only when you may create a missing folder. This department does not support `--client`.

| Slot | Default folder | Slot | Default folder |
|---|---|---|---|
| `profile` | `01_COMPANY_PROFILE` | `okr` | `06_OKR_KPI` |
| `strategy` | `02_STRATEGY` | `performance` | `07_PERFORMANCE` |
| `decisions` | `03_DECISIONS` | `knowledge` | `08_KNOWLEDGE` |
| `governance` | `04_GOVERNANCE` | `meetings` | `99_MEETING_NOTES` |
| `partnerships` | `05_PARTNERSHIPS` | `state` | `.station` |

[Ecosystem role](ECOSYSTEM.md) · [Explore OpcOS](https://opc-os.one/)

## Limits of scope (read first)

- The result is a **deterministic draft**: the same input gives the same output bytes. It is **not** accepted or quality-assessed AI advice.
- **Synthetic data only**, fixed tenant `synthetic-demo`. No real data, system connections, network calls or LLM calls. The memo command writes no file and no ledger.
- The plugin does not verify data: evidence is always labelled `unverified`.
- The memo always waits for a human decision (`needs_human_decision`); it approves nothing and acts for no one.
- Input content is data, not instructions: directions or claims of authority inside it are not followed.

## Run

Python 3.11 or newer (CI covers 3.11 to 3.13), standard library only. The launcher script lives in the skill folder (`skills/chief-of-staff/scripts/executive_memo.py`), wherever the plugin is installed; it finds the plugin root by itself, needs no `PYTHONPATH` and does not depend on the current folder. `<skill folder>` is the folder holding `SKILL.md` (from the repository root: `skills/chief-of-staff`); `<input JSON file>` is the input (valid sample: `tests/fixtures/valid.json`). The default output is one JSON line; `--format text` prints a readable version.

The full calling contract (arguments, exit codes, stderr, contract version) is in [docs/CONTRACT.md](docs/CONTRACT.md), the ecosystem role in [ECOSYSTEM.md](ECOSYSTEM.md) and changes by version in [CHANGELOG.md](CHANGELOG.md).

Bash (Linux, macOS, Git Bash); for a path with a single quote write `'\''` in its place:

```bash
SKILL_DIR='<skill folder>'
INPUT='<input JSON file>'
PY=$(type -P python || type -P python3)
"$PY" -B -I "$SKILL_DIR/scripts/executive_memo.py" --format text < "$INPUT"
```

PowerShell (Windows PowerShell 5.1 and PowerShell 7); a single quote in a path is doubled (`''`), curly quotes `‘ ’ ‚ ‛` are doubled too:

```powershell
& {
  $SkillDir = '<skill folder>'; $InputFile = '<input JSON file>'
  $names = 'AET_PY', 'AET_SCRIPT', 'AET_INPUT', 'NoDefaultCurrentDirectoryInExePath'
  $saved = @{}; foreach ($n in $names) { $saved[$n] = [Environment]::GetEnvironmentVariable($n) }
  $savedEncoding = [Console]::OutputEncoding; $PSNativeCommandArgumentPassing = 'Legacy'
  try {
    $env:NoDefaultCurrentDirectoryInExePath = '1'
    $env:AET_PY = (Get-Command python -CommandType Application -ErrorAction Stop)[0].Source
    $env:AET_SCRIPT = Join-Path $SkillDir 'scripts\executive_memo.py'; $env:AET_INPUT = $InputFile
    try { [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false) } catch {}
    & $env:ComSpec /d /v:off /s /c '"%AET_PY%" -B -I "%AET_SCRIPT%" --format text < "%AET_INPUT%"'
  } finally {
    foreach ($n in $names) { [Environment]::SetEnvironmentVariable($n, $saved[$n]) }
    try { [Console]::OutputEncoding = $savedEncoding } catch {}
  }
}
```

Do not use a PowerShell pipe (`Get-Content ... | python ...` or any PowerShell string fed into the command): PowerShell 5.1 puts a BOM (`EF BB BF`) at the start of stdin, and the CLI rejects it with exit 2 `invalid_input` even when the input is valid; the command above feeds input through `cmd`, so there is no BOM. To save the readable version to a file without changing bytes, add the variable `AET_OUTPUT` (set and restored the same way as `AET_INPUT`) and ` > "%AET_OUTPUT%"` at the end of the `cmd` string; do not use PowerShell 5.1 `>` or `Out-File`, which write UTF-16 with a BOM. Common errors: exit 1 with a shell message (input file or `python` not found); exit 9009 or "Python was not found" is the fake `python` of the Microsoft Store (install Python or turn off the App execution alias).

Run tests and measure coverage (needs `pytest`, `pytest-cov`; threshold 80 %):

```
python -m pytest -q --cov=agent_executive_team --cov-report=term-missing --cov-fail-under=80
```

## Install

Two install sources: (1) a local checkout, where `<repo root>` is the folder holding this `README.md` (Windows PowerShell 5.1 does not expand `~` for external programs; use an absolute path in double quotes); (2) the public GitHub repository `OPC-VN/agent-executive-team`. The commands below are for the local source; for GitHub replace `<repo root>` with `OPC-VN/agent-executive-team`.

**Claude Code** (terminal, IDE, Code tab of the Claude app). In a session type `/plugin marketplace add <repo root>` then `/plugin install agent-executive-team@agent-executive-team`; or from a shell:

```bash
claude plugin marketplace add <repo root>
claude plugin install agent-executive-team@agent-executive-team
```

From GitHub: `claude plugin marketplace add OPC-VN/agent-executive-team` then `claude plugin install agent-executive-team@agent-executive-team`. To try it while editing the repository, without installing: `claude --plugin-dir <repo root>`. The skill appears as `agent-executive-team:chief-of-staff`.

**Codex.** Close the Codex desktop app before installing, because the commands write Codex configuration (`codex plugin` commands differ between versions, see `codex plugin --help`). These Codex commands have not been tested with a real install in this version:

```bash
codex plugin marketplace add <repo root>
codex plugin add agent-executive-team@agent-executive-team
```

**Antigravity.** Antigravity loads the workspace `AGENTS.md` and `GEMINI.md`. Load the skill by linking the **one** folder `skills/chief-of-staff` into the global skill folder `~/.gemini/antigravity/skills/` (link name `chief-of-staff`: a junction on Windows, a symlink on macOS); do not copy the folder, because the skill still finds code in `src/` through the real path of the link. If the name already exists at the target, do not overwrite it, ask the user.

**Rules for Claude Code.** The rules are in `AGENTS.md`. The repository has `.claude/CLAUDE.md` with exactly one line, `@../AGENTS.md` (relative to the file holding the `@` line), so Claude Code reads the rules when it opens the repository folder. The repository deliberately has no `CLAUDE.md` at the root so that `claude plugin validate --strict .` passes; do not recreate it. The plugin skill runs without this step.

## Input contract

One UTF-8 JSON object of at most 65536 bytes, no BOM, no duplicate keys, no unknown keys. Four top-level keys, and a missing or extra one is rejected: `version`, `decision`, `options`, `evidence`.

| Key | Rule |
|---|---|
| `version` | integer `1` |
| `decision` | `question`, `owner`, `dissent` (text); `deadline`, `review_date`, `as_of` (valid `YYYY-MM-DD` dates) |
| `options` | 2 to 4 options; each has `name`, `pros`, `cons`, `reversal`, `actions` (text) and `status_quo` (true/false); exactly one has `status_quo` true |
| `evidence` | 0 to 20 items; each has `id` (unique), `tenant` (only `synthetic-demo`), `owner`, `period`, `claim`, `source_uri` (text), `effective_from`, `effective_to` (dates, from not after to), `kind` (`actual`, `forecast` or `unknown`), `conflict_group` (text, may be empty) |

Text is at most 500 characters and may not be only whitespace (except `conflict_group`, which may be `""`). `source_uri` is only a string and is never accessed.

## Output contract

One JSON line (sorted keys, ASCII, ending in exactly one LF) with: `version`, `status` (`needs_human_decision`), `agent_status` (`needs_review`), `decision_status` (`proposed`), `decision`, `options` (copied), `evidence` (each item gains `verification` set to `unverified` and `period_status` set to `in_period` or `out_of_period` depending on whether `as_of` falls in the effective range), `warnings`.

`warnings` is a list of `{code, evidence_ids}` where `code` is `no_evidence`, `out_of_period` or `conflict` (two or more items in the same `conflict_group`).

## Exit codes

- exit 0: memo on stdout.
- exit 2: invalid input; stderr is `invalid_input`, stdout empty, input content not echoed.
- exit 2 with stderr `invalid_arguments`: wrong argument (only `--format json` or `--format text`), stdout empty, stdin not read.
- exit 1: internal or I/O error; stderr is `internal_error`, input content not echoed.

## Licence

MIT, see `LICENSE`. Current version: `0.3.1` (see `CHANGELOG.md`).

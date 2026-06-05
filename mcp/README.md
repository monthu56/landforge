# Landforge MCP server

Expose the Landforge landing-page system to **any MCP host** (Claude Desktop, Cursor, custom
agents) — not just Claude Code. The server is a thin wrapper over the system's deterministic
scripts: each tool runs the same CLI a Claude Code skill would, so **the scripts stay the single
source of logic** (see [ADR-0002](../docs/adr/0002-mcp-server.md)). Transport is **stdio**.

> The server does **not** generate landings by itself — it has no LLM. It exposes the
> deterministic toolbox (validators, audit journal, UTM) as **tools**, the system's contract,
> brief schema and skeleton as **resources**, and the generative workflows (brief interview,
> landing generation, A/B checklist) as **prompts**. The writing is done by your host's model —
> the server just hands it the interviewer, the contract and the skeleton.

## Tools

| Tool | Wraps | Does |
|---|---|---|
| `check_landing(paths)` | `check_landing.py` | validate landing(s) against the contract (one H1, canonical, OG, JSON-LD, no external CSS/JS on the critical path) |
| `check_experiment(file, experiment?)` | `check_experiment.py` | validate A/B implementation (stable cookie split, variant piped to analytics, control flag) |
| `check_ads(file, channel)` | `check_ads.py` | check ad copy against Yandex/Google format limits |
| `log_event(event, summary, …)` | `log_event.py` | append an event to the audit journal |
| `show_history(landing?, experiment?, …)` | `show_history.py` | read the audit journal with filters |
| `build_utm(url, campaign, …)` | `build_utm.py` | build UTM links for channels and A/B variants |
| `landforge_doctor()` | — | diagnose the connection: where the system is found, which scripts/refs resolve |

## Resources

| URI | Content |
|---|---|
| `landforge://contract` | landing contract (mandatory requirements) |
| `landforge://brief-schema` | the brief schema — the generator's only input |
| `landforge://skeleton` | reference landing skeleton (HTML with placeholders) |
| `landforge://journal` | current audit journal (`experiments/journal.jsonl`) |

## Prompts

| Prompt | Args | Does |
|---|---|---|
| `brief_interview` | — | run the system's interviewer to collect a structured brief (the generator's input) |
| `generate_landing` | `brief` | instruct the host model to build a static landing from a brief, per contract + skeleton, then run `check_landing` |
| `ab_launch_checklist` | `landing?`, `experiment?` | the A/B launch checklist (traffic gate, one variable per test, honest stopping) |

Prompts return template instructions only — the host's model does the generation, pulling the
contract and skeleton from the resources above.

## Install

```bash
pip install -e landforge/mcp        # from the repo, editable
# or, once published:  pip install landforge-mcp
```

Requires **Python ≥ 3.10**. The only dependency is the MCP SDK (`mcp`).

## Configure your MCP client

The server runs **over stdio** and operates on an *installed* Landforge project (a repo that has
`.claude/skills/…`). Point it at that project with `LANDFORGE_PROJECT_ROOT` (otherwise it infers
the root via `git` from its working directory). See [`examples/mcp.json`](examples/mcp.json):

```json
{
  "mcpServers": {
    "landforge": {
      "command": "landforge-mcp",
      "env": { "LANDFORGE_PROJECT_ROOT": "/path/to/your/landing-project" }
    }
  }
}
```

No console script on PATH? Use the module form: `"command": "python", "args": ["-m", "landforge_mcp"]`.

After connecting, call **`landforge_doctor`** first — it confirms the system was found and lists
which tools/resources resolved.

## How it works

```
MCP host ──tool call──▶ landforge-mcp ──subprocess──▶ .claude/skills/<skill>/scripts/<x>.py
                             (stdio)                         (single source of logic)
```

The server adds no behaviour of its own — it marshals arguments, runs the script in the project
root, and returns its stdout plus the exit-code verdict. CLI and MCP can never diverge. This is
the **wrapper-not-fork** boundary from ADR-0002. The system must be installed in the target
project (via `init-landing-system` or this repo); bundling the whole system into the package is a
later phase.

> **Note:** the scripts emit Russian output (the system generates Russian landings), so tool
> results are in Russian.

## Develop / smoke-test

```bash
python -m py_compile landforge_mcp/*.py        # syntax
python -c "import landforge_mcp.server as s; print([t for t in s.SCRIPTS])"  # tools wired
python -m landforge_mcp                          # run over stdio (Ctrl-C to stop)
```

# Contributing to Landforge

Thanks for your interest! Landforge is a set of Claude Code skills for building static landing
pages. Contributions of all kinds are welcome — skills, validators, CI, docs, examples.

## The one rule that must never break

A landing is a **static HTML file with its content in the markup and zero JS on the critical
path** (CSS/JS inlined). Crawlers must see real content, not an empty root. Any change to a skill,
the skeleton, or the generator must preserve this — see
[ADR-0001](docs/adr/0001-static-html-invariant.md). PRs that break it won't be merged.

## Getting started

1. You'll need [Claude Code](https://claude.com/claude-code) — the skills run inside it.
2. Fork & clone the repo.
3. Skills live in `.claude/skills/`. Each has a `SKILL.md` (workflow), optional `reference/`
   (contracts, templates), and `scripts/` (validators/helpers, Python stdlib only).
4. Try a skill: open the repo in Claude Code and run `/new-landing`.

## How to contribute

- **Found a bug / have an idea?** Open an issue first (templates provided) so we can align.
- **Code/docs change?** Open a PR against `main`. Keep PRs focused.
- **Architectural / non-obvious decision?** Add an ADR in `docs/adr/` (copy `template.md`,
  next number, update the index). This is how we keep "why" discoverable.

## Conventions

- **Commit messages in English**; in-code comments may be in Russian (existing style) — match the
  file you're editing.
- **Validators must pass.** A generated landing must pass
  `python3 .claude/skills/new-landing/scripts/check_landing.py <file>` (one `<h1>`, canonical, OG,
  JSON-LD, `build:` marker, no external CSS/JS on the critical path). A/B work should pass
  `check_experiment.py`.
- **No external CSS/JS on the critical path**, no tracking that loads without an explicit ID
  (analytics snippets stay guarded), no secrets in the repo.
- **No vendor lock-in by default** — keep the system framework-free and static.

## Deployment model (context for CI changes)

`.github/workflows/deploy.yml` routes by branch: `main` → prod (indexable), `dev` → staging
(noindex), any other branch → preview (noindex). Infra values are `{{placeholders}}` resolved at
install time. If you touch CI/nginx, keep the placeholder contract intact and update
`reference/placeholders.md`.

## PR checklist

- [ ] The static-HTML invariant holds (no JS on the critical path).
- [ ] `check_landing.py` (and `check_experiment.py` if relevant) pass.
- [ ] Docs updated (`README*.md` / `CLAUDE.md`) if behavior or structure changed.
- [ ] An ADR added for non-obvious decisions.
- [ ] No secrets, no product-specific data.

By contributing, you agree your work is licensed under the project's [MIT License](LICENSE).

# What & why

Briefly describe the change and the motivation.

Closes #

## Type
- [ ] fix
- [ ] feature
- [ ] docs
- [ ] CI / infra

## Checklist
- [ ] Keeps the static-HTML invariant (content in markup, **zero JS on the critical path**) — [ADR-0001](../docs/adr/0001-static-html-invariant.md)
- [ ] `check_landing.py` passes (and `check_experiment.py` if A/B is touched)
- [ ] No external CSS/JS on the critical path; analytics stay guarded; no secrets
- [ ] Docs updated (`README*.md` / `CLAUDE.md`) if behavior/structure changed
- [ ] ADR added for non-obvious decisions

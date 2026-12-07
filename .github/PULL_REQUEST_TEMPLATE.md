## Summary

<!-- Describe what this pull request changes and why. -->

## Related Issues

- Closes #

## Type of Change

- [ ] `feat`: New feature (backward-compatible)
- [ ] `fix`: Bug fix (backward-compatible)
- [ ] `docs`: Documentation or branding update
- [ ] `refactor`: Internal code improvement without behavior change
- [ ] `test`: Test coverage additions or updates
- [ ] `chore`: Build, CI, or dependency maintenance

## Checklist

- [ ] Changes follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`)
- [ ] `make lint` passes (Ruff, Mypy, Biome, `tsc --noEmit`)
- [ ] `make format-check` passes
- [ ] `make test` passes (backend `pytest`, frontend build & Vitest)
- [ ] Existing AI scoring `Policy D4` thresholds and benchmark baselines were preserved (or explicitly evaluated)
- [ ] No secrets, `.env` files, database binaries, or generated scratch artifacts are staged

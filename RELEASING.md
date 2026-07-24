# Releasing

Releases are tag-driven. The version in `pyproject.toml`, `npm/package.json` and
`src/cra_controls/__init__.py` stays at `0.0.0` between releases; the CI workflow stamps the
real version from the tag.

## Cutting a release

```bash
git tag v0.1.0
git push origin v0.1.0
```

The [`release`](.github/workflows/release.yml) workflow then:

1. stamps `0.1.0` into the Python package, the npm package and `__version__`;
2. regenerates the exports, and runs `ruff`, the export gate and the full test suite;
3. builds the Python sdist and wheel and the npm tarball;
4. creates a GitHub release carrying the wheel, sdist, npm tarball, `oscal-catalog.json` and
   `catalogue.json`;
5. publishes to PyPI (trusted publishing) and, if a token is configured, to npm.

## One-time setup

- **Replace `OWNER`** with the real GitHub org/user in `pyproject.toml` (`[project.urls]`),
  `npm/package.json` (`repository`), `src/cra_controls/schema_gen.py` (`_SCHEMA_ID`) and
  `src/cra_controls/export_oscal.py` (`NS` and `_UUID_NS`). Changing the latter changes the
  OSCAL catalog `uuid`, so run `cra-controls export --format=all --write` afterwards and commit
  the regenerated files. (`mappings/cwe-reference.json` needs no change; it points at MITRE.)
- **PyPI trusted publishing:** on PyPI, add a trusted publisher for this repository and the
  `release.yml` workflow. No token is stored; the `pypi` environment gates the job.
- **npm:** add an `NPM_TOKEN` repository secret with publish rights to the `@cra` scope. Without
  it the npm job logs a skip and the release still succeeds.

## Before the first public release

Two items in [`catalogue/SOURCES.md`](catalogue/SOURCES.md) are still open and gate publication:

- the EUR-Lex reuse terms for the quoted text, and
- a human read-through of the 38 citations against the Official Journal PDF.

Neither is a code change, and neither is enforced by CI — they are a human sign-off.

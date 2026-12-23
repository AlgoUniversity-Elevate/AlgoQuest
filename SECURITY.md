# Security

- Dependabot opens weekly update PRs for pip, npm and GitHub Actions.
- CI runs `pip-audit` and `npm audit --omit=dev --audit-level=high` on every PR.
- Each release attaches CycloneDX SBOMs (`sbom-python.cdx.json`, `sbom-npm.cdx.json`).
- Report vulnerabilities privately through GitHub Security Advisories.

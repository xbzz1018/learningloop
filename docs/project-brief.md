# Provider diagnostic error precedence

## Goal and scope

Continue the provider diagnostics work in Issue #1 and PR #7. A provider that fails
authentication or permission checks must remain unavailable for the rest of the
same diagnostic run, even if a later streaming probe fails differently.

This change updates `CapabilityDoctor.run_live`, its regression tests and the
provider diagnostics documentation. It does not change cloud deployment or call
real providers during verification.

## Reproduction

At PR head `1189b4c`, use a synthetic adapter that returns ordinary chat text,
raises an exception with `status_code=401` during structured output, and raises
`RuntimeError` while streaming. The report returns `error=provider:RuntimeError`
and `available=true`; the provider remains a routing candidate.

The same input should retain `AuthenticationError`, return `available=false`,
persist that error, and exclude the provider when routes are rebuilt.

## Acceptance

- A structured-output 401 or 403 followed by a stream failure retains the
  authentication/permission error and excludes that provider from routing.
- A stream 401 or 403 still replaces an earlier ordinary structured-output error.
- Ordinary structured-output incompatibility does not disable successful chat.
- Returned reports and stored errors contain no provider response text.
- Every synthetic diagnostic client closes; the offline test suite passes.

## Verification environment

Python 3.12, synthetic adapters/clients and a temporary SQLite database; no API
keys, paid model calls or cloud changes. Real KCNE and cloud acceptance remain
outside this change. The local call path is documented in `architecture.md`.

## Results

On 2026-12-05, the new regression cases failed twice and passed twice before
the fix. After the change, all 11 provider diagnostic tests passed. The complete
offline suite passed: 69 tests in 13.05 seconds; Ruff passed for the repository.
One inherited Starlette/httpx deprecation warning remains.

PRHarbor successfully initialized the trusted maintainer configuration and linked
this project. Its WSL GitHub API request timed out before task creation, and Docker
is unavailable. Task creation, container verification and PRHarbor publication
were not completed; Git/host GitHub CLI continue the existing PR instead.

Reproduce locally with `python -m pytest tests/test_doctor_error_precedence.py -q`,
then `python -m pytest -q` and `python -m ruff check .`. All provider responses in
these tests are synthetic. Real KCNE and cloud acceptance remain pending.

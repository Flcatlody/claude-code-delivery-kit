---
name: python-fastapi-patterns
description: "Python and async-FastAPI correctness patterns (async SQLAlchemy, Pydantic schemas, dependency injection): async discipline, schema hygiene, security habits, Pythonic idioms. Replace with your own stack's patterns if it differs."
---

> Provenance: adapted from affaan-m/ECC (MIT) @ `ed387446052dfbc6b52de149406b70efa65edc59`
> (`rules/python/*.md` and the FastAPI, Python and silent-failure reviewer agents).
> See [NOTICE.md](../../../NOTICE.md). This is an example of a stack-specific
> skill; the shared rules and live CI/package configuration govern tooling.

# python-fastapi-patterns

## Toolchain reality

- Read the live pipeline definition and the backend configuration for the required
  lint, type and security checks. Resolve executables through your interpreter
  helper in a worktree. A lint hook that never runs is not evidence; only an
  actual lint invocation is.
- Focused backend tests go through the test-runner skill, which owns invocation
  and surface selection ([test-runner](../test-runner/SKILL.md)).
- Secrets come from a protected environment file outside the repository: never
  hard-code, print or log them ([SAFETY](../../../ai-governance/SAFETY.md)).
- Authentication and tenancy chokepoints are frozen by your safety rules; the
  patterns below never justify touching them.

## Async discipline (the FastAPI bug factory)

- An `async def` route must not block the loop: no sync `requests`, no sync
  SQLAlchemy session, no blocking file or network IO inside it. Use an async
  client or `run_in_executor`, or make the route honestly `def` (FastAPI runs it
  in a thread).
- Sessions, auth and pagination come from dependencies (`Depends(get_db)`); never
  build a session or long-lived client inline in a handler.
- External HTTP calls always carry an explicit timeout.
- Do not hold a database transaction across an external call. Use a row lock
  (`FOR UPDATE`) for read-modify-write on shared rows.
- Fire-and-forget database tasks risk connection-pool exhaustion: prefer one
  bounded writer over per-event task spawns.

## Routers, services, schemas

- Routers stay thin: parse and validate, call a service, shape the response.
  Business behavior lives in the service layer.
- Separate request, update and response schemas; do not reuse a create schema as
  a response.
- `response_model=` on every data-returning route, and response schemas never
  carry passwords, hashes, tokens or internal auth state.
- Let Pydantic express constraints (`Field(ge=1, le=100)`, `constr`, enums)
  instead of hand-written `if` validation. If a base model scrubs or normalizes
  input, check the whole model tree, not one class.
- If a structural test freezes the route inventory, a route add, remove or change
  moves it deliberately with the route change; a matching literal alone is not
  correctness.

## Error handling: no silent failures

- No bare `except:` and no `except Exception: pass`. Catch the specific exception,
  handle it or re-raise. Preserve diagnostic context where safe; suppress
  exception chaining explicitly at auth or remote translation boundaries so
  upstream credentials cannot leak through a traceback.
- No error-to-default fallbacks that hide breakage (returning `[]` or `None` on
  failure with no log is a downstream mystery). Log at the right severity with
  context.
- Transactional work needs an explicit failure path. Know whether your audit
  helper commits itself or rides the caller's single commit.
- Diagnose tooling and infrastructure failures before continuing that action;
  repair ordinary faults within scope and rerun the relevant check. No blind retries.

## Security habits

- SQL is parameterized, always: no f-string or `+` query building (ORM, or
  `sa.text()` with bound parameters).
- `subprocess` with an argument list, never `shell=True` with interpolated values.
- Validate and normalize any user-controlled path (`os.path.normpath`, reject `..`).
- No `eval`/`exec`, no `pickle` on untrusted data, `yaml.safe_load` only.
- Redact credentials, cookies, authorization headers and tokens from every log
  line and audit record (recursive redaction).

## Pythonic idioms (quality floor)

- Type annotations on all public function signatures; `X | None` for nullables;
  avoid `Any` when a real type exists.
- Avoid mutable defaults: use `None` and initialize only when `x is None`, so valid
  falsey caller values are preserved.
- Context managers (`with`) for every resource; generators for large iterations.
- `isinstance()` not `type() ==`; `is None` not `== None`; `Enum` over magic
  numbers; `"".join()` over string concatenation in loops; do not shadow builtins.
- `@dataclass(frozen=True)` or `NamedTuple` for small immutable value objects;
  `typing.Protocol` when a service boundary needs a duck-typed contract.
- `logging`, not `print()` (also in code that runs as a service).
- Refactor complexity when the requested behavior needs it; function length or
  parameter count alone does not justify expanding the change.

## Testing the FastAPI way

- Override the exact dependency used by `Depends` via `app.dependency_overrides`
  and clear it after the test; use an async test client for async app paths.
- Cover the changed behavior and its failure modes; do not add tests that merely
  mirror the edit.
- Database tests use the wrapper-derived checkout namespace, never production or
  the shared template database. Preserve both fail-closed conftest guards.

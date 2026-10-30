# Architecture Notes

## Separation boundary
- Upstream `apps/`, `crates/`, `docs/`, and `Cargo.toml` remain owned by CADCraft.
- `ai-platform/` is a Python API service and must not import private Rust internals.
- `app/cad/adapter.py` is the only planned boundary for CAD command integration.
- Prefer upstream MCP, JSON control channel, or CLI rather than patching CAD Core.
- Check exact schemas and supported commands against the checked-out upstream version.

## Planned request path
User prompt -> discipline router -> plan -> validation -> user approval -> adapter -> CADCraft -> inspect/render -> audit result.

## Future services (not implemented)
- Provider router and secrets management
- PostgreSQL project metadata and audit events
- Redis job queue for long-running operations
- Vector search/RAG for manuals and standards
- Tenant auth, role-based authorization, quotas and billing
- Engineering agents with explicit human review

## Safety
- Keep API keys server-side.
- Do not execute model-generated shell commands.
- Treat imported drawings and retrieved documents as untrusted input.
- Require explicit confirmation for edits and file exports.
- Keep test fixtures separate from real engineering projects.

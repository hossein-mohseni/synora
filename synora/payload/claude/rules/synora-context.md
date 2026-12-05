# Synora context layer — tools on demand (no always-on pipeline)
Use the cheapest tool that answers the question. Do not invoke a tool "because it exists". Never retrieve the same thing twice.
| Need | Tool |
|---|---|
| Known file/symbol, small file | direct Read / rg |
| Callers, callees, dead code, architecture overview of an indexed repo | codebase-memory MCP (`search_graph`, `trace_call_path`, `get_architecture`) |
| Concept search when you don't know the file | semble `search` (read only the returned range) |
| Dependency/structure across modules, onboarding to a large area | graphify (`GRAPH_REPORT.md` first; never raw `graph.json`) |
| Noisy shell output (git, tests, installs, listings) | rtk (a hook rewrites Bash commands automatically; `SYNORA_RTK=0` disables) |
Trivial tasks: no retrieval tools at all. If an index is stale or missing, say so and fall back to Read/rg rather than rebuilding it implicitly.
Never load a file >200 lines in full when a range answers the question.

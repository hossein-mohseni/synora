// Model identification for routing diagnostics. Exact aliases / ids only — a name that merely contains
// "opus" (e.g. "opusplan", "my-opus-proxy") is NOT an Opus session. `opusplan` is a hybrid: Opus in
// plan mode, Sonnet while executing.

const ALIASES = new Set(["opus", "sonnet", "haiku"]);
const ID_RE = /^(?:[a-z0-9-]+\.)?(?:anthropic\.)?claude-(?:\d+(?:[.-]\d+)*-)?(opus|sonnet|haiku)(?:[-@:]|$)/i;

export function parseModel(raw) {
  const text = String(raw ?? "").trim();
  if (!text) return { raw: "", kind: "missing", family: "unknown" };
  const m = text.toLowerCase().replace(/\[\d+m\]$/, "");
  if (m === "opusplan") return { raw: text, kind: "hybrid", family: "opusplan", hybrid: { plan: "opus", execute: "sonnet" } };
  if (ALIASES.has(m)) return { raw: text, kind: "alias", family: m };
  const id = ID_RE.exec(m);
  if (id) return { raw: text, kind: "id", family: id[1].toLowerCase() };
  return { raw: text, kind: "unknown", family: "unknown" }; // incl. "default"/"best": resolved by the account, not knowable here
}

// permissionMode comes from hook input when present ("plan" => opusplan is using Opus).
export function describeModel(info, permissionMode) {
  const { kind, family } = info;
  if (kind === "missing") return { active: "unknown", mainIsOpus: "unknown", text: "model metadata unavailable: cannot verify the orchestrator model" };
  if (kind === "unknown") return { active: "unknown", mainIsOpus: "unknown", text: `unrecognised model '${info.raw}': cannot verify the orchestrator model` };
  if (kind === "hybrid") {
    const active = permissionMode === "plan" ? "opus" : permissionMode ? "sonnet" : "sonnet-or-opus";
    return { active, mainIsOpus: "plan-only", text: `opusplan (hybrid): Opus only in plan mode, Sonnet while executing; now ${permissionMode ? `${permissionMode} mode -> ${active}` : "mode unknown"}` };
  }
  return { active: family, mainIsOpus: family === "opus", text: `${info.raw} (${family}${family === "opus" ? ", orchestrator" : ""})` };
}

// Record the model seen at SessionStart; report a change between observations.
export function observe(session, raw, source = "") {
  const info = parseModel(raw);
  const prev = session.model;
  const history = [...(session.modelHistory || [])];
  const changed = prev !== undefined && prev !== info.raw;
  if (prev === undefined || changed) history.push({ model: info.raw, source, ts: new Date().toISOString() });
  return { info, changed, from: prev, session: { ...session, model: info.raw, modelHistory: history.slice(-10) } };
}

// Subagents inherit the CURRENT main-session model; deny `general-purpose` only when that is provably Opus.
export const inheritsOpus = (info, permissionMode) => describeModel(info, permissionMode).active === "opus";

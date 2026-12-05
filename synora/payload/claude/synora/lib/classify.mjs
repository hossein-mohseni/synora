// Prompt Master stage 2 — deterministic request classification (no LLM, no I/O).
// Heuristic by design: the orchestrator may RAISE complexity/risk, never lower them.

const CATEGORY_RULES = [
  ["PREMORTEM", /pre-?mortem|assume (it )?(has )?failed|what will kill/i],
  ["GRILL", /\bgrill\b|stress-?test|poke holes|challenge (this|my|the)/i],
  ["COMMIT", /\b(commit|changelog|pull request|diff)\b|\bPR\b/i],
  ["DEBUG", /\b(fix|error|bug|crash|exception|traceback|broken|regression|fails?|failing)\b/i],
  ["REFACTOR", /\b(refactor|clean ?up|simplify|improve|restructure|rename)\b/i],
  ["FEATURE", /\b(add|build|implement|create|new|enhance|integrate|migrate|remove|replace|update|upgrade|install|enable)\b/i],
  ["BROWSER", /\b(e2e|screenshot|browser|click|ui test|validate)\b/i],
  ["REVIEW", /\b(review|audit|assess|check)\b/i],
  ["DOCS", /\b(explain|document|what does|how (does|do|to)|why)\b/i],
];
const MUTATING = new Set(["DEBUG", "REFACTOR", "FEATURE", "BROWSER"]);
const CROSS_CUTTING =
  /\b(architect\w*|pipeline|migrat\w+|end-to-end|entire|whole|repository|ci\/cd|schema|database|security|authenticat\w+|orchestrat\w+|all agents|multi-?(agent|module|service)|workflow|merge protection|quality gates?)\b/gi;
const HIGH_RISK =
  /\b(delete|drop|purge|wipe|truncate|force[- ]push|reset --hard|production|prod|credentials?|secrets?|tokens?|passwords?|payments?|billing|irreversible|rm -rf)\b/i;
const MED_RISK =
  /\b(auth\w*|security|database|schema|migration|permissions?|ci\/cd|deploy\w*|public api|breaking)\b/i;
const UI =
  /\b(ui|ux|page|component|button|form|css|scss|layout|responsive|screen|browser|frontend|html|tsx|jsx|modal|navbar|sidebar|footer|dialog|dashboard|widget|colou?rs?|styles?|styling|theme|font|padding|icon|tailwind|svelte|vue|animation|tooltip|dropdown|toast|viewport)\b/i;
// Does the request ask for a change? Separate from category: "make the button blue" is GENERAL but changes state.
const MODIFY =
  /\b(change|make|set|adjust|tweak|move|resize|align|restyle|recolou?r|redesign|rework|swap|hide|show|center|centre|fix|add|build|implement|create|update|remove|replace|refactor|rename|migrate|enhance|improve|integrate|upgrade|install|enable|disable|convert|rewrite|modify|edit|delete|apply|turn|increase|decrease|reduce|polish)\b/i;
const QUESTION_START =
  /^\s*(explain|what|why|how|which|where|who|when|describe|list|summari[sz]e|review|audit|assess|analy[sz]e|investigate|compare|is|are|does|can you (explain|tell|describe|show)|tell me)\b/i;
const THEN_ACT = /\b(and|then|also|please)\s+(fix|change|make|update|add|implement|apply|adjust|refactor|remove|replace)\b/i;
const AMBIGUOUS = /\b(somehow|maybe|not sure|or something|whatever|figure out|best way|tbd)\b/i;
const ACK = /^(yes|yep|y|no|nope|ok|okay|go|go ahead|proceed|continue|approved?|do it|sure|confirmed?|stop|cancel)\b[\s.!,]*/i;

const LEVELS = ["trivial", "simple", "moderate", "complex"];

export function category(prompt) {
  for (const [name, re] of CATEGORY_RULES) if (re.test(prompt)) return name;
  return "GENERAL";
}

export function classify(prompt) {
  const text = String(prompt || "");
  const cat = category(text);
  const bullets = (text.match(/^\s*([-*]|\d+[.)])\s/gm) || []).length;
  const cross = new Set((text.match(CROSS_CUTTING) || []).map((s) => s.toLowerCase())).size;

  let score = 0;
  if (text.length > 400) score++;
  if (text.length > 1200) score++;
  if (text.length > 3000) score++;
  if (bullets >= 5) score++;
  if (bullets >= 15) score++;
  score += Math.min(cross, 3);
  if (cat === "FEATURE" || cat === "REFACTOR") score++;
  if (cat === "DOCS" || cat === "GENERAL" || cat === "COMMIT") score--;

  let complexity = score <= 0 && text.length < 300 ? "trivial" : score <= 1 ? "simple" : score <= 3 ? "moderate" : "complex";
  const risk = HIGH_RISK.test(text) ? "high" : MED_RISK.test(text) ? "medium" : "low";
  const ui = UI.test(text);
  const ambiguous = AMBIGUOUS.test(text);
  // research-only: a question/review that does not also ask for the change
  const researchOnly = QUESTION_START.test(text) && !THEN_ACT.test(text);
  const modifies = MODIFY.test(text) && !researchOnly;
  return {
    category: cat,
    complexity,
    risk,
    ui,
    // kept separate: category / changes repo state (mutating) / changes UI (uiChange) -> UI validation required
    mutating: MUTATING.has(cat) || modifies,
    uiChange: ui && modifies,
    investigate: complexity !== "trivial" && cat !== "GENERAL" && cat !== "GRILL",
    // Grill Me policy: complex tasks, or moderate tasks with real ambiguity. Never trivial/simple.
    grill: complexity === "complex" || (ambiguous && complexity === "moderate"),
  };
}

// Raise-only merge: a model re-classification can never weaken the gate.
export function raise(cls, patch) {
  const out = { ...cls };
  if (patch.complexity && LEVELS.indexOf(patch.complexity) > LEVELS.indexOf(cls.complexity)) out.complexity = patch.complexity;
  if (patch.risk && ["low", "medium", "high"].indexOf(patch.risk) > ["low", "medium", "high"].indexOf(cls.risk)) out.risk = patch.risk;
  if (patch.ui) {
    out.ui = true;
    out.uiChange = true;
  }
  if (patch.grill) out.grill = true;
  if (out.complexity === "complex") out.grill = true;
  return out;
}

// A reply to an open question / short acknowledgement continues the current task.
export function isContinuation(prompt, st) {
  if (!st || st.phase === "completed") return false;
  const text = String(prompt || "").trim();
  if (st.awaiting === "user") return true;
  return text.split(/\s+/).length <= 8 && ACK.test(text);
}

export const isSlashCommand = (p) => /^\s*\//.test(String(p || ""));

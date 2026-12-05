// Model router + dynamic agent scheduler. Pure functions; no fixed agent count.
// Input:  { budgetTokens?, workstreams: [{ id, kind, deps?: [id], files?: [path], est?: "S"|"M"|"L" }] }
// Output: { waves: [[{ id, model, mode }]], notes: [] }  — wave width falls out of deps, file conflicts and budget.

const OPUS_KINDS = new Set(["architecture", "root-cause", "review", "premortem", "design"]);
const HAIKU_KINDS = new Set(["mechanical", "rename", "format", "typo"]);
const SONNET_KINDS = new Set(["implement", "refactor", "test", "investigate", "docs", "ui-test"]);
const COST = { S: 8_000, M: 25_000, L: 60_000 };

export function routeModel(kind) {
  if (OPUS_KINDS.has(kind)) return "opus";
  if (HAIKU_KINDS.has(kind)) return "haiku";
  if (SONNET_KINDS.has(kind)) return "sonnet";
  throw new Error(`unknown workstream kind '${kind}' (known: ${[...OPUS_KINDS, ...SONNET_KINDS, ...HAIKU_KINDS].join(", ")})`);
}

export function schedule({ workstreams, budgetTokens = 150_000 }) {
  const byId = new Map(workstreams.map((w) => [w.id, w]));
  if (byId.size !== workstreams.length) throw new Error("duplicate workstream id");
  for (const w of workstreams) for (const d of w.deps || []) if (!byId.has(d)) throw new Error(`${w.id}: unknown dep '${d}'`);

  const notes = [];
  const done = new Set();
  const waves = [];
  let pending = [...workstreams];

  while (pending.length) {
    const ready = pending.filter((w) => (w.deps || []).every((d) => done.has(d)));
    if (!ready.length) throw new Error(`dependency cycle among: ${pending.map((w) => w.id).join(", ")}`);

    // Greedy pack: skip streams whose files overlap one already in the wave; stop at the token budget.
    const wave = [];
    const files = new Set();
    let spent = 0;
    for (const w of ready) {
      const cost = COST[w.est || "M"] ?? COST.M;
      const clash = (w.files || []).find((f) => files.has(f));
      if (clash) {
        notes.push(`${w.id} deferred: shares ${clash} with a parallel stream`);
        continue;
      }
      if (wave.length && spent + cost > budgetTokens) {
        notes.push(`${w.id} deferred: wave token budget ${budgetTokens} reached`);
        continue;
      }
      wave.push(w);
      spent += cost;
      (w.files || []).forEach((f) => files.add(f));
    }
    waves.push(
      wave.map((w) => ({
        id: w.id,
        model: routeModel(w.kind),
        // Spawning costs a cold context; a single tiny mechanical/docs edit is cheaper done inline.
        mode: workstreams.length === 1 && (w.est || "M") === "S" && (w.files || []).length <= 1 && HAIKU_KINDS.has(w.kind) ? "inline" : "delegate",
      })),
    );
    wave.forEach((w) => done.add(w.id));
    pending = pending.filter((w) => !done.has(w.id));
  }
  return { waves, notes };
}

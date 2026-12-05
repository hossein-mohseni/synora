// Pure merge-guard decision logic (no I/O): parse committed quality records, compare with the base branch,
// and require a TRUSTED approval where one is needed. A "Status: APPROVED" line in a Markdown file is
// necessary but never sufficient: it can be typed by any contributor. Authority comes from a GitHub PR
// review by a configured approver, on the exact head commit, not superseded and not dismissed.
//
// Rules (all fail closed):
//  * every required CI check must be a completed GitHub Actions check run with conclusion "success" ON THE HEAD COMMIT
//    (skipped / failed / cancelled / missing / still running all block);
//  * required manual test: Status must be APPROVED AND an authorized approving review must exist at head;
//  * pre-mortem record: open Critical/High block; dispositioned Critical/High need `by: user` AND the
//    authorized review; unreadable/invalid records block; records are read from JSON (the .md is a copy);
//  * incomplete-task markers block;
//  * a blocking doc/record present on the base branch cannot be deleted or downgraded by the PR.

const MANUAL_STATUS = new Set(["PENDING", "APPROVED", "FAILED"]);
const SEVERITIES = new Set(["critical", "high", "medium", "info"]);
const FINDING_STATUS = new Set(["open", "resolved", "dispositioned", "recorded"]);

export function parseManualTest(text) {
  const raw = (/^Status:\s*(\w+)/im.exec(text)?.[1] || "MISSING").toUpperCase();
  return { status: MANUAL_STATUS.has(raw) ? raw : "INVALID", rawStatus: raw, required: !/^Required for merge:\s*no\b/im.test(text) };
}

// {ok, findings[], error?}. JSON is authoritative; legacy .md records are read from their table (not the header count).
export function parsePremortem(file, text) {
  if (file.endsWith(".json")) {
    try {
      const j = JSON.parse(text);
      if (!j || j.schema !== 1 || !Array.isArray(j.findings)) return { ok: false, error: "unsupported schema", findings: [] };
      for (const f of j.findings) if (!SEVERITIES.has(f.severity) || !FINDING_STATUS.has(f.status)) return { ok: false, error: `invalid finding #${f.id}`, findings: [] };
      return { ok: true, findings: j.findings };
    } catch (e) {
      return { ok: false, error: `unreadable JSON (${e.message})`, findings: [] };
    }
  }
  const findings = [...text.matchAll(/^\|\s*(\d+)\s*\|\s*(critical|high|medium|info)\s*\|\s*(\w+)\s*\|/gim)].map((m) => ({ id: m[1], severity: m[2].toLowerCase(), status: m[3].toLowerCase() }));
  const header = Number(/^Open Critical\/High:\s*(\d+)/im.exec(text)?.[1] ?? 0);
  const rows = findings.filter((f) => ["critical", "high"].includes(f.severity) && f.status === "open").length;
  if (header > rows) for (let i = 0; i < header - rows; i++) findings.push({ id: `hdr${i}`, severity: "high", status: "open" });
  return { ok: true, findings, legacy: true };
}

// Latest decisive review per user, then: authorized + APPROVED + commit_id == head.
export function authorizedApproval({ reviews, headSha, approvers }) {
  const allowed = new Set((approvers || []).map((a) => String(a).toLowerCase()));
  if (!allowed.size) return { ok: false, reason: "no approvers configured (.github/synora-approvers.json)" };
  if (!headSha) return { ok: false, reason: "head commit unknown: cannot bind approval to a commit" };
  if (!Array.isArray(reviews)) return { ok: false, reason: "review data unavailable" };
  const latest = new Map();
  for (const r of [...reviews].sort((a, b) => String(a.submitted_at || "").localeCompare(String(b.submitted_at || "")))) {
    const login = String(r.user?.login || "").toLowerCase();
    if (login && ["APPROVED", "CHANGES_REQUESTED", "DISMISSED"].includes(r.state)) latest.set(login, r);
  }
  const notes = [];
  let stale = null;
  for (const [login, r] of latest) {
    if (!allowed.has(login)) {
      if (r.state === "APPROVED") notes.push(`approval by '${login}' ignored: not an authorized approver`);
      continue;
    }
    if (r.state === "CHANGES_REQUESTED") return { ok: false, reason: `changes requested by '${login}'`, notes };
    if (r.state === "DISMISSED") {
      stale = `approval by '${login}' was dismissed`;
      continue;
    }
    if (r.commit_id !== headSha) stale = `approval by '${login}' is for ${String(r.commit_id).slice(0, 7)}, head is ${headSha.slice(0, 7)} (stale)`;
    else return { ok: true, by: login, notes };
  }
  return { ok: false, reason: stale || "no approving review from an authorized approver", notes };
}

const byFile = (docs) => new Map((docs || []).map((d) => [d.file, d]));

// CI must have passed ON THE HEAD COMMIT, as reported by the GitHub Actions app (a same-named status from another
// app or an unrelated commit does not count). `runs` = check runs of the head sha from the GitHub API.
// Returns {problems, pending}; `pending` lets the I/O wrapper wait for CI instead of failing a race.
export function evaluateChecks({ runs, required, app = "github-actions" }) {
  const problems = [];
  const pending = [];
  if (!Array.isArray(runs)) return { problems: ["check-run data unavailable: cannot verify CI"], pending };
  if (!required || !required.length) return { problems: ["no required checks configured (.github/synora-approvers.json requiredChecks)"], pending };
  for (const name of required) {
    const mine = runs.filter((r) => r.name === name && (r.app?.slug || "") === app);
    if (!mine.length) {
      problems.push(`required check '${name}' has not reported for this commit`);
      pending.push(name);
      continue;
    }
    const latest = [...mine].sort((a, b) => String(b.started_at || "").localeCompare(String(a.started_at || "")))[0];
    if (latest.status !== "completed") {
      problems.push(`required check '${name}' is still ${latest.status}`);
      pending.push(name);
    } else if (latest.conclusion !== "success") problems.push(`required check '${name}' ${latest.conclusion} (must be success)`);
  }
  return { problems, pending };
}

export function evaluate({ manual = [], premortem = [], incomplete = [], base = null, checks = null, reviews = null, headSha = null, approvers = [] }) {
  const problems = [];
  const notes = [];
  let needsApproval = false;
  let pending = [];

  if (checks) {
    const c = evaluateChecks(checks);
    problems.push(...c.problems);
    pending = c.pending;
  }

  for (const d of manual) {
    const m = parseManualTest(d.text);
    if (m.status === "INVALID") problems.push(`${d.file}: manual test Status '${m.rawStatus}' is not PENDING|APPROVED|FAILED`);
    else if (m.required && m.status !== "APPROVED") problems.push(`${d.file}: manual test is ${m.status} (a human must run it and set Status: APPROVED)`);
    else if (m.required) needsApproval = true;
  }
  const headManual = byFile(manual);
  for (const d of (base && base.manual) || []) {
    const bm = parseManualTest(d.text);
    if (!bm.required || bm.status === "APPROVED") continue;
    const h = headManual.get(d.file);
    if (!h) problems.push(`${d.file}: required manual test (${bm.status} on base) was removed by this change`);
    else if (!parseManualTest(h.text).required) problems.push(`${d.file}: 'Required for merge' was downgraded by this change`);
  }

  const headPm = byFile(premortem);
  for (const d of premortem) {
    const p = parsePremortem(d.file, d.text);
    if (!p.ok) {
      problems.push(`${d.file}: pre-mortem record invalid (${p.error})`);
      continue;
    }
    for (const f of p.findings.filter((x) => ["critical", "high"].includes(x.severity))) {
      if (f.status === "open") problems.push(`${d.file}: open ${f.severity.toUpperCase()} finding #${f.id}${f.title ? ` ${f.title}` : ""}`);
      else if (f.status === "dispositioned") {
        needsApproval = true;
        if (f.by !== "user" && !p.legacy) problems.push(`${d.file}: ${f.severity.toUpperCase()} finding #${f.id} dispositioned without 'by: user'`);
      }
    }
  }
  for (const d of (base && base.premortem) || []) {
    const p = parsePremortem(d.file, d.text);
    const blocked = p.ok ? p.findings.some((f) => ["critical", "high"].includes(f.severity) && f.status === "open") : true;
    if (blocked && !headPm.has(d.file)) problems.push(`${d.file}: pre-mortem record with open/invalid findings on base was removed by this change`);
  }

  for (const d of incomplete) if (/^Status:\s*INCOMPLETE\b/im.test(d.text)) problems.push(`${d.file}: task was left incomplete (unmet completion conditions)`);

  if (needsApproval) {
    const a = authorizedApproval({ reviews, headSha, approvers });
    notes.push(...(a.notes || []));
    if (!a.ok) problems.push(`trusted approval missing: ${a.reason}`);
    else notes.push(`approved by '${a.by}' at ${headSha.slice(0, 7)}`);
  }
  return { problems, notes, needsApproval, pending };
}

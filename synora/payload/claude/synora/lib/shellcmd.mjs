// Minimal shell-command tokenizer for policy decisions. Not a shell: it only has to be conservative.
// Output: { segments: [{ argv, redirects:[{op,target}], sep }], flags:Set } where flags name constructs
// that cannot be analysed safely (command/process substitution, subshell, group, unterminated quote...).
// Comments are dropped, so a "# agent-browser" comment can never make a command look approved.
// dialect "posix" (Bash tool): backslash escapes; "powershell": backtick escapes, backslash literal.

const SEPS = new Set([";", "&&", "||", "|", "&", "\n"]);

export function parseShell(cmd, { dialect = "posix" } = {}) {
  const ps = dialect === "powershell";
  const s = String(cmd ?? "");
  const flags = new Set();
  const segments = [];
  let argv = [];
  let redirects = [];
  let cur = "";
  let has = false;
  let pendingRedirect = null; // {op}
  let i = 0;
  const heredocs = [];

  const endWord = () => {
    if (!has) return;
    if (pendingRedirect) {
      redirects.push({ op: pendingRedirect.op, target: cur });
      pendingRedirect = null;
    } else argv.push(cur);
    cur = "";
    has = false;
  };
  const endSegment = (sep) => {
    endWord();
    if (pendingRedirect) {
      flags.add("dangling-redirect");
      pendingRedirect = null;
    }
    if (argv.length || redirects.length) segments.push({ argv, redirects, sep });
    argv = [];
    redirects = [];
  };

  while (i < s.length) {
    const c = s[i];
    // --- quotes -------------------------------------------------------------------------
    if (c === "'") {
      const j = s.indexOf("'", i + 1);
      if (j < 0) {
        flags.add("unterminated-quote");
        cur += s.slice(i + 1);
        has = true;
        break;
      }
      cur += s.slice(i + 1, j);
      has = true;
      i = j + 1;
      continue;
    }
    if (c === '"') {
      has = true;
      i++;
      let closed = false;
      while (i < s.length) {
        const d = s[i];
        if (d === '"') {
          closed = true;
          i++;
          break;
        }
        if (!ps && d === "\\" && /["\\$`\n]/.test(s[i + 1] || "")) {
          cur += s[i + 1];
          i += 2;
          continue;
        }
        if (ps && d === "`" && i + 1 < s.length) {
          cur += s[i + 1];
          i += 2;
          continue;
        }
        if (d === "$" && s[i + 1] === "(") flags.add("substitution");
        if (!ps && d === "`") flags.add("substitution");
        if (d === "$" && (s[i + 1] === "{" || /[A-Za-z_]/.test(s[i + 1] || ""))) flags.add("expansion");
        cur += d;
        i++;
      }
      if (!closed) flags.add("unterminated-quote");
      continue;
    }
    // --- escapes --------------------------------------------------------------------------
    if (!ps && c === "\\") {
      if (s[i + 1] === "\n") {
        i += 2;
        continue;
      }
      cur += s[i + 1] ?? "";
      has = true;
      i += 2;
      continue;
    }
    if (ps && c === "`") {
      cur += s[i + 1] ?? "";
      has = true;
      i += 2;
      continue;
    }
    // --- whitespace / comments --------------------------------------------------------------
    if (c === "\n") {
      endSegment("\n");
      i++;
      // heredoc bodies are data, not commands
      while (heredocs.length) {
        const delim = heredocs.shift();
        let found = false;
        while (i <= s.length) {
          let nl = s.indexOf("\n", i);
          if (nl < 0) nl = s.length;
          const line = s.slice(i, nl).replace(/\r$/, "");
          i = nl + 1;
          if (line.trim() === delim || (delim.startsWith("-") && line.trim() === delim.slice(1))) {
            found = true;
            break;
          }
          if (nl >= s.length) break;
        }
        if (!found) flags.add("unterminated-heredoc");
      }
      continue;
    }
    if (c === " " || c === "\t" || c === "\r") {
      endWord();
      i++;
      continue;
    }
    if (c === "#" && !has) {
      while (i < s.length && s[i] !== "\n") i++;
      continue;
    }
    // --- substitution / grouping -----------------------------------------------------------
    if (c === "$" && s[i + 1] === "(") {
      flags.add("substitution");
      cur += "$(";
      has = true;
      i += 2;
      continue;
    }
    if (c === "`" && !ps) {
      flags.add("substitution");
      has = true;
      i++;
      continue;
    }
    if ((c === "<" || c === ">") && s[i + 1] === "(") {
      flags.add("process-substitution");
      i += 2;
      continue;
    }
    if (c === "(" || c === ")") {
      flags.add("subshell");
      i++;
      endWord();
      continue;
    }
    if ((c === "{" || c === "}") && !has && /[\s;]|^$/.test(s[i + 1] || " ")) {
      flags.add(ps ? "script-block" : "group");
      i++;
      continue;
    }
    if (ps && c === "$" && s[i + 1] === "{") flags.add("expansion");
    if (c === "$" && /[A-Za-z_]/.test(s[i + 1] || "")) flags.add("expansion");
    // --- operators -----------------------------------------------------------------------
    if (c === ";" || c === "|" || c === "&") {
      // fd duplication like 2>&1 / >&2 is handled in the redirect branch below, so a bare & here is control flow
      let op = c;
      if ((c === "&" || c === "|") && s[i + 1] === c) op = c + c;
      if (op === "&" && ps && !argv.length && !has) {
        i++; // PowerShell call operator: `& "tool" args`
        continue;
      }
      endSegment(op);
      i += op.length;
      continue;
    }
    if (c === ">" || c === "<") {
      // optional fd prefix already consumed into `cur` (e.g. 2>) -> drop pure digits
      if (has && /^\d+$/.test(cur)) {
        cur = "";
        has = false;
      } else endWord();
      let op = c;
      if (s[i + 1] === c) op = c + c;
      if (c === ">" && s[i + 1] === "&") {
        // 2>&1 style fd duplication: harmless unless it targets a name
        let j = i + 2;
        let tgt = "";
        while (j < s.length && /[\w-]/.test(s[j])) tgt += s[j++];
        i = j;
        if (!/^\d+$|^-$/.test(tgt)) pendingRedirect = { op: ">&" };
        if (pendingRedirect) {
          cur = tgt;
          has = true;
          endWord();
        }
        continue;
      }
      if (op === "<<") {
        // heredoc delimiter is the next word
        let j = i + 2;
        while (s[j] === " " || s[j] === "\t") j++;
        if (s[j] === "-") j++;
        let delim = "";
        const q = s[j] === "'" || s[j] === '"' ? s[j] : "";
        if (q) j++;
        while (j < s.length && !(q ? s[j] === q : /[\s;|&<>()]/.test(s[j]))) delim += s[j++];
        if (q) j++;
        heredocs.push(delim);
        flags.add("heredoc");
        i = j;
        continue;
      }
      if (op === "&>" ) op = ">";
      pendingRedirect = { op };
      i += op.length;
      continue;
    }
    cur += c;
    has = true;
    i++;
  }
  endSegment("");
  // env assignments (posix): FOO=bar cmd ...
  for (const seg of segments) {
    if (!ps) {
      const env = [];
      while (seg.argv.length && /^[A-Za-z_]\w*=/.test(seg.argv[0])) env.push(seg.argv.shift());
      if (env.length) seg.env = env;
    }
  }
  return { segments, flags };
}

// Strip directory and Windows extension: "C:\\x\\Node.EXE" -> "node".
export const exeName = (a) => String(a || "").replace(/^.*[\\/]/, "").replace(/\.(exe|cmd|bat|ps1)$/i, "").toLowerCase();
export const isBareName = (a) => !/[\\/]/.test(String(a || ""));
export { SEPS };

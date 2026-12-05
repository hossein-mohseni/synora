from __future__ import annotations

from pathlib import Path

ORCHESTRATOR_JS = r'''#!/usr/bin/env node
// AI Stack Orchestrator — model-agnostic. status / index / rebuild / semble.
const fs=require('fs'),path=require('path'),os=require('os');
const { execSync }=require('child_process');
const ROOT=process.cwd(), CACHE=path.join(ROOT,'.ai-cache'), LOG=path.join(CACHE,'stack.log');
const GOUT=path.join(ROOT,'graphify-out');
const ENV={...process.env, PATH:`${os.homedir()}/.local/bin:${process.env.PATH}`};
function log(m){fs.mkdirSync(CACHE,{recursive:true});fs.appendFileSync(LOG,`[${new Date().toISOString()}] ${m}\n`);}
function domains(){if(!fs.existsSync(GOUT))return[];return fs.readdirSync(GOUT).filter(n=>{try{return fs.statSync(path.join(GOUT,n)).isDirectory()}catch{return false}});}
function chk(l,c){try{const v=execSync(c,{encoding:'utf8',stdio:['pipe','pipe','pipe'],env:ENV}).trim().split('\n')[0];console.log(`  ${l.padEnd(20)}: ✓ ${v||'installed'}`);return true}catch{console.log(`  ${l.padEnd(20)}: ✗`);return false}}
function status(){
  console.log('━━━ AI Stack Status (model-agnostic) ━━━\n\nTools:');
  chk('codebase-memory-mcp','codebase-memory-mcp --version 2>/dev/null||echo check');
  chk('graphify','graphify --version 2>/dev/null||echo check');
  chk('semble','which semble 2>/dev/null||echo missing');
  chk('agent-browser','agent-browser --version 2>/dev/null||npx agent-browser --version 2>/dev/null||echo missing');
  chk('rtk','rtk --version 2>/dev/null||echo missing');
  const present=(label,list)=>{console.log('\nPLACEHOLDER'.replace('PLACEHOLDER',label));const hit=list.filter(([n,p])=>fs.existsSync(p));hit.forEach(([n,p])=>console.log(`  ${n.padEnd(16)}: ✓ ${p}`));if(!hit.length)console.log('  (none installed)');};
  present('MCP configs present:',[['claude','./.mcp.json'],['cursor','./.cursor/mcp.json'],['gemini','./.gemini/settings.json'],['vscode/copilot','./.vscode/mcp.json'],['antigravity','./.ai-stack/mcp.antigravity.json'],['codex',path.join(os.homedir(),'.codex/config.toml')],['windsurf',path.join(os.homedir(),'.codeium/windsurf/mcp_config.json')]]);
  present('Instruction files present:',['AGENTS.md','CLAUDE.md','GEMINI.md','.github/copilot-instructions.md','.clinerules','.cursor/rules','.windsurf/rules','.claude'].map(f=>[f,path.join(ROOT,f)]));
  console.log('\nDomain graphs:');
  const ds=domains(); if(!ds.length)console.log('  (none — run rebuild)');
  ds.forEach(d=>{const g=path.join(GOUT,d,'graph.json');console.log(`  ${d.padEnd(16)}: ${fs.existsSync(g)?'✓ '+(fs.statSync(g).size/1048576).toFixed(1)+'MB':'✗ rebuild '+d}`);});
  console.log(`\nManifest: ${fs.existsSync(path.join(ROOT,'.ai-stack/manifest.json'))?'✓':'—'}   Log: ${LOG}`);
}
function buildGraph(d,full=false){const dir=d==='root'?'.':d.replace(/-/g,'/');const out=path.join(GOUT,d);fs.mkdirSync(out,{recursive:true});console.log(`Building ${d} (${dir})...`);const cmds=[`graphify ${full?'':'update '}${dir} ${full?'':'--no-cluster '}--output ${out}`,`cd ${path.join(ROOT,dir)} && graphify update . --no-cluster`,`graphify update ${dir} --no-cluster`];let ok=false;for(const c of cmds){try{execSync(c,{stdio:'inherit',env:ENV,cwd:ROOT});ok=true;break}catch{}}const so=path.join(ROOT,dir,'graphify-out');if(fs.existsSync(so))try{execSync(`cp -r ${so}/. ${out}/`,{stdio:'ignore'})}catch{}log(`${d} graph ${ok?'built':'FAILED'}`);console.log(ok?`✓ ${d}`:`✗ ${d}`);}
function warmSemble(){try{execSync('semble search . --top-k 1',{stdio:'ignore',env:ENV});log('semble warmed')}catch{log('semble warmup skipped')}}
function indexCodebase(){try{execSync('codebase-memory-mcp index --path .',{stdio:'inherit',env:ENV});log('indexed')}catch{console.log('Ask the agent to "Index this project"')}}
const [,,cmd,dom]=process.argv;
switch(cmd){case 'status':status();break;case 'index':indexCodebase();break;
  case 'rebuild': dom?buildGraph(dom):(domains().forEach(d=>buildGraph(d)),warmSemble());break;
  case 'rebuild-full': dom?buildGraph(dom,true):domains().forEach(d=>buildGraph(d,true));break;
  case 'semble':warmSemble();break;
  default:console.log('Usage: status | index | rebuild [domain] | rebuild-full [domain] | semble');}
module.exports={status,buildGraph,warmSemble,indexCodebase,domains};
'''


def write_orchestrator(project_root: Path, *, dry_run: bool = False) -> None:
    path = project_root / "ai-stack-orchestrator.js"
    if dry_run:
        return
    path.write_text(ORCHESTRATOR_JS, encoding="utf-8")

#!/usr/bin/env python3
"""构建零后端、零外链的离线法律文书装配与校验工作台（docs/index.html），供 GitHub Pages 发布。"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lws import __version__, list_documents, list_samples, load_laws  # noqa: E402
from lws.documents import DRAFT_MARKERS  # noqa: E402
from lws.assembler import shared_fields  # noqa: E402
from lws.laws import known_law_articles  # noqa: E402


def build() -> pathlib.Path:
    docs = list_documents()
    samples = list_samples()
    laws = load_laws()
    known_pairs = sorted([list(p) for p in known_law_articles(laws)])
    payload = {
        "version": __version__,
        "documents": [dict(d, shared=shared_fields(d)) for d in docs],
        "samples": [
            {
                "slug": s["_slug"],
                "type": s["type"],
                "title": s.get("title", ""),
                "reference": s.get("reference") or {},
                "body": s["_body"],
            }
            for s in samples
        ],
        "draftMarkers": DRAFT_MARKERS,
        "knownPairs": known_pairs,
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>legal-writing-samples v{__version__} · 中文法律文书装配与条号校验台</title>
<style>
:root {{
  --bg:#f8fafc; --surface:#ffffff; --ink:#0f172a; --muted:#475569; --line:#e2e8f0;
  --brand:#1e40af; --ok:#166534; --ok-bg:#dcfce7; --danger:#991b1b; --danger-bg:#fee2e2;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; line-height:1.65; }}
header {{ background:#1e293b; color:#fff; padding:28px 20px; }}
.wrap {{ max-width:1100px; margin:0 auto; padding:0 16px; }}
h1 {{ margin:4px 0 8px; font-size:26px; }}
.lead {{ margin:0; opacity:.9; font-size:14px; max-width:780px; }}
.tabs {{ display:flex; gap:8px; margin:20px 0 16px; flex-wrap:wrap; }}
.tab {{ border:1px solid var(--line); background:#fff; padding:8px 16px; border-radius:8px; cursor:pointer; font-weight:600; font-size:14px; color:var(--muted); }}
.tab.active {{ background:var(--brand); color:#fff; border-color:var(--brand); }}
.panel {{ display:none; }}
.panel.active {{ display:block; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:start; }}
.card {{ background:var(--surface); border:1px solid var(--line); border-radius:12px; padding:18px; margin-bottom:14px; }}
label {{ display:block; font-size:13px; font-weight:600; color:var(--muted); margin:8px 0 4px; }}
select, input, textarea {{ width:100%; padding:9px 10px; border:1px solid #cbd5e1; border-radius:8px; font-size:14px; font-family:inherit; }}
textarea {{ min-height:240px; resize:vertical; }}
.btn {{ border:1px solid var(--line); background:#fff; padding:8px 14px; border-radius:8px; cursor:pointer; font-size:13px; font-weight:600; }}
.btn.primary {{ background:var(--brand); color:#fff; border-color:var(--brand); }}
.badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; font-weight:600; }}
.b-ok {{ background:var(--ok-bg); color:var(--ok); }}
.b-miss {{ background:var(--danger-bg); color:var(--danger); }}
.muted {{ color:var(--muted); font-size:13px; }}
pre {{ white-space:pre-wrap; background:#f8fafc; border:1px solid var(--line); border-radius:8px; padding:14px; font-size:13px; font-family:inherit; }}
footer {{ text-align:center; color:var(--muted); font-size:12px; padding:24px 16px; }}
@media (max-width:780px) {{ .grid {{ grid-template-columns:1fr; }} }}
main, .grid > *, .card, .panel, .wrap {{ min-width:0; }}
.card {{ overflow-wrap:anywhere; }}
button:focus-visible,a:focus-visible {{ outline:3px solid #b88630; outline-offset:3px; }}
.btn:disabled {{ opacity:.55; cursor:not-allowed; }}
.actions {{ display:flex; flex-wrap:wrap; gap:8px; margin:12px 0; align-items:center; }}
.review-note {{ background:#f4f6f3; border-left:3px solid var(--brand); padding:12px 14px; margin:12px 0; line-height:1.7; font-size:14px; }}
.review-note p {{ margin:4px 0; }}
.review-note button, .jump {{ font:inherit; color:var(--brand); border:0; background:none; cursor:pointer; text-decoration:underline; text-underline-offset:3px; padding:4px; }}
details > summary {{ cursor:pointer; color:var(--brand); font-weight:600; }}
.card mark {{ background:#ffe7a3; color:#302317; }}
.grid select, .grid input {{ max-width:100%; }}
@media(max-width:600px) {{
  .grid {{ display:block; }}
  .card {{ padding:14px; }}
  h1 {{ font-size:23px; }}
  .tabs {{ gap:5px; }}
  .tab {{ padding:9px; font-size:13px; }}
  .wrap {{ padding-inline:12px; }}
  .card pre {{ white-space:pre-wrap; overflow-wrap:anywhere; }}
  .card textarea {{ font-size:16px; }}
}}
</style>
</head>
<body>
<header>
  <div class="wrap">
    <div style="font-size:12px;opacity:.85;font-weight:700;">legal-writing-samples v{__version__} · 15 类法律文书 · 47 条现行法条白名单</div>
    <h1>中文法律文书在线装配、范文库与条号校验台</h1>
    <p class="lead">选择文书类型，逐项填写并定位空缺。可以导出本地草稿、送入要素校验，或使用 Python 工具装配 Word 文档。</p>
  </div>
</header>

<main class="wrap">
  <div style="font:14px/1.65 sans-serif;color:var(--muted)">本页在浏览器内处理，刷新后清空。请只使用虚构或脱敏内容。 <a style="color:var(--brand)" href="https://github.com/liujunchao-nju/legal-writing-samples">源码与使用说明</a></div>
  <div class="tabs">
    <button class="tab active" onclick="switchTab('check', this)">要素与法条联合校验</button>
    <button class="tab" onclick="switchTab('draft', this)">结构化文书装配器</button>
    <button class="tab" onclick="switchTab('samples', this)">15 篇公开案例范文库</button>
  </div>

  <section id="tab-check" class="panel active">
    <div class="grid">
      <div class="card">
        <label>文书类型</label>
        <select id="chkType" onchange="runCheck()"></select>
        <label>粘贴文书草稿（未登记的条号须查原文确认）</label>
        <textarea id="chkText" oninput="runCheck()"></textarea>
      </div>
      <div class="card">
        <div id="preflight" class="review-note" role="status"></div>
        <div id="chkResult"></div>
      </div>
    </div>
  </section>

  <section id="tab-draft" class="panel">
    <div class="grid">
      <div class="card">
        <label>选择要装配的文书类型</label>
        <select id="draftType" onchange="renderDraftForm()"></select>
        <label id="recipientLabel" for="d_recipient">受文主体</label>
        <input id="d_recipient" placeholder="填写受文主体" oninput="updateDraft()">
        <label id="signerLabel" for="d_signer">署名</label>
        <input id="d_signer" placeholder="填写署名" oninput="updateDraft()">
        <div id="draftFields"></div>
      </div>
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <strong>实时装配文书预览</strong>
          <button class="btn primary" onclick="copyDraft(this)">复制全文</button>
        </div>
        <div class="review-note" id="missing" role="status"></div>
        <div class="actions">
          <button id="toCheck" class="btn">送入要素校验</button>
          <button id="saveVars" class="btn">保存 JSON 草稿</button>
        </div>
        <p class="muted">切换文种时分别暂存，刷新后清空。下载文件含所填内容，仅用脱敏示例。要素校验按关键词匹配，标题也可能命中。</p>
        <pre id="draftPreview"></pre>
      </div>
    </div>
  </section>

  <section id="tab-samples" class="panel">
    <div class="card">
      <label>选择范文（共 15 篇，均标明参照案号或脱敏来源）</label>
      <select id="sampleSelect" onchange="renderSample()"></select>
      <div id="sampleMeta" class="muted" style="margin:10px 0;"></div>
      <pre id="sampleBody"></pre>
    </div>
  </section>
</main>

<footer>legal-writing-samples · 开源仓库 github.com/liujunchao-nju/legal-writing-samples · 范文均经脱敏处理，仅供教学参考，不构成法律意见。</footer>

<script>
const DATA = {data_json};
const byId = id => document.getElementById(id);
function make(tag, text, parent, cls = "") {{
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = text;
  parent.append(el);
  return el;
}}
function downloadText(name, content) {{
  const url = URL.createObjectURL(new Blob([content], {{type:"text/plain;charset=utf-8"}}));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}}
const KNOWN = new Set(DATA.knownPairs.map(([l, n]) => `${{l}}#${{n}}`));
const CN_DIGITS = {{"零":0,"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9}};
const CN_UNITS = {{"十":10,"百":100,"千":1000}};

function switchTab(id, btn) {{
  document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  btn.classList.add("active");
  document.getElementById("tab-" + id).classList.add("active");
}}

function norm(s) {{ return (s || "").replace(/\\s+/g, ""); }}
function normLaw(s) {{ return norm(s).replace(/^中华人民共和国/, ""); }}
function cnToInt(s) {{
  if (/^\\d+$/.test(s)) return Number(s);
  let sec = 0, num = 0;
  for (const ch of s) {{
    if (ch in CN_DIGITS) num = CN_DIGITS[ch];
    else if (ch in CN_UNITS) {{ sec += (num || 1) * CN_UNITS[ch]; num = 0; }}
    else return null;
  }}
  return sec + num;
}}

function runCheck() {{
  const doc = DATA.documents.find(d => d.type === document.getElementById("chkType").value) || DATA.documents[0];
  const text = document.getElementById("chkText").value;
  const marker = new RegExp(DATA.draftMarkers, "g");
  const matches = [...text.matchAll(marker)];
  const body = norm(text.replace(marker,""));
  const terms = [doc.label,...doc.elements.flatMap(e=>[e.label,...e.keywords])];
  let rest = body;
  for(const word of terms.sort((a,b)=>b.length-a.length)) rest=rest.split(norm(word)).join("");
  const bare = text.trim() && !/[a-zA-Z0-9一-鿿]/.test(rest);
  const dateMissing = doc.elements.some(e=>e.label.includes("日期")) &&
    /具状人|签名|署名|申请人|答辩人|上诉人/.test(text) &&
    !/[0-9〇零一二三四五六七八九]{{4}}\\s*(?:年|[-./])\\s*[0-9一二三四五六七八九十]{{1,3}}\\s*(?:月|[-./])\\s*[0-9一二三四五六七八九十]{{1,3}}/.test(text);
  const panel = byId("preflight");
  panel.replaceChildren();
  make("strong",matches.length || bare || dateMissing ? "草稿有待补内容" : "只检查关键词，需人工核对内容",panel);
  if(dateMissing) make("p","未识别到完整日期，请人工核对落款。",panel);
  if(bare) make("p","只识别到标题或要素名称，未识别到具体内容。",panel);
  for(const m of matches) {{
    const b = make("button","定位 "+m[0].slice(0,24),panel,"btn");
    b.onclick=()=>{{
      const field=byId("chkText");
      field.focus(); field.setSelectionRange(m.index,m.index+m[0].length);
    }};
  }}
  make("p","核对当事人、具体请求、日期和证据能否相互印证。装配页单独填写，切换页面不会把自由文本自动拆成字段。",panel);
  const present = [], missing = [];
  doc.elements.forEach(el => {{
    const hit = (el.keywords || []).find(k => body.includes(norm(k)));
    if (hit) present.push({{ ...el, hit }});
    else if (el.required) missing.push(el);
  }});
  // 简易法条条号联合核验
  const unknown = [];
  for (const m of text.matchAll(/《(?![^》]*(?:合同|协议|章程|条约|公约|办法|细则))([^》]{{2,40}})》([^。；;！？\\n《]*)/g)) {{
    let law = normLaw(m[1]);
    const seg = m[2];
    if (seg.trim().startsWith("司法解释")) law += "司法解释";
    for (const am of seg.matchAll(/第([零一二三四五六七八九十百千]+|\\d+)条/g)) {{
      const num = cnToInt(am[1]);
      if (num && !KNOWN.has(`${{law}}#${{num}}`)) unknown.push(`《${{law}}》第${{num}}条`);
    }}
  }}
  const reqTotal = doc.elements.filter(e => e.required).length;
  const cov = reqTotal ? ((reqTotal - missing.length) / reqTotal * 100).toFixed(1) : "100.0";
  let html = `<div style="font-size:18px;font-weight:700;margin-bottom:10px;">必备要素关键词命中率：${{cov}}%（缺少 ${{missing.length}} 项）</div>`;
  if (bare || matches.length || dateMissing) html = "<strong>暂不显示百分比。需补充内容后重新检查。</strong>";
  if (unknown.length) {{
    html += `<div style="background:var(--danger-bg);color:var(--danger);padding:10px 12px;border-radius:8px;margin-bottom:12px;font-size:13px;"><strong>本地规则库未收录，请核对法条原文：</strong>${{[...new Set(unknown)].join("、").replace(/&/g,"&amp;").replace(/</g,"&lt;")}}</div>`;
  }}
  html += "<h4>缺失必备要素</h4>" + (missing.length ? missing.map(e => `<div style="margin:6px 0;"><span class="badge b-miss">缺失</span> <strong>${{e.label}}</strong><div class="muted">${{e.note || ""}}</div></div>`).join("") : '<p class="muted">关键词均出现过，仍需核实内容。</p>');
  html += "<h4>已命中要素</h4>" + present.map(e => `<div style="margin:4px 0;"><span class="badge b-ok">命中</span> ${{e.label}}（关键词：<code>${{e.hit}}</code>）</div>`).join("");
  document.getElementById("chkResult").innerHTML = html;
}}

const drafts = new Map();
function renderDraftForm() {{
  const doc = DATA.documents.find(d => d.type === document.getElementById("draftType").value) || DATA.documents[0];
  byId("recipientLabel").textContent = doc.elements.find(e => e.id === doc.shared.recipient)?.label || "受文主体";
  byId("signerLabel").textContent = doc.shared.role + "（日期自动填写）";
  const fields = doc.elements.filter(e => ![doc.shared.recipient, doc.shared.signature].includes(e.id));
  document.getElementById("draftFields").innerHTML = fields.map(e =>
    `<label for="df_${{e.id}}">${{e.label}}${{e.required ? "（必填）" : "（可选）"}}</label><input id="df_${{e.id}}" placeholder="${{(e.note || "").slice(0,50)}}" oninput="updateDraft()">`
  ).join("");
  const old = drafts.get(doc.type);
  byId("d_recipient").value = old?.recipient || "";
  byId("d_signer").value = old?.signer || "";
  fields.forEach(e => byId("df_" + e.id).value = old?.elements[e.id] || "");
  updateDraft();
}}

function updateDraft() {{
  const doc = DATA.documents.find(d => d.type === document.getElementById("draftType").value) || DATA.documents[0];
  const today = new Date();
  const pad = n => String(n).padStart(2, "0");
  const draft = {{
    type:doc.type, title:doc.label, elements:{{}},
    recipient:byId("d_recipient").value, signer:byId("d_signer").value,
    date:today.getFullYear() + "年" + pad(today.getMonth()+1) + "月" + pad(today.getDate()) + "日"
  }};
  const lines = ["# " + doc.label, ""];
  const todo = [];
  function inspect(key, name) {{
    const value = byId(key).value.trim();
    if (!value || new RegExp(DATA.draftMarkers).test(value) || /^【.*】$/.test(value)) todo.push([key, name]);
  }}
  const recipient = draft.recipient.trim() || "【待补充：受文主体】";
  const signature = doc.shared.role + "：" + (draft.signer.trim() || "【待补充：署名】") + "\\n日期：" + draft.date;
  doc.elements.forEach(e => {{
    if (e.id === doc.shared.recipient || e.id === doc.shared.signature) {{
      lines.push("## " + e.label, "", e.id === doc.shared.recipient ? recipient : signature, "");
      return;
    }}
    const key = "df_" + e.id;
    draft.elements[e.id] = byId(key).value;
    const value = draft.elements[e.id].trim();
    if (!value && !e.required) return;
    inspect(key, e.label);
    lines.push("## " + e.label, "", value || "【待补充：" + e.label + "】", "");
  }});
  inspect("d_recipient", "受文主体");
  inspect("d_signer", "署名");
  if (!doc.shared.recipient) lines.push("此致", recipient, "");
  if (!doc.shared.signature) lines.push(signature);
  drafts.set(doc.type, draft);
  byId("draftPreview").textContent = lines.join("\\n");
  const box = byId("missing");
  box.textContent = todo.length ? "待补 " + todo.length + " 项，点击定位 " : "必填字段已填写，请核实事实、金额和引文。";
  todo.forEach(([key, label]) => make("button", label, box, "btn").onclick = () => byId(key).focus());
  byId("toCheck").disabled = Boolean(todo.length);
  byId("toCheck").onclick = () => {{
    byId("chkType").value = doc.type;
    byId("chkText").value = byId("draftPreview").textContent;
    switchTab("check", document.querySelector(".tab"));
    runCheck();
  }};
  byId("saveVars").onclick = () => downloadText(doc.type + ".json", JSON.stringify(draft, null, 2));
}}

async function copyDraft(btn) {{
  try {{
    await navigator.clipboard.writeText(byId("draftPreview").textContent);
    btn.textContent = "已复制";
  }} catch {{
    btn.textContent = "请手动复制预览";
  }}
  setTimeout(() => btn.textContent = "复制全文", 1800);
}}

function renderSample() {{
  const s = DATA.samples.find(x => x.slug === document.getElementById("sampleSelect").value) || DATA.samples[0];
  const r = s.reference || {{}};
  document.getElementById("sampleMeta").innerHTML = `类型：<code>${{s.type}}</code> · 参照案例：${{r.case_name || "-"}} · 来源：${{r.source || "-"}} ${{r.case_id ? "(" + r.case_id + ")" : ""}}`;
  document.getElementById("sampleBody").textContent = s.body;
}}

const docOpts = DATA.documents.map(d => `<option value="${{d.type}}">${{d.label}} (${{d.type}})</option>`).join("");
document.getElementById("chkType").innerHTML = docOpts;
document.getElementById("draftType").innerHTML = docOpts;
document.getElementById("chkType").value = "complaint";
document.getElementById("draftType").value = "complaint";
document.getElementById("chkText").value = DATA.samples[0].body;
document.getElementById("sampleSelect").innerHTML = DATA.samples.map(s => `<option value="${{s.slug}}">${{s.slug}} · ${{s.title}}</option>`).join("");
runCheck();
renderDraftForm();
renderSample();
</script>
</body>
</html>
"""
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    p = build()
    print(f"已生成 {p} ({p.stat().st_size / 1024:.1f} KB)")

import json
import os
import pandas as pd
from regras_filtro import (
    DEFAULT_BIZ_PATTERN,
    DEFAULT_CONSELHO_PATTERN,
    DEFAULT_LLM_PATTERN,
    DEFAULT_MIN_CHARS,
    DEFAULT_NEG_PATTERN,
    DEFAULT_STRICT_AI,
)

# Lê para_codificar.csv se existir, senão usa candidatos.csv
CSV_PATH = (
    "triagem_consolidada.csv" if os.path.exists("triagem_consolidada.csv") else "candidatos.csv"
)
df = pd.read_csv(CSV_PATH).fillna("")


records = []
initial_tags = {}
initial_notes = {}

for idx, row in df.iterrows():
    post_id = str(row.get("id", ""))
    comments = []
    if "thread" in row and str(row["thread"]).strip().startswith("["):
        try:
            comments = json.loads(row["thread"])
        except Exception:
            comments = []

    if post_id and str(row.get("status", "")).strip():
        initial_tags[post_id] = str(row.get("status", "")).strip()
    if post_id and str(row.get("comentario", "")).strip():
        initial_notes[post_id] = str(row.get("comentario", "")).strip()

    records.append({
        "idx": int(idx) + 1,
        "id": post_id,
        "subreddit": str(row.get("subreddit", "")),
        "date": str(row.get("created_date", "")),
        "score": (
            int(row.get("score", 0)) if str(row.get("score", "")).isdigit() else 0
        ),
        "num_comments": (
            int(row.get("num_comments", 0))
            if str(row.get("num_comments", "")).isdigit()
            else 0
        ),
        "title": str(row.get("title", "")),
        "selftext": str(row.get("selftext", "")),
        "url": str(row.get("url", "")),
        "comments": comments,
    })

data_json = json.dumps(records, ensure_ascii=False).replace("</", "<\\/")
initial_tags_json = json.dumps(initial_tags, ensure_ascii=False).replace("</", "<\\/")
initial_notes_json = json.dumps(initial_notes, ensure_ascii=False).replace("</", "<\\/")
csv_filename_json = json.dumps(os.path.basename(CSV_PATH))

default_filters_json = json.dumps({
    "llm": DEFAULT_LLM_PATTERN,
    "strictAi": DEFAULT_STRICT_AI,
    "biz": DEFAULT_BIZ_PATTERN,
    "conselho": DEFAULT_CONSELHO_PATTERN,
    "neg": DEFAULT_NEG_PATTERN,
    "minChars": DEFAULT_MIN_CHARS,
    "highlight": True
}, ensure_ascii=False)

html_template = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
<title>Visualizador - {CSV_PATH}</title>
<style>
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #f0f2f5; color: #1c1e21; margin: 0; padding: 12px;
    padding-bottom: 84px;
  }}
  .container {{ max-width: 860px; margin: 0 auto; }}
  .topbar {{
    display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between;
    align-items: center; background: #fff; padding: 12px;
    border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 12px;
  }}
  .controls {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
  button, select, input[type=number], input[type=text] {{
    padding: 8px 11px; border: 1px solid #ccd0d5; border-radius: 8px;
    background: #fff; font-size: 14px; cursor: pointer; min-height: 38px;
  }}
  input[type=text], input[type=number] {{ cursor: text; }}
  button:active {{ transform: scale(0.98); }}
  button:hover {{ background: #f5f6f7; }}
  button.primary {{ background: #0066cc; color: #fff; border-color: #0066cc; font-weight: 600; }}
  button.primary:hover {{ background: #0052a3; }}
  button.toggle-filter-btn {{ background: #eef3f8; border-color: #b6c8dc; color: #0b4f8a; font-weight: 600; }}

  /* Painel de Filtros em Tempo Real */
  .filter-panel {{
    display: none; background: #fff; padding: 14px; border-radius: 10px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 12px;
    border-left: 4px solid #0066cc;
  }}
  .filter-panel.open {{ display: block; }}
  .filter-grid {{
    display: grid; grid-template-columns: 1fr; gap: 10px;
  }}
  .filter-group label {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12.5px; font-weight: 700; color: #374151; margin-bottom: 4px;
  }}
  .filter-group input[type=text] {{
    width: 100%; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 13px;
  }}
  .filter-group.neg label {{ color: #991b1b; }}
  .filter-group.neg input[type=text] {{ border-color: #fca5a5; background: #fef2f2; }}
  .filter-inline {{
    display: flex; flex-wrap: wrap; gap: 12px; align-items: center;
    font-size: 13px; margin-top: 4px;
  }}
  .filter-inline label {{ display: flex; align-items: center; gap: 5px; font-weight: 500; cursor: pointer; }}
  .regex-error {{
    color: #b91c1c; background: #fee2e2; padding: 6px 10px; border-radius: 6px;
    font-size: 12.5px; margin-top: 8px; display: none;
  }}
  .filter-stats {{
    font-size: 12.5px; color: #374151; background: #f3f4f6;
    padding: 8px 10px; border-radius: 6px; margin-top: 10px;
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; align-items: center;
  }}

  mark.hl-llm {{ background: #dbeafe; color: #1e3a8a; padding: 0 2px; border-radius: 3px; font-weight: 600; }}
  mark.hl-conselho {{ background: #dcfce7; color: #166534; padding: 0 2px; border-radius: 3px; font-weight: 600; }}
  mark.hl-biz {{ background: #fef3c7; color: #92400e; padding: 0 2px; border-radius: 3px; font-weight: 600; }}

  .card {{
    background: #fff; padding: 18px; border-radius: 10px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.08); min-height: 320px;
  }}
  .meta {{
    display: flex; flex-wrap: wrap; gap: 8px; font-size: 12.5px;
    color: #65676b; margin-bottom: 10px; align-items: center;
  }}
  .badge {{
    background: #e7f3ff; color: #1877f2; padding: 3px 8px;
    border-radius: 99px; font-weight: 600;
  }}
  h2 {{ margin: 0 0 14px 0; font-size: 19px; line-height: 1.35; word-break: break-word; }}
  .body-text {{
    font-size: 15px; line-height: 1.6; white-space: pre-wrap; word-break: break-word;
    color: #242526; border-top: 1px solid #ebedf0; padding-top: 14px;
  }}
  .tag-bar {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px;
    margin-top: 20px; padding-top: 14px; border-top: 1px solid #ebedf0;
  }}
  .tag-btn {{
    text-align: center; font-weight: 500; padding: 10px 6px; font-size: 13.5px;
  }}
  .tag-btn.active-valid {{ background: #d4edda; border-color: #28a745; color: #155724; font-weight: 700; }}
  .tag-btn.active-noise {{ background: #f8d7da; border-color: #dc3545; color: #721c24; font-weight: 700; }}
  .tag-btn.active-later {{ background: #fff3cd; border-color: #ffc107; color: #856404; font-weight: 700; }}
  .note-box {{
    margin-top: 14px; padding-top: 12px; border-top: 1px solid #ebedf0;
  }}
  .note-box label {{
    display: block; font-size: 13px; font-weight: 600; color: #4b4f56; margin-bottom: 6px;
  }}
  .note-box textarea {{
    width: 100%; min-height: 80px; padding: 10px 12px;
    border: 1px solid #ccd0d5; border-radius: 8px; font-family: inherit;
    font-size: 15px; line-height: 1.45; resize: vertical;
  }}
  .note-box textarea:focus {{
    outline: none; border-color: #0066cc;
    box-shadow: 0 0 0 2px rgba(0,102,204,0.15);
  }}
  .comments {{ margin-top: 20px; border-top: 2px solid #ebedf0; padding-top: 12px; }}
  .comment {{
    background: #f7f8fa; padding: 10px 12px; border-radius: 8px;
    margin-bottom: 8px; font-size: 13.5px; line-height: 1.45;
    white-space: pre-wrap; word-break: break-word;
  }}
  .hint {{ font-size: 12px; color: #65676b; text-align: center; margin-top: 12px; }}
  .status-msg {{ font-size: 12px; color: #65676b; width: 100%; }}
  .autosave-label {{ font-size: 12px; color: #4b4f56; display: flex; align-items: center; gap: 4px; }}

  .mobile-nav {{ display: none; }}

  @media (max-width: 640px) {{
    .desktop-nav {{ display: none; }}
    .mobile-nav {{
      display: flex; position: fixed; bottom: 0; left: 0; right: 0;
      background: #fff; border-top: 1px solid #ddd; padding: 10px 12px;
      justify-content: space-between; align-items: center; gap: 8px;
      box-shadow: 0 -2px 8px rgba(0,0,0,0.08); z-index: 100;
    }}
    .mobile-nav button {{ flex: 1; font-size: 15px; font-weight: 600; }}
    .hint {{ display: none; }}
    .topbar .controls {{ width: 100%; justify-content: space-between; }}
    select {{ flex: 1; max-width: 100%; }}
  }}
</style>
</head>
<body>
<div class="container">
  <div class="topbar">
    <div class="controls desktop-nav">
      <button onclick="prev()">← Anterior</button>
      <span id="counterDesktop" style="font-weight:600; min-width:85px; text-align:center;">1 / 1</span>
      <button class="primary" onclick="next()">Próximo →</button>
      <input type="number" id="jumpInput" min="1" placeholder="Ir #" style="width:78px;" onchange="jumpTo(this.value)">
    </div>

    <div class="controls">
      <select id="subFilter" onchange="applyFilter()">
        <option value="ALL">Todos subreddits</option>
      </select>
      <select id="statusFilter" onchange="applyFilter()">
        <option value="ALL">Todos status</option>
        <option value="UNCLASSIFIED">Sem classificação</option>
        <option value="valido">Válidos</option>
        <option value="ruido">Ruído</option>
        <option value="revisar">Revisar</option>
      </select>
      <button class="toggle-filter-btn" onclick="toggleFilterPanel()">⚙ Filtros Regex</button>
    </div>

    <div class="controls">
      <label class="autosave-label" id="autoSaveWrapper">
        <input type="checkbox" id="autoSaveToggle" checked onchange="syncDirtyState()"> Auto-save
      </label>
      <button id="btnChooseCsv" onclick="chooseCsvFile()">Vincular CSV</button>
      <button class="primary" onclick="saveCsv({{ manual: true }})">Salvar / Baixar CSV</button>
      <button onclick="document.getElementById('importCsvInput').click()" title="Carregar progresso de um CSV salvo">Importar CSV</button>
      <button onclick="clearLocalCache()" title="Apagar cache do navegador e recarregar dados do CSV consolidado">Limpar cache local</button>
      <input type="file" id="importCsvInput" accept=".csv" style="display:none" onchange="importCsvFile(event)">
      <span id="saveStatus" class="status-msg">Sem alterações</span>
    </div>
  </div>

  <!-- Painel retrátil de Filtros Regex em Tempo Real -->
  <div class="filter-panel" id="filterPanel">
    <div class="filter-grid">
      <div class="filter-group">
        <label>
          <span>1. Regex LLM — Incluir (case-insensitive)</span>
          <span style="font-weight:400; color:#6b7280;">Separe termos com |</span>
        </label>
        <input type="text" id="llmRegexInput" oninput="onFilterInput()">
      </div>

      <div class="filter-group">
        <label>
          <span>2. Regex BIZ — Incluir (case-insensitive)</span>
          <span style="font-weight:400; color:#6b7280;">Separe termos com |</span>
        </label>
        <input type="text" id="bizRegexInput" oninput="onFilterInput()">
      </div>

      <div class="filter-group">
        <label>
          <span>3. Regex CONSELHO — Incluir (case-insensitive)</span>
          <span style="font-weight:400; color:#6b7280;">Deixe vazio para desativar</span>
        </label>
        <input type="text" id="conselhoRegexInput" oninput="onFilterInput()">
      </div>

      <div class="filter-group neg">
        <label>
          <span>3. Regex NEGATIVA — Excluir posts que contenham (case-insensitive)</span>
          <span style="font-weight:400; color:#991b1b;">Deixe vazio para desativar</span>
        </label>
        <input type="text" id="negRegexInput" placeholder="Ex: \\bai[\\s-]+(?:saas|tools?)\b|check out my|waitlist" oninput="onFilterInput()">
      </div>

      <div class="filter-inline">
        <label><input type="checkbox" id="strictAiCheck" onchange="onFilterInput()"> Incluir <code>\\bAI\\b</code> (maiúsculo estrito)</label>
        <label><input type="checkbox" id="highlightCheck" onchange="render()"> Destacar palavras no texto</label>
        <label>Mín. caracteres: <input type="number" id="minCharsInput" min="0" step="50" style="width:80px; min-height:32px; padding:4px 8px;" oninput="onFilterInput()"></label>
      </div>
    </div>

    <div class="regex-error" id="regexError"></div>

    <div class="filter-stats">
      <span id="filterStatsText">Calculando...</span>
      <div style="display:flex; gap:6px; flex-wrap:wrap;">
        <button type="button" class="primary" onclick="exportFilteredCsv()" style="min-height:32px; padding:4px 10px; font-size:12.5px;">Baixar CSV Filtrado</button>
        <button type="button" onclick="copyPythonSnippet()" style="min-height:32px; padding:4px 10px; font-size:12.5px;">Copiar para filtro.py</button>
        <button type="button" onclick="resetFilters()" style="min-height:32px; padding:4px 10px; font-size:12.5px;">Restaurar padrão</button>
      </div>
    </div>
  </div>

  <div class="card" id="card"></div>
  <div class="hint">Atalhos PC: <b>←</b> Anterior | <b>→</b> Próximo | <b>1</b> Válido | <b>2</b> Ruído | <b>3</b> Revisar</div>
</div>

<!-- Barra inferior fixa para celular -->
<div class="mobile-nav">
  <button onclick="prev()">← Anterior</button>
  <span id="counterMobile" onclick="promptJump()" style="font-weight:700; min-width:80px; text-align:center; font-size:14px; cursor:pointer;">1 / 1</span>
  <button class="primary" onclick="next()">Próximo →</button>
</div>

<script>
const ALL_POSTS = {data_json};
const DEFAULT_CSV_NAME = {csv_filename_json};
const DEFAULT_FILTERS = {default_filters_json};
const AUTO_SAVE_INTERVAL_MS = 30000;
const SUPPORTS_FS_API = "showSaveFilePicker" in window;

let filtered = [...ALL_POSTS];
let current = 0;
let activeRegex = {{ llm: null, biz: null, neg: null }};

const csvTags = {initial_tags_json};
const csvNotes = {initial_notes_json};
const localTags = JSON.parse(localStorage.getItem("reddit_triage_tags") || "{{}}");
const localNotes = JSON.parse(localStorage.getItem("reddit_triage_notes") || "{{}}");

let tags = {{ ...localTags, ...csvTags }};
let notes = {{ ...localNotes, ...csvNotes }};
let savedFilters = JSON.parse(localStorage.getItem("reddit_realtime_filters") || "null") || {{ ...DEFAULT_FILTERS }};
let lastSavedCsvContent = localStorage.getItem("reddit_triage_last_saved_csv") || null;
let csvFileHandle = null;
let isSaving = false;

if (!SUPPORTS_FS_API) {{
  document.getElementById("btnChooseCsv").style.display = "none";
  document.getElementById("autoSaveWrapper").style.display = "none";
}}

// Preenche inputs de filtro com estado salvo ou padrão do filtro.py
document.getElementById("llmRegexInput").value = savedFilters.llm ?? DEFAULT_FILTERS.llm;
document.getElementById("bizRegexInput").value = savedFilters.biz ?? DEFAULT_FILTERS.biz;
document.getElementById("conselhoRegexInput").value = savedFilters.conselho ?? DEFAULT_FILTERS.conselho;
document.getElementById("negRegexInput").value = savedFilters.neg ?? DEFAULT_FILTERS.neg;
document.getElementById("strictAiCheck").checked = savedFilters.strictAi ?? DEFAULT_FILTERS.strictAi;
document.getElementById("highlightCheck").checked = savedFilters.highlight ?? DEFAULT_FILTERS.highlight;
document.getElementById("minCharsInput").value = savedFilters.minChars ?? DEFAULT_FILTERS.minChars;

const subs = [...new Set(ALL_POSTS.map(p => p.subreddit))].sort();
const sel = document.getElementById("subFilter");
subs.forEach(s => {{
  const opt = document.createElement("option");
  opt.value = s;
  opt.textContent = "r/" + s;
  sel.appendChild(opt);
}});

function toggleFilterPanel() {{
  document.getElementById("filterPanel").classList.toggle("open");
}}

function compileFilters() {{
  const llmRaw = document.getElementById("llmRegexInput").value.trim();
  const bizRaw = document.getElementById("bizRegexInput").value.trim();
  const conselhoRaw = document.getElementById("conselhoRegexInput").value.trim();
  const negRaw = document.getElementById("negRegexInput").value.trim();
  const strictAi = document.getElementById("strictAiCheck").checked;
  const minChars = Math.max(0, parseInt(document.getElementById("minCharsInput").value || "0", 10));
  const errBox = document.getElementById("regexError");

  try {{
    const llmRe = llmRaw ? new RegExp(llmRaw, "i") : null;
    const aiRe = strictAi ? /\\bAI\\b/ : null;
    const bizRe = bizRaw ? new RegExp(bizRaw, "i") : null;
    const conselhoRe = conselhoRaw ? new RegExp(conselhoRaw, "i") : null;
    const negRe = negRaw ? new RegExp(negRaw, "i") : null;

    errBox.style.display = "none";
    activeRegex = {{ llm: llmRe, ai: aiRe, biz: bizRe, conselho: conselhoRe, neg: negRe, minChars }};
    return true;
  }} catch (e) {{
    errBox.textContent = "Erro na expressão regular: " + e.message;
    errBox.style.display = "block";
    return false;
  }}
}}

function onFilterInput() {{
  savedFilters = {{
    llm: document.getElementById("llmRegexInput").value,
    biz: document.getElementById("bizRegexInput").value,
    conselho: document.getElementById("conselhoRegexInput").value,
    neg: document.getElementById("negRegexInput").value,
    strictAi: document.getElementById("strictAiCheck").checked,
    highlight: document.getElementById("highlightCheck").checked,
    minChars: parseInt(document.getElementById("minCharsInput").value || "0", 10)
  }};
  localStorage.setItem("reddit_realtime_filters", JSON.stringify(savedFilters));
  applyFilter();
}}

function resetFilters() {{
  localStorage.removeItem("reddit_realtime_filters");
  document.getElementById("llmRegexInput").value = DEFAULT_FILTERS.llm;
  document.getElementById("bizRegexInput").value = DEFAULT_FILTERS.biz;
  document.getElementById("conselhoRegexInput").value = DEFAULT_FILTERS.conselho;
  document.getElementById("negRegexInput").value = DEFAULT_FILTERS.neg;
  document.getElementById("strictAiCheck").checked = DEFAULT_FILTERS.strictAi;
  document.getElementById("highlightCheck").checked = DEFAULT_FILTERS.highlight;
  document.getElementById("minCharsInput").value = DEFAULT_FILTERS.minChars;
  onFilterInput();
}}

function copyPythonSnippet() {{
  const llmVal = document.getElementById("llmRegexInput").value.trim();
  const strictAi = document.getElementById("strictAiCheck").checked;
  const bizVal = document.getElementById("bizRegexInput").value.trim();
  const conselhoVal = document.getElementById("conselhoRegexInput").value.trim();
  const negVal = document.getElementById("negRegexInput").value.trim();

  const fullLlm = strictAi ? (llmVal ? `${{llmVal}}|(?-i:\\\\bAI\\\\b)` : `(?-i:\\\\bAI\\\\b)`) : llmVal;
  const snippet = [
    `LLM = re.compile(r"${{fullLlm}}", re.I)`,
    `BIZ = re.compile(r"${{bizVal}}", re.I)`,
    conselhoVal ? `CONSELHO = re.compile(r"${{conselhoVal}}", re.I)` : `CONSELHO = re.compile(r"")`,
    negVal ? `NEG = re.compile(r"${{negVal}}", re.I)` : `NEG = re.compile(r"(?!x)x")  # vazio`
  ].join("\\n");

  navigator.clipboard.writeText(snippet).then(() => {{
    alert("Regex copiada para a área de transferência! Cole no seu filtro.py.");
  }});
}}

function exportFilteredCsv() {{
  const headers = ["id", "subreddit", "created_date", "score", "num_comments", "title", "selftext", "url", "status", "comentario"];
  let csv = headers.join(",") + "\\n";

  filtered.forEach(p => {{
    const row = [
      p.id,
      p.subreddit,
      p.date,
      p.score,
      p.num_comments,
      p.title,
      p.selftext,
      p.url,
      tags[p.id] || "",
      notes[p.id] || ""
    ].map(escapeCsv);
    csv += row.join(",") + "\\n";
  }});

  const blob = new Blob(["\\uFEFF" + csv], {{ type: "text/csv;charset=utf-8;" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "candidatos_limpos.csv";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}}

function applyFilter() {{
  if (!compileFilters()) return;

  const subVal = document.getElementById("subFilter").value;
  const statusVal = document.getElementById("statusFilter").value;
  const {{ llm, ai, biz, conselho, neg, minChars }} = activeRegex;

  let barradosNeg = 0;

  filtered = ALL_POSTS.filter(p => {{
    const fullText = (p.title || "") + " " + (p.selftext || "");

    if (fullText.length < minChars) return false;

    const matchLlm = (!llm && !ai) || (llm && llm.test(fullText)) || (ai && ai.test(fullText));
    const matchBiz = !biz || biz.test(fullText);
    const matchConselho = !conselho || conselho.test(fullText);
    if (!matchLlm || !matchBiz || !matchConselho) return false;

    if (neg && neg.test(fullText)) {{
      barradosNeg++;
      return false;
    }}

    const matchSub = subVal === "ALL" || p.subreddit === subVal;
    const currentTag = tags[p.id] || "";
    let matchStatus = true;
    if (statusVal === "UNCLASSIFIED") matchStatus = !currentTag;
    else if (statusVal !== "ALL") matchStatus = currentTag === statusVal;

    return matchSub && matchStatus;
  }});

  document.getElementById("filterStatsText").innerHTML =
    `Total no arquivo: <b>${{ALL_POSTS.length}}</b> | Exibindo: <b>${{filtered.length}}</b> ` +
    `| Barrados por regex negativa: <b style="color:#991b1b;">${{barradosNeg}}</b>`;

  current = 0;
  render();
}}

function highlightText(rawText) {{
  let safe = escapeHtml(rawText);
  if (!document.getElementById("highlightCheck")?.checked) return safe;

  const llmRaw = document.getElementById("llmRegexInput").value.trim();
  const strictAi = document.getElementById("strictAiCheck").checked;
  const bizRaw = document.getElementById("bizRegexInput").value.trim();
  const conselhoRaw = document.getElementById("conselhoRegexInput")?.value.trim();

  try {{
    const parts = [];
    const llmSub = [];
    if (llmRaw) llmSub.push(llmRaw);
    if (strictAi) llmSub.push("\\\\bAI\\\\b");

    if (llmSub.length) parts.push(`(?<llm>${{llmSub.join("|")}})`);
    if (conselhoRaw) parts.push(`(?<conselho>${{conselhoRaw}})`);
    if (bizRaw) parts.push(`(?<biz>${{bizRaw}})`);

    if (!parts.length) return safe;

    const combinedRe = new RegExp(parts.join("|"), "gi");
    safe = safe.replace(combinedRe, (...args) => {{
      const match = args[0];
      const groups = args[args.length - 1] || {{}};
      if (groups.llm) {{
        if (!llmRaw && strictAi && match !== "AI") return match;
        return `<mark class="hl-llm">${{match}}</mark>`;
      }}
      if (groups.conselho) return `<mark class="hl-conselho">${{match}}</mark>`;
      if (groups.biz) return `<mark class="hl-biz">${{match}}</mark>`;
      return match;
    }});
  }} catch (e) {{
    // ignora falha enquanto digita regex incompleta
  }}
  return safe;
}}

function escapeCsv(val) {{
  return `"${{String(val ?? "").replace(/"/g, '""')}}"`;
}}

function buildCsvContent() {{
  const headers = ["id", "subreddit", "created_date", "score", "num_comments", "title", "selftext", "url", "status", "comentario"];
  let csv = headers.join(",") + "\\n";
  ALL_POSTS.forEach(p => {{
    csv += [
      escapeCsv(p.id),
      escapeCsv(p.subreddit),
      escapeCsv(p.date),
      escapeCsv(p.score),
      escapeCsv(p.num_comments),
      escapeCsv(p.title),
      escapeCsv(p.selftext),
      escapeCsv(p.url),
      escapeCsv((tags[p.id] || "").trim()),
      escapeCsv(notes[p.id] || "")
    ].join(",") + "\\n";
  }});
  return csv;
}}

function hasChangesToSave() {{
  return buildCsvContent() !== lastSavedCsvContent;
}}

function setStatusMessage(msg, color = "#65676b") {{
  const el = document.getElementById("saveStatus");
  el.textContent = msg;
  el.style.color = color;
}}

function syncDirtyState() {{
  if (isSaving) return;
  if (hasChangesToSave()) {{
    setStatusMessage("Alterações salvas no navegador (pendente exportar CSV)", "#b45309");
  }} else if (lastSavedCsvContent !== null) {{
    setStatusMessage("Tudo exportado", "#155724");
  }} else {{
    setStatusMessage("Pronto", "#65676b");
  }}
}}

function persistLocal() {{
  localStorage.setItem("reddit_triage_tags", JSON.stringify(tags));
  localStorage.setItem("reddit_triage_notes", JSON.stringify(notes));
  syncDirtyState();
}}

function clearLocalCache() {{
  if (!confirm("Isso vai apagar o cache salvo no navegador e carregar apenas o que está no CSV embutido. Continuar?")) return;
  localStorage.removeItem("reddit_triage_tags");
  localStorage.removeItem("reddit_triage_notes");
  localStorage.removeItem("reddit_triage_last_saved_csv");
  location.reload();
}}

function setTag(status) {{
  const p = filtered[current];
  if (!p) return;
  if (tags[p.id] === status) delete tags[p.id];
  else tags[p.id] = status;
  persistLocal();
  render();
}}

function setNote(postId, value) {{
  if (value.trim()) notes[postId] = value;
  else delete notes[postId];
  persistLocal();
}}

function updateCounters(text) {{
  document.getElementById("counterDesktop").textContent = text;
  document.getElementById("counterMobile").textContent = text;
}}

function render() {{
  const card = document.getElementById("card");
  if (!filtered.length) {{
    updateCounters("0 / 0");
    card.innerHTML = "<p>Nenhum post corresponde aos filtros ativos.</p>";
    return;
  }}
  const p = filtered[current];
  updateCounters(`${{current + 1}} / ${{filtered.length}}`);
  const st = tags[p.id] || "";
  const noteVal = notes[p.id] || "";

  let commentsHtml = "";
  if (p.comments && p.comments.length) {{
    commentsHtml = `<div class="comments"><h4>Comentários (${{p.comments.length}})</h4>` +
      p.comments.map(c => `<div class="comment" style="margin-left:${{Math.min(c.depth || 0, 4) * 12}}px"><b>Score: ${{c.score}}</b><br>${{escapeHtml(c.body)}}</div>`).join("") +
      `</div>`;
  }}

  card.innerHTML = `
    <div class="meta">
      <span class="badge">r/${{escapeHtml(p.subreddit)}}</span>
      <span>#${{p.idx}} (${{escapeHtml(p.id)}})</span>
      <span>${{escapeHtml(p.date)}}</span>
      <span>Score: ${{p.score}}</span>
      ${{p.url ? `<a href="${{escapeHtml(p.url)}}" target="_blank">Reddit ↗</a>` : ""}}
    </div>
    <h2>${{highlightText(p.title)}}</h2>
    <div class="body-text">${{highlightText(p.selftext)}}</div>
    <div class="tag-bar">
      <button class="tag-btn ${{st === 'valido' ? 'active-valid' : ''}}" onclick="setTag('valido')">✓ Válido</button>
      <button class="tag-btn ${{st === 'ruido' ? 'active-noise' : ''}}" onclick="setTag('ruido')">✕ Ruído</button>
      <button class="tag-btn ${{st === 'revisar' ? 'active-later' : ''}}" onclick="setTag('revisar')">? Revisar</button>
    </div>
    <div class="note-box">
      <label for="commentInput">Anotação temática / triagem:</label>
      <textarea id="commentInput" placeholder="Observações, códigos, justificativa..." oninput="setNote('${{escapeHtml(p.id)}}', this.value)">${{escapeHtml(noteVal)}}</textarea>
    </div>
    ${{commentsHtml}}
  `;
}}

function downloadCsvFallback(csvContent) {{
  const blob = new Blob(["\\uFEFF" + csvContent], {{ type: "text/csv;charset=utf-8;" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "triagem_" + DEFAULT_CSV_NAME;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);

  lastSavedCsvContent = csvContent;
  localStorage.setItem("reddit_triage_last_saved_csv", lastSavedCsvContent);
  const now = new Date().toLocaleTimeString("pt-BR", {{ hour: "2-digit", minute: "2-digit" }});
  setStatusMessage(`CSV baixado às ${{now}} (triagem_${{DEFAULT_CSV_NAME}})`, "#155724");
}}

async function chooseCsvFile() {{
  if (!SUPPORTS_FS_API) return false;
  try {{
    csvFileHandle = await window.showSaveFilePicker({{
      suggestedName: DEFAULT_CSV_NAME,
      types: [{{ description: "Arquivo CSV", accept: {{ "text/csv": [".csv"] }} }}]
    }});
    setStatusMessage(`Vinculado: ${{csvFileHandle.name}}`, "#155724");
    return true;
  }} catch (err) {{
    if (err.name !== "AbortError") setStatusMessage(`Erro: ${{err.message}}`, "#a71d2a");
    return false;
  }}
}}

async function ensureWritePermission(handle, interactive) {{
  if (!handle || !handle.queryPermission) return false;
  const opts = {{ mode: "readwrite" }};
  if ((await handle.queryPermission(opts)) === "granted") return true;
  if (!interactive || !handle.requestPermission) return false;
  return (await handle.requestPermission(opts)) === "granted";
}}

async function saveCsv({{ manual = true }} = {{}}) {{
  if (isSaving) return;
  const csvContent = buildCsvContent();

  if (!SUPPORTS_FS_API) {{
    if (manual) downloadCsvFallback(csvContent);
    return;
  }}

  if (csvContent === lastSavedCsvContent) {{
    if (manual) setStatusMessage("Sem alterações novas para salvar", "#65676b");
    return;
  }}

  if (!csvFileHandle) {{
    if (!manual) return;
    const picked = await chooseCsvFile();
    if (!picked || !csvFileHandle) return;
  }}

  isSaving = true;
  try {{
    const hasPerm = await ensureWritePermission(csvFileHandle, manual);
    if (!hasPerm) {{
      if (manual) setStatusMessage("Permissão negada", "#a71d2a");
      return;
    }}
    const writable = await csvFileHandle.createWritable();
    await writable.write("\\uFEFF" + csvContent);
    await writable.close();

    lastSavedCsvContent = csvContent;
    localStorage.setItem("reddit_triage_last_saved_csv", lastSavedCsvContent);
    const now = new Date().toLocaleTimeString("pt-BR", {{ hour: "2-digit", minute: "2-digit", second: "2-digit" }});
    setStatusMessage(`${{manual ? "Salvo" : "Auto-salvo"}} às ${{now}}`, "#155724");
  }} catch (err) {{
    csvFileHandle = null;
    if (manual) downloadCsvFallback(csvContent);
  }} finally {{
    isSaving = false;
  }}
}}

function importCsvFile(event) {{
  const file = event.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = function(e) {{
    const text = e.target.result.replace(/^\\uFEFF/, "");
    const rows = parseCsv(text);
    if (rows.length < 2) return;
    const header = rows[0].map(h => h.trim());
    const idIdx = header.indexOf("id");
    const stIdx = header.indexOf("status");
    const comIdx = header.indexOf("comentario");
    if (idIdx === -1) {{
      alert("CSV inválido: coluna 'id' não encontrada.");
      return;
    }}
    let count = 0;
    let conflicts = 0;
    for (let i = 1; i < rows.length; i++) {{
      const r = rows[i];
      const id = (r[idIdx] || "").trim();
      if (!id) continue;

      const incomingSt = stIdx !== -1 ? (r[stIdx] || "").trim().toLowerCase() : "";
      const incomingNote = comIdx !== -1 ? (r[comIdx] || "").trim() : "";

      if (incomingSt) {{
        if (!tags[id]) {{
          tags[id] = incomingSt;
        }} else if (tags[id] !== incomingSt) {{
          const prevSt = tags[id];
          tags[id] = "revisar";
          conflicts++;
          const tagWarn = `[DIVERGÊNCIA: ${{prevSt}} vs ${{incomingSt}}]`;
          if (!(notes[id] || "").includes(tagWarn)) {{
            notes[id] = `${{tagWarn}} ${{notes[id] || ""}}`.trim();
          }}
        }}
        count++;
      }}

      if (incomingNote && !(notes[id] || "").includes(incomingNote)) {{
        notes[id] = notes[id] ? `${{notes[id]}} || ${{incomingNote}}` : incomingNote;
      }}
    }}
    persistLocal();
    applyFilter();
    setStatusMessage(`Importados ${{count}} registros (${{conflicts}} divergências marcadas como revisar)`, "#155724");
  }};
  reader.readAsText(file, "UTF-8");
  event.target.value = "";
}}

function parseCsv(text) {{
  const rows = []; let row = []; let cur = ""; let inQuotes = false;
  for (let i = 0; i < text.length; i++) {{
    const ch = text[i];
    if (inQuotes) {{
      if (ch === '"' && text[i+1] === '"') {{ cur += '"'; i++; }}
      else if (ch === '"') {{ inQuotes = false; }}
      else {{ cur += ch; }}
    }} else {{
      if (ch === '"') inQuotes = true;
      else if (ch === ',') {{ row.push(cur); cur = ""; }}
      else if (ch === '\\n' || (ch === '\\r' && text[i+1] === '\\n')) {{
        if (ch === '\\r') i++;
        row.push(cur); rows.push(row); row = []; cur = "";
      }} else {{ cur += ch; }}
    }}
  }}
  if (cur || row.length) {{ row.push(cur); rows.push(row); }}
  return rows;
}}

setInterval(() => {{
  const autoEnabled = document.getElementById("autoSaveToggle")?.checked;
  if (SUPPORTS_FS_API && autoEnabled && csvFileHandle && hasChangesToSave()) {{
    saveCsv({{ manual: false }});
  }}
}}, AUTO_SAVE_INTERVAL_MS);

function escapeHtml(str) {{
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}}

function prev() {{ if (current > 0) {{ current--; render(); window.scrollTo(0,0); }} }}
function next() {{ if (current < filtered.length - 1) {{ current++; render(); window.scrollTo(0,0); }} }}
function jumpTo(n) {{
  const idx = parseInt(n, 10) - 1;
  if (idx >= 0 && idx < filtered.length) {{ current = idx; render(); window.scrollTo(0,0); }}
}}
function promptJump() {{
  const val = prompt(`Ir para qual post? (1 a ${{filtered.length}})`, current + 1);
  if (val) jumpTo(val);
}}

let touchStartX = 0;
let touchStartY = 0;
document.addEventListener("touchstart", e => {{
  touchStartX = e.changedTouches[0].screenX;
  touchStartY = e.changedTouches[0].screenY;
}}, {{ passive: true }});

document.addEventListener("touchend", e => {{
  if (["TEXTAREA", "INPUT", "SELECT"].includes(e.target.tagName)) return;
  const dx = e.changedTouches[0].screenX - touchStartX;
  const dy = e.changedTouches[0].screenY - touchStartY;
  if (Math.abs(dx) > 75 && Math.abs(dx) > Math.abs(dy) * 1.8) {{
    if (dx < 0) next();
    else prev();
  }}
}}, {{ passive: true }});

document.addEventListener("keydown", e => {{
  const tag = e.target.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA") return;
  if (e.key === "ArrowLeft") prev();
  else if (e.key === "ArrowRight") next();
  else if (e.key === "1") setTag("valido");
  else if (e.key === "2") setTag("ruido");
  else if (e.key === "3") setTag("revisar");
}});

applyFilter();
syncDirtyState();
</script>
</body>
</html>
"""

with open("visualizador.html", "w", encoding="utf-8") as f:
    f.write(html_template)

print(
    f"Visualizador gerado com {len(records)} posts a partir de '{CSV_PATH}'."
    " Clique em '⚙ Filtros Regex' no topo para editar regras positivas e negativas em tempo real."
)
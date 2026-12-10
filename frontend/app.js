/* ArchPilot Frontend SPA Logic (Zero-Build, Offline-Resilient SVG Charts & Diagrams) */

const state = {
  presets: [],
  currentPresetAnalysis: "course_selection",
  currentPresetDecision: "course_selection",
  lastMermaid: "",
  lastAdr: "",
  lastEval: null,
  kbCategory: "全部",
  historyFilter: "all",
  pendingRestore: {
    decision: null,
    evaluation: null,
  },
  llmConfig: {
    use_demo: true,
    api_key: "",
    base_url: "https://api.deepseek.com/v1",
    model: "deepseek-chat",
  },
};

const TAB_META = {
  analysis: {
    title: "架构诊断分析",
    subtitle: "基于本地架构知识库 RAG 与 ISO/IEC 25010 质量属性模型，自动生成架构视图、量化评分与反模式诊断",
  },
  decision: {
    title: "架构决策 (ATAM & ADR)",
    subtitle: "首席架构师 / 性能高可用专家 / 成本交付评审官协同权衡，动态计算候选方案适配度并一键导出标准 ADR",
  },
  evaluation: {
    title: "效果对比实验 (Baseline vs ArchPilot)",
    subtitle: "定量对比通用大模型直接问答与 ArchPilot 架构工作流的输出质量与效率增益，可直接用于课程展示与报告",
  },
  knowledge: {
    title: "本地软件体系结构知识库 (RAG)",
    subtitle: "内置经典架构风格、质量属性战术、架构反模式与 ATAM/ADR 方法论卡片，实时支撑检索增强推理",
  },
};

const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.add("hidden"), 2400);
}

function escapeHtml(str = "") {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/* ---------------- Settings & LLM Runtime Config ---------------- */
function loadSavedSettings(healthData) {
  try {
    const saved = JSON.parse(localStorage.getItem("archpilot_llm_cfg") || "null");
    if (saved) {
      state.llmConfig = { ...state.llmConfig, ...saved };
    } else if (healthData) {
      state.llmConfig.base_url = healthData.default_base_url || state.llmConfig.base_url;
      state.llmConfig.model = healthData.default_model || state.llmConfig.model;
      state.llmConfig.use_demo = !healthData.has_server_api_key;
    }
  } catch (_) {
    // ignore storage errors
  }
  updateModeBadge();
}

function updateModeBadge() {
  const badge = $("mode-badge");
  const isOnline = !state.llmConfig.use_demo && (Boolean(state.llmConfig.api_key) || window.__hasServerKey);
  if (isOnline) {
    badge.textContent = `在线大模型：${state.llmConfig.model || "已配置"}`;
    badge.className = "mode-badge mode-llm";
  } else {
    badge.textContent = "离线演练模式（防断网）";
    badge.className = "mode-badge mode-demo";
  }
}

function getRequestLlmConfig() {
  return {
    use_demo: Boolean(state.llmConfig.use_demo),
    api_key: state.llmConfig.api_key || null,
    base_url: state.llmConfig.base_url || null,
    model: state.llmConfig.model || null,
  };
}

/* ---------------- Mermaid + Offline SVG Flowchart Fallback ---------------- */
let mermaidSeq = 0;

function renderOfflineFlowchartSvg(mermaidCode) {
  // Parse simple `A["Label"] --> B["Label"]` edges for guaranteed offline rendering
  const lines = (mermaidCode || "").split("\n").map((l) => l.trim()).filter(Boolean);
  const nodes = new Map();
  const edges = [];

  const nodeRegex = /([A-Za-z0-9_]+)\s*(?:\[\("([^"]+)"\)\]|\["([^"]+)"\]|\("([^"]+)"\)|\[([^\]]+)\])/g;
  for (const line of lines) {
    if (line.startsWith("flowchart") || line.startsWith("graph") || line.startsWith("subgraph") || line === "end") {
      continue;
    }
    let m;
    while ((m = nodeRegex.exec(line)) !== null) {
      const id = m[1];
      const label = m[2] || m[3] || m[4] || m[5] || id;
      if (!nodes.has(id)) nodes.set(id, label);
    }
    const arrowMatch = line.match(/([A-Za-z0-9_]+).*?(?:-->|-.->).*?([A-Za-z0-9_]+)/);
    if (arrowMatch) {
      const from = arrowMatch[1];
      const to = arrowMatch[2];
      if (!nodes.has(from)) nodes.set(from, from);
      if (!nodes.has(to)) nodes.set(to, to);
      edges.push([from, to]);
    }
  }

  const nodeArr = Array.from(nodes.entries());
  if (nodeArr.length === 0) {
    return `<pre class="code-block">${escapeHtml(mermaidCode)}</pre>`;
  }

  const cols = Math.min(3, nodeArr.length);
  const boxW = 190;
  const boxH = 44;
  const gapX = 36;
  const gapY = 34;
  const rows = Math.ceil(nodeArr.length / cols);
  const svgW = cols * boxW + (cols + 1) * gapX;
  const svgH = rows * boxH + (rows + 1) * gapY;

  const pos = new Map();
  nodeArr.forEach(([id], idx) => {
    const r = Math.floor(idx / cols);
    const c = idx % cols;
    const x = gapX + c * (boxW + gapX);
    const y = gapY + r * (boxH + gapY);
    pos.set(id, { x, y, cx: x + boxW / 2, cy: y + boxH / 2 });
  });

  const edgeSvg = edges
    .map(([from, to]) => {
      const a = pos.get(from);
      const b = pos.get(to);
      if (!a || !b) return "";
      return `<line x1="${a.cx}" y1="${a.cy}" x2="${b.cx}" y2="${b.cy}" stroke="#6366f1" stroke-width="2" marker-end="url(#arrow-ap)" />`;
    })
    .join("");

  const nodeSvg = nodeArr
    .map(([id, label], idx) => {
      const p = pos.get(id);
      const fill = idx === 0 ? "#eef2ff" : "#ffffff";
      const stroke = idx === 0 ? "#4f46e5" : "#94a3b8";
      const shortLabel = label.length > 16 ? label.slice(0, 15) + "…" : label;
      return `
        <g>
          <rect x="${p.x}" y="${p.y}" width="${boxW}" height="${boxH}" rx="8" fill="${fill}" stroke="${stroke}" stroke-width="1.6"/>
          <text x="${p.cx}" y="${p.cy + 5}" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">${escapeHtml(shortLabel)}</text>
        </g>`;
    })
    .join("");

  return `
    <svg viewBox="0 0 ${svgW} ${svgH}" width="${svgW}" height="${svgH}" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="arrow-ap" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 0 L 10 5 L 0 10 z" fill="#6366f1"/>
        </marker>
      </defs>
      ${edgeSvg}
      ${nodeSvg}
    </svg>`;
}

async function renderMermaidDiagram(container, code) {
  if (!code) {
    container.innerHTML = "<span class='card-hint'>暂无架构图</span>";
    return;
  }
  if (window.mermaid) {
    try {
      if (!window.__mermaidInit) {
        window.mermaid.initialize({
          startOnLoad: false,
          theme: "base",
          themeVariables: {
            primaryColor: "#eef2ff",
            primaryTextColor: "#1e1b4b",
            primaryBorderColor: "#6366f1",
            lineColor: "#64748b",
            secondaryColor: "#f8fafc",
            tertiaryColor: "#ffffff",
            fontFamily: "PingFang SC, Microsoft YaHei, sans-serif",
          },
        });
        window.__mermaidInit = true;
      }
      mermaidSeq += 1;
      const { svg } = await window.mermaid.render(`mmd_${mermaidSeq}`, code);
      container.innerHTML = svg;
      return;
    } catch (err) {
      console.warn("Mermaid render failed, using fallback SVG:", err);
    }
  }
  container.innerHTML = renderOfflineFlowchartSvg(code);
}

/* ---------------- Built-in Pure SVG Radar Chart ---------------- */
function renderRadarChart(container, scores) {
  if (!scores || scores.length < 3) {
    container.innerHTML = "";
    return;
  }
  const size = 280;
  const cx = size / 2;
  const cy = size / 2 + 6;
  const r = 92;
  const n = scores.length;

  const pt = (i, radius) => {
    const angle = (Math.PI * 2 * i) / n - Math.PI / 2;
    return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
  };

  let rings = "";
  [20, 40, 60, 80, 100].forEach((lv) => {
    const pts = Array.from({ length: n }, (_, i) => pt(i, (r * lv) / 100).join(",")).join(" ");
    rings += `<polygon points="${pts}" fill="none" stroke="#e2e8f0" stroke-width="1"/>`;
  });

  let axes = "";
  let labels = "";
  scores.forEach((item, i) => {
    const [x, y] = pt(i, r);
    const [lx, ly] = pt(i, r + 24);
    axes += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#cbd5e1" stroke-width="1"/>`;
    labels += `<text x="${lx}" y="${ly + 4}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">${escapeHtml(item.attribute)} (${item.score})</text>`;
  });

  const dataPts = scores
    .map((item, i) => pt(i, (r * Math.max(5, Math.min(100, item.score))) / 100).join(","))
    .join(" ");

  const dots = scores
    .map((item, i) => {
      const [x, y] = pt(i, (r * Math.max(5, Math.min(100, item.score))) / 100);
      return `<circle cx="${x}" cy="${y}" r="4.5" fill="#4f46e5" stroke="#fff" stroke-width="1.5"/>`;
    })
    .join("");

  container.innerHTML = `
    <svg viewBox="0 0 ${size + 70} ${size + 10}" width="340" height="280" xmlns="http://www.w3.org/2000/svg">
      <g transform="translate(35, 0)">
        ${rings}
        ${axes}
        <polygon points="${dataPts}" fill="rgba(79, 70, 229, 0.22)" stroke="#4f46e5" stroke-width="2.4"/>
        ${dots}
        ${labels}
      </g>
    </svg>`;
}

/* ---------------- Built-in Pure SVG Grouped Bar Chart ---------------- */
function renderGroupedBarChart(container, metrics) {
  if (!metrics || !metrics.length) return;
  const w = 520;
  const h = 270;
  const padL = 42;
  const padR = 16;
  const padT = 32;
  const padB = 58;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const groupW = plotW / metrics.length;
  const barW = Math.min(34, groupW * 0.28);

  let grid = "";
  [0, 25, 50, 75, 100].forEach((val) => {
    const y = padT + plotH - (val / 100) * plotH;
    grid += `
      <line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3,3"/>
      <text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748b">${val}</text>`;
  });

  const bars = metrics
    .map((m, i) => {
      const gx = padL + i * groupW + groupW / 2;
      const hBase = (m.baseline_score / 100) * plotH;
      const hArch = (m.archpilot_score / 100) * plotH;
      const yBase = padT + plotH - hBase;
      const yArch = padT + plotH - hArch;
      const shortName = m.metric.length > 9 ? m.metric.slice(0, 9) + "…" : m.metric;
      return `
        <rect x="${gx - barW - 3}" y="${yBase}" width="${barW}" height="${hBase}" rx="4" fill="#94a3b8"/>
        <text x="${gx - barW / 2 - 3}" y="${yBase - 5}" text-anchor="middle" font-size="11" font-weight="700" fill="#475569">${m.baseline_score}</text>
        <rect x="${gx + 3}" y="${yArch}" width="${barW}" height="${hArch}" rx="4" fill="#4f46e5"/>
        <text x="${gx + barW / 2 + 3}" y="${yArch - 5}" text-anchor="middle" font-size="11" font-weight="700" fill="#4f46e5">${m.archpilot_score}</text>
        <text x="${gx}" y="${padT + plotH + 20}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#334155">${escapeHtml(shortName)}</text>
        <text x="${gx}" y="${padT + plotH + 36}" text-anchor="middle" font-size="11" font-weight="700" fill="#059669">+${m.gain} 分</text>`;
    })
    .join("");

  container.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" width="100%" height="270" xmlns="http://www.w3.org/2000/svg">
      <g>
        <rect x="${w - 235}" y="6" width="12" height="12" rx="2" fill="#94a3b8"/>
        <text x="${w - 218}" y="16" font-size="11.5" fill="#475569">Baseline 通用直出</text>
        <rect x="${w - 110}" y="6" width="12" height="12" rx="2" fill="#4f46e5"/>
        <text x="${w - 93}" y="16" font-size="11.5" font-weight="600" fill="#312e81">ArchPilot</text>
      </g>
      ${grid}
      ${bars}
    </svg>`;
}

/* ---------------- Lightweight Full-Featured Markdown Renderer (GFM Tables, H1-H4, Lists, Code) ---------------- */
function renderMarkdown(md = "") {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  let html = "";
  let inUl = false;
  let inOl = false;
  let inCode = false;
  let codeBuf = [];

  const inlineFmt = (txt) =>
    escapeHtml(txt)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*]+)\*(?!\*)/g, "$1<em>$2</em>")
      .replace(/\$\\to\$/g, "→");

  const closeLists = () => {
    if (inUl) { html += "</ul>"; inUl = false; }
    if (inOl) { html += "</ol>"; inOl = false; }
  };

  const isTableRow = (s) => /^\|.*\|$/.test(s) || (s.includes("|") && s.split("|").length >= 3);
  const isTableSep = (s) => /^\|?[\s:-]+\|[\s|:-]+$/.test(s);
  const parseCells = (s) =>
    s
      .replace(/^\|/, "")
      .replace(/\|$/, "")
      .split("|")
      .map((c) => c.trim());

  for (let i = 0; i < lines.length; i += 1) {
    const raw = lines[i];
    const line = raw.trim();

    // Fenced code blocks
    if (line.startsWith("```")) {
      closeLists();
      if (!inCode) {
        inCode = true;
        codeBuf = [];
      } else {
        inCode = false;
        html += `<pre class="md-code"><code>${escapeHtml(codeBuf.join("\n"))}</code></pre>`;
      }
      continue;
    }
    if (inCode) {
      codeBuf.push(raw);
      continue;
    }

    if (!line) {
      closeLists();
      continue;
    }

    // GFM Table block (header row + separator row + body rows)
    if (isTableRow(line) && i + 1 < lines.length && isTableSep(lines[i + 1].trim())) {
      closeLists();
      const headers = parseCells(line);
      i += 1; // skip separator row
      const bodyRows = [];
      while (i + 1 < lines.length && lines[i + 1].trim() && isTableRow(lines[i + 1].trim())) {
        i += 1;
        bodyRows.push(parseCells(lines[i].trim()));
      }
      html += `<div class="table-wrap"><table class="data-table md-table"><thead><tr>${headers
        .map((h) => `<th>${inlineFmt(h)}</th>`)
        .join("")}</tr></thead><tbody>${bodyRows
        .map(
          (row) =>
            `<tr>${headers
              .map((_, idx) => `<td>${inlineFmt(row[idx] ?? "")}</td>`)
              .join("")}</tr>`
        )
        .join("")}</tbody></table></div>`;
      continue;
    }

    if (line.startsWith("#### ")) {
      closeLists();
      html += `<h4>${inlineFmt(line.slice(5))}</h4>`;
    } else if (line.startsWith("### ")) {
      closeLists();
      html += `<h3>${inlineFmt(line.slice(4))}</h3>`;
    } else if (line.startsWith("## ")) {
      closeLists();
      html += `<h2>${inlineFmt(line.slice(3))}</h2>`;
    } else if (line.startsWith("# ")) {
      closeLists();
      html += `<h1>${inlineFmt(line.slice(2))}</h1>`;
    } else if (/^[-*_]{3,}$/.test(line)) {
      closeLists();
      html += `<hr class="md-hr"/>`;
    } else if (line.startsWith("> ")) {
      closeLists();
      html += `<blockquote>${inlineFmt(line.slice(2))}</blockquote>`;
    } else if (line.startsWith("- ") || line.startsWith("* ")) {
      if (inOl) { html += "</ol>"; inOl = false; }
      if (!inUl) { html += "<ul>"; inUl = true; }
      html += `<li>${inlineFmt(line.slice(2))}</li>`;
    } else if (/^\d+\.\s+/.test(line)) {
      if (inUl) { html += "</ul>"; inUl = false; }
      if (!inOl) { html += "<ol>"; inOl = true; }
      html += `<li>${inlineFmt(line.replace(/^\d+\.\s+/, ""))}</li>`;
    } else {
      closeLists();
      html += `<p>${inlineFmt(line)}</p>`;
    }
  }
  if (inCode) {
    html += `<pre class="md-code"><code>${escapeHtml(codeBuf.join("\n"))}</code></pre>`;
  }
  closeLists();
  return html;
}

/* ---------------- API Helpers ---------------- */
async function postJson(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    const msg = typeof data.detail === "string" ? data.detail : (data.error || `请求失败 (${res.status})`);
    throw new Error(msg);
  }
  return data;
}

/* ---------------- Tab 1: Analysis ---------------- */
function applyAnalysisPreset(caseObj) {
  state.currentPresetAnalysis = caseObj.id;
  $("an-project-name").value = caseObj.title;
  $("an-input-type").value = caseObj.input_type || "architecture_doc";
  $("an-content").value = caseObj.content;
  document.querySelectorAll("#analysis-presets .pill").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === caseObj.id);
  });
}

async function runAnalysis() {
  const btn = $("btn-run-analysis");
  const status = $("an-status");
  const content = $("an-content").value.trim();
  if (content.length < 10) {
    showToast("请输入至少 10 个字的系统需求或架构描述");
    return;
  }

  btn.disabled = true;
  let sec = 0;
  status.textContent = "正在检索本地架构知识库并生成诊断报告...（0s）";
  const timer = setInterval(() => {
    sec += 1;
    status.textContent = `正在检索本地架构知识库并生成诊断报告...（${sec}s）`;
  }, 1000);
  try {
    const data = await postJson("/api/analyze", {
      project_name: $("an-project-name").value.trim() || "未命名系统",
      input_type: $("an-input-type").value,
      content,
      preset_case_id: state.currentPresetAnalysis,
      llm_config: getRequestLlmConfig(),
    });
    await renderAnalysisResult(data);
    status.textContent = `分析完成（${data.mode === "llm" ? "实时大模型" : "离线演练"}，耗时 ${sec}s · 已自动保存）`;
    refreshHistoryCount();
  } catch (err) {
    status.textContent = "";
    showToast(err.message);
  } finally {
    clearInterval(timer);
    btn.disabled = false;
  }
}

async function renderAnalysisResult(data) {
  $("an-result").classList.remove("hidden");
  $("an-detected-style").textContent = `识别风格：${data.detected_style}`;
  $("an-model-used").textContent = data.model_used;
  $("an-summary-text").textContent = data.executive_summary;

  const avg = data.quality_scores.length
    ? Math.round(data.quality_scores.reduce((s, q) => s + q.score, 0) / data.quality_scores.length)
    : 0;
  $("an-avg-score").textContent = `${avg} / 100`;

  $("an-kb-chips").innerHTML = (data.matched_knowledge || [])
    .map((k) => `<span class="kb-chip"><strong>${escapeHtml(k.id)}</strong> ${escapeHtml(k.title)} (${Math.round(k.relevance_score * 100)}%)</span>`)
    .join("");

  state.lastMermaid = data.mermaid_diagram || "";
  $("an-mermaid-code").textContent = state.lastMermaid;
  await renderMermaidDiagram($("an-mermaid-container"), state.lastMermaid);

  renderRadarChart($("an-radar-container"), data.quality_scores || []);

  const levelBadge = (lv) => {
    if (lv === "优秀") return "tag-emerald";
    if (lv === "良好") return "tag-indigo";
    if (lv === "中等") return "tag-amber";
    return "tag-rose";
  };

  $("an-quality-list").innerHTML = (data.quality_scores || [])
    .map(
      (q) => `
      <div class="quality-item">
        <div class="quality-item-head">
          <span class="quality-item-name">${escapeHtml(q.attribute)}</span>
          <div>
            <span class="tag ${levelBadge(q.level)}">${escapeHtml(q.level)}</span>
            <strong>${q.score} 分</strong>
          </div>
        </div>
        <div class="quality-item-desc">${escapeHtml(q.analysis)}</div>
      </div>`
    )
    .join("");

  const sevTag = (s) => (s === "高" ? "tag-rose" : s === "中" ? "tag-amber" : "tag-emerald");
  $("an-risks-list").innerHTML = (data.risks || [])
    .map(
      (r) => `
      <div class="risk-card sev-${escapeHtml(r.severity)}">
        <div class="risk-head">
          <span class="risk-title">${escapeHtml(r.title)}</span>
          <div>
            <span class="tag tag-slate">${escapeHtml(r.category)}</span>
            <span class="tag ${sevTag(r.severity)}">${escapeHtml(r.severity)}风险</span>
          </div>
        </div>
        <p class="risk-desc">${escapeHtml(r.description)}</p>
        <div class="risk-mit"><strong>缓解战术：</strong>${escapeHtml(r.mitigation)}</div>
      </div>`
    )
    .join("");

  $("an-rec-list").innerHTML = (data.recommendations || [])
    .map((rec) => `<li>${escapeHtml(rec)}</li>`)
    .join("");
}

/* ---------------- Tab 2: Multi-Agent Decision ---------------- */
function applyDecisionPreset(caseObj) {
  state.currentPresetDecision = caseObj.id;
  $("dc-project-name").value = caseObj.title;
  $("dc-context").value = caseObj.content;
  $("dc-constraints").value = caseObj.constraints || "";
  if (caseObj.weights) {
    $("w-perf").value = caseObj.weights.performance;
    $("w-avail").value = caseObj.weights.availability;
    $("w-scale").value = caseObj.weights.scalability;
    $("w-sec").value = caseObj.weights.security;
    $("w-cost").value = caseObj.weights.cost_delivery;
    syncSliderValues();
  }
  document.querySelectorAll("#decision-presets .pill").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === caseObj.id);
  });
}

function syncSliderValues() {
  $("val-w-perf").textContent = $("w-perf").value;
  $("val-w-avail").textContent = $("w-avail").value;
  $("val-w-scale").textContent = $("w-scale").value;
  $("val-w-sec").textContent = $("w-sec").value;
  $("val-w-cost").textContent = $("w-cost").value;
}

async function runDecision() {
  const btn = $("btn-run-decision");
  const status = $("dc-status");
  const context = $("dc-context").value.trim();
  if (context.length < 10) {
    showToast("请输入业务背景描述");
    return;
  }

  btn.disabled = true;
  let sec = 0;
  status.textContent = "三位架构专家智能体正在开展 ATAM 权衡评审并撰写 ADR...（0s）";
  const timer = setInterval(() => {
    sec += 1;
    status.textContent = `三位架构专家智能体正在开展 ATAM 权衡评审并撰写 ADR...（${sec}s）`;
  }, 1000);
  try {
    const data = await postJson("/api/decide", {
      project_name: $("dc-project-name").value.trim() || "未命名系统",
      business_context: context,
      constraints: $("dc-constraints").value.trim(),
      weights: {
        performance: Number($("w-perf").value),
        availability: Number($("w-avail").value),
        scalability: Number($("w-scale").value),
        security: Number($("w-sec").value),
        cost_delivery: Number($("w-cost").value),
      },
      preset_case_id: state.currentPresetDecision,
      llm_config: getRequestLlmConfig(),
    });
    await renderDecisionResult(data);
    state.pendingRestore.decision = null;
    status.textContent = `决策完成（${data.mode === "llm" ? "实时大模型" : "离线动态加权"}，耗时 ${sec}s · 已自动保存）`;
    refreshHistoryCount();
  } catch (err) {
    status.textContent = "";
    showToast(err.message);
  } finally {
    clearInterval(timer);
    btn.disabled = false;
  }
}

async function renderDecisionResult(data) {
  $("dc-result").classList.remove("hidden");
  $("dc-recommended-title").textContent = data.recommended_option;
  $("dc-summary-text").textContent = data.decision_summary;

  $("dc-kb-chips").innerHTML = (data.matched_knowledge || [])
    .map((k) => `<span class="kb-chip"><strong>${escapeHtml(k.id)}</strong> ${escapeHtml(k.title)}</span>`)
    .join("");

  $("dc-agents-grid").innerHTML = (data.agent_opinions || [])
    .map(
      (ag) => `
      <div class="agent-card">
        <div class="agent-header">
          <span class="agent-role">${escapeHtml(ag.role)}</span>
          <span class="tag tag-indigo">${escapeHtml(ag.badge)}</span>
        </div>
        <div class="agent-stance">“${escapeHtml(ag.stance)}”</div>
        <ul class="agent-list">
          ${(ag.key_points || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("")}
        </ul>
        <div class="agent-concern"><strong>核心顾虑：</strong>${escapeHtml((ag.concerns || []).join("；"))}</div>
      </div>`
    )
    .join("");

  const candContainer = $("dc-candidates-grid");
  candContainer.innerHTML = (data.candidates || [])
    .map((c, idx) => {
      const isWinner = c.name === data.recommended_option;
      return `
      <div class="cand-card ${isWinner ? "is-winner" : ""}">
        <div class="cand-top">
          <div>
            ${isWinner ? '<span class="tag tag-indigo" style="margin-bottom:4px;">★ 推荐方案</span>' : ""}
            <div class="cand-name">${escapeHtml(c.name)}</div>
            <div class="card-hint">${escapeHtml(c.style)} · 成本:${escapeHtml(c.estimated_cost)} · 复杂度:${escapeHtml(c.complexity)}</div>
          </div>
          <div class="cand-score">${c.fit_score}分</div>
        </div>
        <p class="cand-overview">${escapeHtml(c.overview)}</p>
        <div id="cand-mmd-${idx}" class="cand-diagram"></div>
        <div class="cand-lists">
          <div>
            <strong style="color:#059669;">优点：</strong>
            <ul>${(c.pros || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("")}</ul>
          </div>
          <div>
            <strong style="color:#dc2626;">代价/不足：</strong>
            <ul>${(c.cons || []).map((p) => `<li>${escapeHtml(p)}</li>`).join("")}</ul>
          </div>
        </div>
      </div>`;
    })
    .join("");

  for (let i = 0; i < (data.candidates || []).length; i += 1) {
    const box = $(`cand-mmd-${i}`);
    if (box) await renderMermaidDiagram(box, data.candidates[i].mermaid_diagram);
  }

  // ATAM Matrix
  const candNames = (data.candidates || []).map((c) => c.name);
  const scoreClass = (v) => (v >= 85 ? "score-hi" : v >= 65 ? "score-mid" : "score-lo");
  const headCols = candNames.map((n) => `<th>${escapeHtml(n.split("：")[0])}</th>`).join("");
  const rowsHtml = (data.atam_tradeoff_matrix || [])
    .map((row) => {
      const cells = candNames
        .map((name) => {
          const val = row.option_scores?.[name] ?? "-";
          return `<td><span class="score-pill ${typeof val === "number" ? scoreClass(val) : ""}">${val}</span></td>`;
        })
        .join("");
      return `
        <tr>
          <td><strong>${escapeHtml(row.quality_attribute)}</strong></td>
          ${cells}
          <td>${escapeHtml(row.sensitivity_point)}</td>
          <td>${escapeHtml(row.tradeoff_note)}</td>
        </tr>`;
    })
    .join("");

  $("dc-atam-table").innerHTML = `
    <thead>
      <tr>
        <th style="width:130px;">质量属性</th>
        ${headCols}
        <th>ATAM 敏感点 (Sensitivity Point)</th>
        <th>ATAM 权衡点 (Tradeoff Point)</th>
      </tr>
    </thead>
    <tbody>${rowsHtml}</tbody>`;

  state.lastAdr = data.adr_markdown || "";
  $("dc-adr-preview").innerHTML = renderMarkdown(state.lastAdr);
}

/* ---------------- Tab 3: Evaluation ---------------- */
async function runEvaluation() {
  const btn = $("btn-run-eval");
  const status = $("ev-status");
  btn.disabled = true;
  let sec = 0;
  status.textContent = "正在运行 Baseline vs ArchPilot 对比评测...（0s）";
  const timer = setInterval(() => {
    sec += 1;
    status.textContent = `正在运行 Baseline vs ArchPilot 对比评测...（${sec}s）`;
  }, 1000);
  try {
    const data = await postJson("/api/evaluate", {
      case_id: $("ev-case-select").value,
      llm_config: getRequestLlmConfig(),
    });
    state.lastEval = data;
    state.pendingRestore.evaluation = null;
    renderEvaluationResult(data);
    status.textContent = `对比评测完成（${data.mode === "llm" ? "真实模型实时对比" : "内置基准实验数据"}，耗时 ${sec}s · 已自动保存）`;
    refreshHistoryCount();
  } catch (err) {
    status.textContent = "";
    showToast(err.message);
  } finally {
    clearInterval(timer);
    btn.disabled = false;
  }
}

function renderEvaluationResult(data) {
  $("ev-result").classList.remove("hidden");
  $("btn-export-eval-csv").classList.remove("hidden");

  $("ev-base-avg").textContent = data.overall_baseline.toFixed(1);
  $("ev-arch-avg").textContent = data.overall_archpilot.toFixed(1);
  const diff = (data.overall_archpilot - data.overall_baseline).toFixed(1);
  $("ev-gain-avg").textContent = `+${diff} 分`;

  renderGroupedBarChart($("ev-bar-chart"), data.metrics || []);

  $("ev-time-list").innerHTML = Object.entries(data.time_comparison || {})
    .map(([k, v]) => `<div class="time-item"><span>${escapeHtml(k)}</span><strong>${escapeHtml(v)}</strong></div>`)
    .join("");
  $("ev-conclusion-text").textContent = data.conclusion;

  $("ev-metrics-table").innerHTML = `
    <thead>
      <tr>
        <th>评估维度</th>
        <th>Baseline 得分</th>
        <th>ArchPilot 得分</th>
        <th>提升幅度</th>
        <th>评审分析</th>
      </tr>
    </thead>
    <tbody>
      ${(data.metrics || [])
        .map(
          (m) => `
          <tr>
            <td><strong>${escapeHtml(m.metric)}</strong></td>
            <td>${m.baseline_score}</td>
            <td><strong style="color:#4f46e5;">${m.archpilot_score}</strong></td>
            <td><span class="tag tag-emerald">+${m.gain} 分</span></td>
            <td>${escapeHtml(m.comment)}</td>
          </tr>`
        )
        .join("")}
    </tbody>`;

  $("ev-base-excerpt").textContent = data.baseline_excerpt;
  $("ev-arch-excerpt").textContent = data.archpilot_excerpt;
}

function exportEvalCsv() {
  if (!state.lastEval) return;
  const rows = [
    ["评估维度", "Baseline得分", "ArchPilot得分", "提升幅度", "评语"],
    ...state.lastEval.metrics.map((m) => [m.metric, m.baseline_score, m.archpilot_score, m.gain, m.comment]),
  ];
  const csv = "\uFEFF" + rows.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `ArchPilot_Eval_${state.lastEval.case_id}.csv`;
  a.click();
  showToast("已导出对比实验 CSV 文件");
}

/* ---------------- Tab 4: Knowledge Base ---------------- */
async function loadKnowledge() {
  const q = encodeURIComponent($("kb-search").value.trim());
  const cat = encodeURIComponent(state.kbCategory);
  const res = await fetch(`/api/knowledge?category=${cat}&q=${q}`);
  const data = await res.json();
  const catBadge = (c) => {
    if (c === "架构风格") return "tag-indigo";
    if (c === "质量属性战术") return "tag-emerald";
    if (c === "架构反模式") return "tag-rose";
    return "tag-amber";
  };

  $("kb-grid").innerHTML = (data.items || [])
    .map(
      (it) => `
      <div class="kb-card">
        <div class="kb-card-meta">
          <span class="tag ${catBadge(it.category)}">${escapeHtml(it.category)}</span>
          <span class="kb-id">${escapeHtml(it.id)}</span>
        </div>
        <div class="kb-card-title">${escapeHtml(it.title)}</div>
        <div class="kb-card-text"><strong>概述：</strong>${escapeHtml(it.summary)}</div>
        <div class="kb-card-text"><strong>适用：</strong>${escapeHtml(it.when_to_use)}</div>
        <div class="kb-card-text"><strong>权衡：</strong>${escapeHtml(it.tradeoffs)}</div>
        <div class="chip-list" style="margin-top:auto;">
          ${(it.tags || []).map((t) => `<span class="kb-chip">#${escapeHtml(t)}</span>`).join("")}
        </div>
      </div>`
    )
    .join("");
}

/* ---------------- Persistence & History Drawer ---------------- */
function switchTab(tab) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tab));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tab}`));
  $("page-title").textContent = TAB_META[tab].title;
  $("page-subtitle").textContent = TAB_META[tab].subtitle;
  if (tab === "knowledge") loadKnowledge();
  if (tab === "decision" && state.pendingRestore.decision) {
    const rec = state.pendingRestore.decision;
    state.pendingRestore.decision = null;
    applyHistoryRecord(rec, false);
  }
  if (tab === "evaluation" && state.pendingRestore.evaluation) {
    const rec = state.pendingRestore.evaluation;
    state.pendingRestore.evaluation = null;
    applyHistoryRecord(rec, false);
  }
}

async function refreshHistoryCount() {
  try {
    const res = await fetch("/api/history?limit=1");
    const data = await res.json();
    $("history-count-badge").textContent = data.total ?? 0;
  } catch (_) {
    // ignore
  }
}

async function applyHistoryRecord(rec, shouldSwitchTab = true) {
  if (!rec || !rec.response) return;
  const req = rec.request || {};

  if (rec.record_type === "analysis") {
    if (shouldSwitchTab) switchTab("analysis");
    if (req.project_name) $("an-project-name").value = req.project_name;
    if (req.input_type) $("an-input-type").value = req.input_type;
    if (req.content) $("an-content").value = req.content;
    state.currentPresetAnalysis = req.preset_case_id || null;
    await renderAnalysisResult(rec.response);
    $("an-status").textContent = `已从本地数据库恢复记录（保存时间：${rec.created_at}）`;
  } else if (rec.record_type === "decision") {
    if (shouldSwitchTab) switchTab("decision");
    if (req.project_name) $("dc-project-name").value = req.project_name;
    if (req.business_context) $("dc-context").value = req.business_context;
    if (req.constraints !== undefined) $("dc-constraints").value = req.constraints;
    if (req.weights) {
      $("w-perf").value = req.weights.performance ?? 8;
      $("w-avail").value = req.weights.availability ?? 8;
      $("w-scale").value = req.weights.scalability ?? 7;
      $("w-sec").value = req.weights.security ?? 7;
      $("w-cost").value = req.weights.cost_delivery ?? 6;
      syncSliderValues();
    }
    state.currentPresetDecision = req.preset_case_id || null;
    await renderDecisionResult(rec.response);
    $("dc-status").textContent = `已从本地数据库恢复记录（保存时间：${rec.created_at}）`;
  } else if (rec.record_type === "evaluation") {
    if (shouldSwitchTab) switchTab("evaluation");
    if (req.case_id) $("ev-case-select").value = req.case_id;
    state.lastEval = rec.response;
    renderEvaluationResult(rec.response);
    $("ev-status").textContent = `已从本地数据库恢复记录（保存时间：${rec.created_at}）`;
  }
}

async function restoreLatestHistory() {
  try {
    const res = await fetch("/api/history/latest");
    const latest = await res.json();
    if (latest.analysis) {
      await applyHistoryRecord(latest.analysis, false);
    }
    if (latest.decision) {
      // Defer rendering Mermaid inside hidden tab until tab is opened
      state.pendingRestore.decision = latest.decision;
    }
    if (latest.evaluation) {
      state.pendingRestore.evaluation = latest.evaluation;
    }
  } catch (_) {
    // ignore if db empty
  }
}

async function loadHistoryDrawer() {
  const qs = state.historyFilter === "all" ? "" : `record_type=${state.historyFilter}&`;
  const res = await fetch(`/api/history?${qs}limit=50`);
  const data = await res.json();
  $("history-count-badge").textContent = data.total ?? 0;

  const list = $("history-list");
  const items = data.items || [];
  if (!items.length) {
    list.innerHTML = `<div class="history-empty">暂无持久化历史记录。<br/>运行一次架构诊断、架构决策或对比实验后将自动保存在本地 SQLite 数据库中。</div>`;
    return;
  }

  const typeMap = {
    analysis: { label: "架构诊断", cls: "tag-indigo" },
    decision: { label: "架构决策", cls: "tag-emerald" },
    evaluation: { label: "对比实验", cls: "tag-amber" },
  };

  list.innerHTML = items
    .map((it) => {
      const tm = typeMap[it.record_type] || { label: it.record_type, cls: "tag-slate" };
      const modeTag = it.mode === "llm" ? "在线模型" : "离线演练";
      return `
        <div class="history-item" data-id="${it.id}">
          <div class="history-item-top">
            <div>
              <span class="tag ${tm.cls}">${tm.label}</span>
              <span class="tag tag-slate">${modeTag}</span>
            </div>
            <button type="button" class="history-del-btn" data-del-id="${it.id}" title="删除此记录">删除</button>
          </div>
          <div class="history-item-title">${escapeHtml(it.title)}</div>
          <div class="history-item-summary">${escapeHtml(it.summary)}</div>
          <div class="history-item-meta">
            <span>${escapeHtml(it.model_used)}</span>
            <span>${escapeHtml(it.created_at)}</span>
          </div>
        </div>`;
    })
    .join("");
}

/* ---------------- Initialization ---------------- */
async function init() {
  // Sidebar Collapse Toggle (persisted in localStorage)
  const appShell = document.querySelector(".app-shell");
  if (localStorage.getItem("archpilot_sidebar_collapsed") === "true") {
    appShell.classList.add("sidebar-collapsed");
  }
  $("btn-toggle-sidebar").addEventListener("click", () => {
    const collapsed = appShell.classList.toggle("sidebar-collapsed");
    localStorage.setItem("archpilot_sidebar_collapsed", String(collapsed));
  });

  // Navigation Tabs
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // History Drawer Controls
  $("btn-open-history").addEventListener("click", async () => {
    $("history-drawer-backdrop").classList.remove("hidden");
    await loadHistoryDrawer();
  });
  $("btn-close-history").addEventListener("click", () => $("history-drawer-backdrop").classList.add("hidden"));
  $("history-drawer-backdrop").addEventListener("click", (e) => {
    if (e.target.id === "history-drawer-backdrop") $("history-drawer-backdrop").classList.add("hidden");
  });
  $("history-filter-pills").addEventListener("click", async (e) => {
    const btn = e.target.closest(".pill");
    if (!btn) return;
    state.historyFilter = btn.dataset.type;
    document.querySelectorAll("#history-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === btn));
    await loadHistoryDrawer();
  });
  $("btn-clear-history").addEventListener("click", async () => {
    const qs = state.historyFilter === "all" ? "" : `?record_type=${state.historyFilter}`;
    await fetch(`/api/history${qs}`, { method: "DELETE" });
    showToast("已清空对应历史记录");
    await loadHistoryDrawer();
  });
  $("history-list").addEventListener("click", async (e) => {
    const delBtn = e.target.closest("[data-del-id]");
    if (delBtn) {
      e.stopPropagation();
      const id = delBtn.dataset.delId;
      await fetch(`/api/history/${id}`, { method: "DELETE" });
      showToast("已删除该条历史记录");
      await loadHistoryDrawer();
      return;
    }
    const card = e.target.closest(".history-item");
    if (!card) return;
    const id = card.dataset.id;
    const res = await fetch(`/api/history/${id}`);
    if (!res.ok) {
      showToast("读取历史记录失败");
      return;
    }
    const rec = await res.json();
    $("history-drawer-backdrop").classList.add("hidden");
    await applyHistoryRecord(rec, true);
    showToast(`已恢复历史记录 #${id}`);
  });

  // Sliders
  ["w-perf", "w-avail", "w-scale", "w-sec", "w-cost"].forEach((id) => {
    $(id).addEventListener("input", syncSliderValues);
  });

  // Reset preset id when user edits text manually
  $("an-content").addEventListener("input", () => { state.currentPresetAnalysis = null; });
  $("dc-context").addEventListener("input", () => { state.currentPresetDecision = null; });

  // Actions
  $("btn-run-analysis").addEventListener("click", runAnalysis);
  $("btn-run-decision").addEventListener("click", runDecision);
  $("btn-run-eval").addEventListener("click", runEvaluation);
  $("btn-export-eval-csv").addEventListener("click", exportEvalCsv);

  $("btn-copy-mermaid").addEventListener("click", () => {
    navigator.clipboard?.writeText(state.lastMermaid);
    showToast("已复制 Mermaid 架构图代码");
  });

  $("btn-copy-adr").addEventListener("click", () => {
    navigator.clipboard?.writeText(state.lastAdr);
    showToast("已复制 ADR Markdown 内容");
  });

  $("btn-download-adr").addEventListener("click", () => {
    const blob = new Blob([state.lastAdr], { type: "text/markdown;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `ADR-${($("dc-project-name").value.trim() || "decision").replace(/\s+/g, "_")}.md`;
    a.click();
    showToast("已导出标准 ADR Markdown 文档");
  });

  // Knowledge Filters
  $("kb-filter-pills").addEventListener("click", (e) => {
    const btn = e.target.closest(".pill");
    if (!btn) return;
    state.kbCategory = btn.dataset.cat;
    document.querySelectorAll("#kb-filter-pills .pill").forEach((p) => p.classList.toggle("active", p === btn));
    loadKnowledge();
  });
  $("kb-search").addEventListener("input", loadKnowledge);

  // Settings Modal
  $("btn-open-settings").addEventListener("click", () => {
    $("cfg-demo-mode").checked = Boolean(state.llmConfig.use_demo);
    $("cfg-base-url").value = state.llmConfig.base_url || "";
    $("cfg-model").value = state.llmConfig.model || "";
    $("cfg-api-key").value = state.llmConfig.api_key || "";
    $("settings-modal").classList.remove("hidden");
  });
  $("btn-close-settings").addEventListener("click", () => $("settings-modal").classList.add("hidden"));
  $("settings-modal").addEventListener("click", (e) => {
    if (e.target.id === "settings-modal") $("settings-modal").classList.add("hidden");
  });

  document.querySelectorAll(".quick-providers .pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.dataset.provider;
      if (p === "deepseek") {
        $("cfg-base-url").value = "https://api.deepseek.com/v1";
        $("cfg-model").value = "deepseek-chat";
      } else if (p === "qwen") {
        $("cfg-base-url").value = "https://dashscope.aliyuncs.com/compatible-mode/v1";
        $("cfg-model").value = "qwen-plus";
      } else if (p === "siliconflow") {
        $("cfg-base-url").value = "https://api.siliconflow.cn/v1";
        $("cfg-model").value = "Qwen/Qwen2.5-72B-Instruct";
      }
      $("cfg-demo-mode").checked = false;
    });
  });

  $("btn-save-settings").addEventListener("click", () => {
    state.llmConfig = {
      use_demo: $("cfg-demo-mode").checked,
      base_url: $("cfg-base-url").value.trim(),
      model: $("cfg-model").value.trim(),
      api_key: $("cfg-api-key").value.trim(),
    };
    localStorage.setItem("archpilot_llm_cfg", JSON.stringify(state.llmConfig));
    updateModeBadge();
    $("settings-modal").classList.add("hidden");
    showToast("模型配置已保存");
  });

  // Load Health & Presets from Backend
  try {
    const [healthRes, presetRes] = await Promise.all([fetch("/api/health"), fetch("/api/presets")]);
    const health = await healthRes.json();
    const presetsData = await presetRes.json();

    window.__hasServerKey = Boolean(health.has_server_api_key);
    $("sidebar-kb-status").textContent = `本地知识库已加载 (${health.kb_count} 条)`;
    $("history-count-badge").textContent = health.history_count ?? 0;
    loadSavedSettings(health);

    state.presets = presetsData.cases || [];
    const renderPresetButtons = (containerId, handler) => {
      const box = $(containerId);
      box.innerHTML = state.presets
        .map((c, idx) => `<button type="button" class="pill ${idx === 0 ? "active" : ""}" data-id="${c.id}">${escapeHtml(c.title.slice(0, 8))}</button>`)
        .join("");
      box.addEventListener("click", (e) => {
        const b = e.target.closest(".pill");
        if (!b) return;
        const found = state.presets.find((c) => c.id === b.dataset.id);
        if (found) handler(found);
      });
    };

    renderPresetButtons("analysis-presets", applyAnalysisPreset);
    renderPresetButtons("decision-presets", applyDecisionPreset);

    if (state.presets.length) {
      applyAnalysisPreset(state.presets[0]);
      applyDecisionPreset(state.presets[0]);
    }
    // Auto-restore latest persisted runs from local SQLite without re-calling LLM
    await restoreLatestHistory();
  } catch (err) {
    showToast("后端服务连接失败，请确认已运行 python run.py");
  }
}

document.addEventListener("DOMContentLoaded", init);

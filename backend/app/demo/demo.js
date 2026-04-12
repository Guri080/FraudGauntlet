"use strict";

// Preset → filename slug used for MockVisionClient substring selection.
let activeScenario = "clean_pass";

const presetEls = document.querySelectorAll(".preset");
const activePresetLabel = document.getElementById("active-preset");
const activeFilenameLabel = document.getElementById("active-filename");

function setScenario(scenario) {
  activeScenario = scenario;
  presetEls.forEach((el) => {
    el.classList.toggle("active", el.dataset.scenario === scenario);
  });
  activePresetLabel.textContent = scenario;
  activeFilenameLabel.textContent = `${scenario}_front.jpg`;
}

presetEls.forEach((el) => {
  el.addEventListener("click", () => setScenario(el.dataset.scenario));
});

// ---- Submit ----
const form = document.getElementById("verify-form");
const resultSection = document.getElementById("result");
const resultBody = document.getElementById("result-body");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  resultSection.hidden = false;
  resultBody.innerHTML = '<p class="muted">Verifying…</p>';

  const fd = new FormData();
  const data = new FormData(form);

  for (const [key, value] of data.entries()) {
    if (value instanceof File) {
      if (value.size === 0) continue; // optional file left empty
      // Rename ID-front / ID-back to carry the active scenario.
      if (key === "id_front") {
        fd.append(key, new File([value], `${activeScenario}_front.jpg`, { type: value.type || "image/jpeg" }));
      } else if (key === "id_back") {
        fd.append(key, new File([value], `${activeScenario}_back.jpg`, { type: value.type || "image/jpeg" }));
      } else {
        fd.append(key, value);
      }
    } else if (value) {
      fd.append(key, value);
    }
  }

  try {
    const resp = await fetch("/api/v1/verify", { method: "POST", body: fd });
    const body = await resp.json();
    if (!resp.ok) {
      renderError(body, resp.status);
    } else {
      renderResult(body);
    }
  } catch (err) {
    renderError({ title: "Network error", detail: String(err) }, 0);
  }
});

// ---- Rendering ----
function renderResult(r) {
  const score = r.trust_score.toFixed(2);
  const scorePct = Math.round(r.trust_score * 100);
  const reasonChips = (r.reasons || [])
    .map((c) => `<span class="reason-chip">${escapeHtml(c)}</span>`)
    .join("");

  const checksHtml = [
    renderCheck("face_match", r.checks.face_match),
    renderCheck("id_verification", r.checks.id_verification),
    renderCheck("cross_doc", r.checks.cross_doc),
    renderCheck("tampering", r.checks.tampering),
    renderCheck("compliance", r.checks.compliance),
  ].join("");

  resultBody.innerHTML = `
    <div class="verdict-card">
      <div class="verdict-badge ${r.verdict}">${r.verdict}</div>
      <div class="trust-score">
        <div><strong>Trust score</strong> ${score}</div>
        <div class="bar"><div class="bar-fill" style="width:${scorePct}%"></div></div>
        <div style="font-size:0.75em;color:var(--muted);margin-top:0.25rem;">
          request_id: <code>${escapeHtml(r.request_id)}</code>
        </div>
      </div>
    </div>
    ${reasonChips ? `<div class="reasons">${reasonChips}</div>` : ""}
    ${checksHtml}
  `;
}

function renderCheck(label, check) {
  if (check === null || check === undefined) {
    return `<details class="check"><summary>${label}<span class="confidence">(not provided)</span></summary></details>`;
  }
  const conf = check.confidence != null ? check.confidence.toFixed(2) : "—";
  const flags = (check.flags || []).map(renderFlag).join("");
  const extras = renderExtras(label, check);
  return `
    <details class="check" ${check.passed === false ? "open" : ""}>
      <summary>${label} <span class="confidence">${conf} ${iconFor(check)}</span></summary>
      ${extras}
      ${flags}
    </details>
  `;
}

function renderFlag(f) {
  const rule = f.rule || {};
  const refs = (rule.refs || []).join(", ");
  return `
    <div class="flag ${f.severity}">
      <span class="sev">${f.severity}</span>
      <span class="code">${escapeHtml(f.code)}</span>
      <div class="desc">${escapeHtml(rule.description || "")}</div>
      <div class="cite">${escapeHtml(rule.authority || "—")} ${escapeHtml(rule.section || "")}${refs ? " · " + escapeHtml(refs) : ""}</div>
    </div>
  `;
}

function renderExtras(label, check) {
  const parts = [];
  if (label === "compliance" && check.days_to_expiration != null) {
    const d = check.days_to_expiration;
    const txt = d < 0 ? `expired ${Math.abs(d)} day(s) ago` : `${d} day(s) to expiration`;
    parts.push(`<div class="extras">days_to_expiration: <code>${d}</code> — ${txt}</div>`);
  }
  if (label === "cross_doc" && check.page_discrepancies && check.page_discrepancies.length) {
    const rows = check.page_discrepancies.map(
      (d) => `<li>page ${d.page} · <code>${escapeHtml(d.field)}</code>: expected <code>${escapeHtml(d.expected)}</code>, found <code>${escapeHtml(d.found)}</code></li>`
    ).join("");
    parts.push(`<div class="extras">pages_analyzed: ${check.pages_analyzed}<ul>${rows}</ul></div>`);
  }
  return parts.join("");
}

function iconFor(check) {
  if (check.passed === true) return "✓";
  const flags = check.flags || [];
  if (flags.some((f) => f.severity === "HARD_FAIL")) return "✗";
  if (flags.length) return "⚠";
  return "✓";
}

function renderError(body, status) {
  resultBody.innerHTML = `
    <div class="error-box">
      <strong>${escapeHtml(body.title || "Error")} (${status})</strong>
      <pre>${escapeHtml(JSON.stringify(body, null, 2))}</pre>
    </div>
  `;
}

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

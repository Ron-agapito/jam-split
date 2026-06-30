const STEM_ICONS = {
  drums: "🥁",
  bass: "🎸",
  other: "🎹",
  vocals: "🎤",
  guitar: "🎸",
  piano: "🎹",
};

let currentJob = null;
let stemMeta = [];
let presets = {};

const $ = (sel) => document.querySelector(sel);

const uploadSection = $("#upload-section");
const dropzone = $("#dropzone");
const fileInput = $("#file-input");
const processing = $("#processing");
const resultsSection = $("#results-section");
const errorSection = $("#error-section");

async function init() {
  const [stemsRes, presetsRes] = await Promise.all([
    fetch("/api/stems"),
    fetch("/api/presets"),
  ]);
  const stemsData = await stemsRes.json();
  presets = await presetsRes.json();
  stemMeta = stemsData.stems;
  renderPresets();
  renderExcludeControls();
}

function renderPresets() {
  const container = $("#presets");
  container.innerHTML = "";
  for (const [id, preset] of Object.entries(presets)) {
    const btn = document.createElement("button");
    btn.className = "preset-btn";
    btn.textContent = preset.label;
    btn.addEventListener("click", () => applyPreset(id, btn));
    container.appendChild(btn);
  }
}

function renderExcludeControls() {
  const container = $("#exclude-controls");
  container.innerHTML = "";
  for (const stem of stemMeta) {
    const label = document.createElement("label");
    label.className = "exclude-label";
    label.innerHTML = `
      <input type="checkbox" name="exclude" value="${stem.id}">
      Remove ${stem.label.toLowerCase()}
    `;
    container.appendChild(label);
  }
}

function setExclude(stemsToExclude) {
  document.querySelectorAll('input[name="exclude"]').forEach((cb) => {
    cb.checked = stemsToExclude.includes(cb.value);
  });
}

async function applyPreset(presetId, btn) {
  if (!currentJob) return;

  document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");

  const preset = presets[presetId];
  setExclude(preset.exclude);

  try {
    const res = await fetch(`/api/jobs/${currentJob.job_id}/preset/${presetId}`, {
      method: "POST",
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Preset mix failed");
    }
    const data = await res.json();
    showMixResult(data);
  } catch (err) {
    showError(err.message);
  }
}

function showMixResult(data) {
  const el = $("#mix-result");
  el.classList.remove("hidden");
  el.innerHTML = `
    <p>Mix includes: ${data.included_stems.join(", ")}</p>
    <audio controls src="${data.download_url}"></audio>
    <a class="btn btn-primary btn-sm" href="${data.download_url}" download style="margin-top:0.5rem;display:inline-flex">
      Download mix
    </a>
  `;
}

function showError(msg) {
  errorSection.classList.remove("hidden");
  $("#error-message").textContent = msg;
}

function resetUI() {
  errorSection.classList.add("hidden");
  resultsSection.classList.add("hidden");
  dropzone.classList.remove("hidden");
  processing.classList.add("hidden");
  $("#mix-result").classList.add("hidden");
  document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));
  setExclude([]);
}

async function uploadFile(file) {
  resetUI();
  dropzone.classList.add("hidden");
  processing.classList.remove("hidden");

  const form = new FormData();
  form.append("file", file);

  try {
    const res = await fetch("/api/separate", { method: "POST", body: form });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Upload failed");

    currentJob = data;
    showResults(data);
  } catch (err) {
    processing.classList.add("hidden");
    dropzone.classList.remove("hidden");
    showError(err.message);
  }
}

function showResults(job) {
  processing.classList.add("hidden");
  resultsSection.classList.remove("hidden");
  $("#filename").textContent = job.filename;

  const grid = $("#stems-grid");
  grid.innerHTML = "";

  for (const stem of stemMeta) {
    if (!job.stems.includes(stem.id)) continue;

    const url = `/api/jobs/${job.job_id}/download/${stem.id}`;
    const card = document.createElement("div");
    card.className = "stem-card";
    card.innerHTML = `
      <div class="stem-header">
        <span class="stem-name">${STEM_ICONS[stem.id] || "♪"} ${stem.label}</span>
        <span class="stem-id">${stem.id}</span>
      </div>
      <audio controls preload="metadata" src="${url}"></audio>
      <a class="btn btn-download btn-sm" href="${url}" download="${stem.id}.wav">Download WAV</a>
    `;
    grid.appendChild(card);
  }
}

dropzone.addEventListener("click", () => fileInput.click());

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));

dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (file) uploadFile(file);
  fileInput.value = "";
});

$("#mix-btn").addEventListener("click", async () => {
  if (!currentJob) return;

  document.querySelectorAll(".preset-btn").forEach((b) => b.classList.remove("active"));

  const exclude = [...document.querySelectorAll('input[name="exclude"]:checked')]
    .map((cb) => cb.value);

  try {
    const res = await fetch(`/api/jobs/${currentJob.job_id}/mix`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ exclude }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Mix failed");
    }
    const data = await res.json();
    showMixResult(data);
  } catch (err) {
    showError(err.message);
  }
});

$("#retry-btn").addEventListener("click", resetUI);

init();

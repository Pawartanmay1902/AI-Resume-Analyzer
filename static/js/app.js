// AI Resume Analyzer - Client JavaScript Application

let currentAnalysisData = null;
let skillsChartInstance = null;
let selectedFile = null;

// Initialize when DOM is ready
document.addEventListener("DOMContentLoaded", () => {
  lucide.createIcons();
  initTheme();
  initApiKey();
  initDropzone();
  initSampleMenu();
  setupEventListeners();
});

// Safe storage wrapper (handles tracking prevention / incognito / restricted storage modes)
const memoryStorage = {};
function safeGetItem(key) {
  try {
    return window.localStorage ? window.localStorage.getItem(key) : memoryStorage[key] || null;
  } catch (e) {
    return memoryStorage[key] || null;
  }
}

function safeSetItem(key, value) {
  try {
    if (window.localStorage) {
      window.localStorage.setItem(key, value);
    }
  } catch (e) {
    // Storage blocked by browser tracking prevention
  }
  memoryStorage[key] = value;
}

function safeRemoveItem(key) {
  try {
    if (window.localStorage) {
      window.localStorage.removeItem(key);
    }
  } catch (e) {
    // Storage blocked by browser tracking prevention
  }
  delete memoryStorage[key];
}

/* ==========================================================================
   Theme & API Key Management
   ========================================================================== */
function initTheme() {
  const savedTheme = safeGetItem("theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  if (savedTheme === "dark" || (!savedTheme && prefersDark)) {
    document.documentElement.classList.add("dark");
  } else {
    document.documentElement.classList.remove("dark");
  }

  const toggleBtn = document.getElementById("themeToggle");
  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      document.documentElement.classList.toggle("dark");
      const isDark = document.documentElement.classList.contains("dark");
      safeSetItem("theme", isDark ? "dark" : "light");
      if (skillsChartInstance && currentAnalysisData) {
        renderSkillsRadarChart(currentAnalysisData.skills);
      }
    });
  }
}

function initApiKey() {
  const key = safeGetItem("gemini_api_key");
  const label = document.getElementById("apiKeyStatusLabel");
  if (key && label) {
    label.textContent = "Key Active";
    label.classList.add("text-emerald-500", "font-semibold");
    const input = document.getElementById("apiKeyInput");
    if (input) input.value = key;
  }
}

function openApiKeyModal() {
  const modal = document.getElementById("apiKeyModal");
  if (modal) modal.classList.remove("hidden");
}

function closeApiKeyModal() {
  const modal = document.getElementById("apiKeyModal");
  if (modal) modal.classList.add("hidden");
}

function saveApiKey() {
  const input = document.getElementById("apiKeyInput");
  const key = input ? input.value.trim() : "";
  const label = document.getElementById("apiKeyStatusLabel");
  if (!key) {
    safeRemoveItem("gemini_api_key");
    if (label) {
      label.textContent = "API Key";
      label.className = "";
    }
  } else {
    safeSetItem("gemini_api_key", key);
    if (label) {
      label.textContent = "Key Active";
      label.classList.add("text-emerald-500", "font-semibold");
    }
  }
  closeApiKeyModal();
}

function getStoredApiKey() {
  return safeGetItem("gemini_api_key") || "";
}

/* ==========================================================================
   Sample Data Loading
   ========================================================================== */
function initSampleMenu() {
  const sampleBtn = document.getElementById("sampleBtn");
  const sampleMenu = document.getElementById("sampleMenu");

  sampleBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    sampleMenu.classList.toggle("hidden");
  });

  document.addEventListener("click", () => {
    sampleMenu.classList.add("hidden");
  });
}

async function loadSample(sampleKey) {
  try {
    const res = await fetch("/api/sample-data");
    const data = await res.json();
    if (data.status === "success" && data.samples[sampleKey]) {
      const sample = data.samples[sampleKey];
      
      // Switch to paste tab and populate
      switchInputTab("paste");
      document.getElementById("resumeTextarea").value = sample.resume;
      document.getElementById("jdTextarea").value = sample.job_description;
      
      // Clear file selection
      selectedFile = null;
      updateFileCardUI();

      // Trigger analysis
      document.getElementById("analyzeBtn").click();
    }
  } catch (err) {
    console.error("Error loading sample:", err);
  }
}

/* ==========================================================================
   File Dropzone & Input Tabs
   ========================================================================== */
function switchInputTab(mode) {
  const tabUpload = document.getElementById("tabUploadFile");
  const tabPaste = document.getElementById("tabPasteText");
  const fileContainer = document.getElementById("fileUploadContainer");
  const pasteContainer = document.getElementById("pasteTextContainer");

  if (mode === "upload") {
    tabUpload.className = "px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 text-indigo-600 shadow-sm transition";
    tabPaste.className = "px-2.5 py-1 rounded-md text-slate-600 dark:text-slate-400 hover:text-slate-900 transition";
    fileContainer.classList.remove("hidden");
    pasteContainer.classList.add("hidden");
  } else {
    tabPaste.className = "px-2.5 py-1 rounded-md bg-white dark:bg-slate-900 text-indigo-600 shadow-sm transition";
    tabUpload.className = "px-2.5 py-1 rounded-md text-slate-600 dark:text-slate-400 hover:text-slate-900 transition";
    pasteContainer.classList.remove("hidden");
    fileContainer.classList.add("hidden");
  }
}

function initDropzone() {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("resumeFileInput");

  dropzone.addEventListener("click", (e) => {
    if (e.target.closest("#removeFileBtn")) return;
    fileInput.click();
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
      handleFileSelected(e.target.files[0]);
    }
  });

  ["dragenter", "dragover"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    dropzone.addEventListener(eventName, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    });
  });

  dropzone.addEventListener("drop", (e) => {
    if (e.dataTransfer.files.length > 0) {
      handleFileSelected(e.dataTransfer.files[0]);
    }
  });

  document.getElementById("removeFileBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    selectedFile = null;
    fileInput.value = "";
    updateFileCardUI();
  });
}

function handleFileSelected(file) {
  const validExts = ["pdf", "docx", "doc", "txt"];
  const ext = file.name.split(".").pop().toLowerCase();
  if (!validExts.includes(ext)) {
    alert("Please upload a supported file (.pdf, .docx, or .txt)");
    return;
  }
  selectedFile = file;
  updateFileCardUI();
}

function updateFileCardUI() {
  const uploadPrompt = document.getElementById("uploadPrompt");
  const selectedFileCard = document.getElementById("selectedFileCard");
  const nameEl = document.getElementById("selectedFileName");
  const sizeEl = document.getElementById("selectedFileSize");

  if (selectedFile) {
    uploadPrompt.classList.add("hidden");
    selectedFileCard.classList.remove("hidden");
    nameEl.textContent = selectedFile.name;
    sizeEl.textContent = `${(selectedFile.size / 1024).toFixed(1)} KB`;
  } else {
    uploadPrompt.classList.remove("hidden");
    selectedFileCard.classList.add("hidden");
  }
  lucide.createIcons();
}

/* ==========================================================================
   Tab Navigation & Setup
   ========================================================================== */
function setupEventListeners() {
  document.getElementById("tabUploadFile").addEventListener("click", () => switchInputTab("upload"));
  document.getElementById("tabPasteText").addEventListener("click", () => switchInputTab("paste"));
  document.getElementById("apiKeyBtn").addEventListener("click", openApiKeyModal);
  document.getElementById("clearJdBtn").addEventListener("click", () => {
    document.getElementById("jdTextarea").value = "";
  });
  document.getElementById("analyzeBtn").addEventListener("click", executeAnalysis);
}

function switchTab(tabId) {
  document.querySelectorAll(".nav-tab").forEach(tab => tab.classList.remove("active"));
  document.querySelectorAll(".tab-pane").forEach(pane => pane.classList.add("hidden"));

  const targetTab = document.getElementById(`tabBtn-${tabId}`);
  const targetPane = document.getElementById(`tabContent-${tabId}`);

  if (targetTab && targetPane) {
    targetTab.classList.add("active");
    targetPane.classList.remove("hidden");
  }
  lucide.createIcons();
}

/* ==========================================================================
   Main Analysis Handler
   ========================================================================== */
async function executeAnalysis() {
  const pasteVisible = !document.getElementById("pasteTextContainer").classList.contains("hidden");
  const resumeText = document.getElementById("resumeTextarea").value.trim();
  const jdText = document.getElementById("jdTextarea").value.trim();

  if (pasteVisible && !resumeText) {
    alert("Please paste your resume text before analyzing.");
    return;
  }
  if (!pasteVisible && !selectedFile) {
    alert("Please select or drop a resume file (.pdf, .docx, .txt).");
    return;
  }

  const formData = new FormData();
  if (pasteVisible || !selectedFile) {
    formData.append("resume_text", resumeText);
  } else {
    formData.append("resume_file", selectedFile);
  }

  if (jdText) {
    formData.append("job_description", jdText);
  }

  // Show loading skeleton
  document.getElementById("resultsSection").classList.add("hidden");
  document.getElementById("loadingState").classList.remove("hidden");
  document.getElementById("analyzeBtn").disabled = true;

  try {
    const headers = {};
    const apiKey = getStoredApiKey();
    if (apiKey) {
      headers["X-Gemini-Key"] = apiKey;
    }

    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: headers,
      body: formData
    });

    const data = await response.json();

    if (data.status !== "success") {
      throw new Error(data.message || "Failed to analyze resume.");
    }

    currentAnalysisData = data;
    renderAnalysisResults(data);

    document.getElementById("loadingState").classList.add("hidden");
    document.getElementById("resultsSection").classList.remove("hidden");

    // Scroll smoothly to results
    document.getElementById("resultsSection").scrollIntoView({ behavior: "smooth", block: "start" });

    // Confetti if score >= 80
    if (data.ai_analysis.overall_score >= 80 && typeof confetti === "function") {
      confetti({ particleCount: 80, spread: 70, origin: { y: 0.6 } });
    }

  } catch (err) {
    let msg = err.message || "Unknown error";
    if (err.name === "TypeError" || msg.includes("Failed to fetch") || msg.includes("NetworkError")) {
      msg = "Cannot connect to backend server. Please verify that the Flask app is running (`python app.py`) at http://localhost:5000.";
    }
    alert(`Analysis Failed: ${msg}`);
    document.getElementById("loadingState").classList.add("hidden");
  } finally {
    document.getElementById("analyzeBtn").disabled = false;
  }
}

/* ==========================================================================
   Render Dashboard Results
   ========================================================================== */
function renderAnalysisResults(data) {
  const ai = data.ai_analysis;
  const heuristics = data.heuristics;
  const match = data.match;
  const contact = data.contact_info;

  // 1. Overall Score Dial & Verdict
  const score = ai.overall_score || heuristics.overall_heuristic_score || 75;
  document.getElementById("overallScoreNum").textContent = score;
  
  let scoreColor = "#ef4444"; // red
  if (score >= 80) scoreColor = "#10b981"; // emerald
  else if (score >= 65) scoreColor = "#6366f1"; // indigo
  else if (score >= 50) scoreColor = "#f59e0b"; // amber

  const scoreCircle = document.getElementById("scoreCircle");
  scoreCircle.style.setProperty("--score-val", score);
  scoreCircle.style.setProperty("--score-color", scoreColor);

  const verdictBadge = document.getElementById("recruiterVerdictBadge");
  verdictBadge.textContent = ai.recruiter_verdict || "Solid Contender";
  if (score >= 80) {
    verdictBadge.className = "px-3 py-1 text-xs font-bold rounded-full bg-emerald-100 dark:bg-emerald-950/70 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800";
  } else if (score >= 65) {
    verdictBadge.className = "px-3 py-1 text-xs font-bold rounded-full bg-indigo-100 dark:bg-indigo-950/70 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800";
  } else {
    verdictBadge.className = "px-3 py-1 text-xs font-bold rounded-full bg-amber-100 dark:bg-amber-950/70 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800";
  }

  // JD Match Percentage
  const matchVal = match.match_percentage ? `${match.match_percentage}%` : "N/A (No JD)";
  document.getElementById("matchPercentageVal").textContent = matchVal;

  // 2. Candidate Meta
  document.getElementById("candidateName").textContent = contact.name || "Candidate Profile";
  document.getElementById("candidateEmail").querySelector("span").textContent = contact.email || "No email detected";
  document.getElementById("candidatePhone").querySelector("span").textContent = contact.phone || "No phone detected";

  const linkedinEl = document.getElementById("candidateLinkedin");
  if (contact.linkedin) {
    linkedinEl.classList.remove("hidden");
    linkedinEl.classList.add("flex");
    linkedinEl.href = contact.linkedin.startsWith("http") ? contact.linkedin : `https://${contact.linkedin}`;
  } else {
    linkedinEl.classList.add("hidden");
  }

  const githubEl = document.getElementById("candidateGithub");
  if (contact.github) {
    githubEl.classList.remove("hidden");
    githubEl.classList.add("flex");
    githubEl.href = contact.github.startsWith("http") ? contact.github : `https://${contact.github}`;
  } else {
    githubEl.classList.add("hidden");
  }

  // 3. Sub-scores Grid
  const subScores = ai.sub_scores || {
    ats_compatibility: 80,
    content_impact: 75,
    skills_alignment: match.match_percentage || 70,
    brevity_clarity: heuristics.word_count_score || 85
  };

  document.getElementById("subScoreAts").textContent = `${subScores.ats_compatibility}/100`;
  document.getElementById("barAts").style.width = `${subScores.ats_compatibility}%`;

  document.getElementById("subScoreImpact").textContent = `${subScores.content_impact}/100`;
  document.getElementById("barImpact").style.width = `${subScores.content_impact}%`;

  document.getElementById("subScoreSkills").textContent = `${subScores.skills_alignment}/100`;
  document.getElementById("barSkills").style.width = `${subScores.skills_alignment}%`;

  document.getElementById("subScoreBrevity").textContent = `${subScores.brevity_clarity}/100`;
  document.getElementById("barBrevity").style.width = `${subScores.brevity_clarity}%`;

  // 4. Executive Summary & Tailored Summary
  document.getElementById("executiveSummaryText").textContent = ai.executive_summary || "Strong candidate with comprehensive background.";
  document.getElementById("tailoredSummaryText").textContent = ai.tailored_summary || "Experienced software engineer dedicated to building robust solutions.";

  // 5. Strengths & Weaknesses
  const strengthsList = document.getElementById("strengthsList");
  strengthsList.innerHTML = "";
  (ai.strengths || []).forEach(str => {
    const li = document.createElement("li");
    li.className = "flex items-start space-x-2";
    li.innerHTML = `<i data-lucide="check" class="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0"></i><span>${str}</span>`;
    strengthsList.appendChild(li);
  });

  const weaknessesList = document.getElementById("weaknessesList");
  weaknessesList.innerHTML = "";
  (ai.weaknesses || []).forEach(weak => {
    const li = document.createElement("li");
    li.className = "flex items-start space-x-2";
    li.innerHTML = `<i data-lucide="x" class="w-4 h-4 text-rose-500 mt-0.5 flex-shrink-0"></i><span>${weak}</span>`;
    weaknessesList.appendChild(li);
  });

  // 6. Quick Wins
  const quickWinsList = document.getElementById("quickWinsList");
  quickWinsList.innerHTML = "";
  (ai.quick_wins || []).forEach((win, idx) => {
    const div = document.createElement("div");
    div.className = "p-3 bg-white/70 dark:bg-slate-900/60 rounded-xl border border-indigo-100 dark:border-indigo-900/40 text-xs text-slate-700 dark:text-slate-300 flex items-start space-x-2";
    div.innerHTML = `<span class="w-5 h-5 rounded-full bg-indigo-100 dark:bg-indigo-950 text-indigo-600 font-bold flex items-center justify-center flex-shrink-0">${idx + 1}</span><span>${win}</span>`;
    quickWinsList.appendChild(div);
  });

  // 7. Radar Chart & Skills Breakdown
  renderSkillsRadarChart(data.skills);
  renderMissingSkills(ai.skills_gap_analysis, match);
  renderCategorizedSkills(data.skills);

  // 8. Bullet Improvements
  renderBulletImprovements(ai.bullet_improvements || []);

  // 9. ATS Diagnostics
  renderAtsDiagnostics(heuristics, ai.ats_red_flags || []);

  // 10. Pre-generate Interview Prep
  fetchInterviewPrep(data.resume_text, document.getElementById("jdTextarea").value.trim());

  lucide.createIcons();
}

/* ==========================================================================
   Skills Visualizations
   ========================================================================== */
function renderSkillsRadarChart(skillsDict) {
  const ctx = document.getElementById("skillsRadarChart");
  if (!ctx) return;

  const categories = Object.keys(skillsDict || {});
  const counts = categories.map(cat => (skillsDict[cat] || []).length);

  if (categories.length === 0) {
    categories.push("Languages", "Frameworks", "Cloud", "Databases", "Soft Skills");
    counts.push(4, 5, 3, 2, 4);
  }

  const isDark = document.documentElement.classList.contains("dark");
  const textColor = isDark ? "#94a3b8" : "#475569";
  const gridColor = isDark ? "rgba(51, 65, 85, 0.4)" : "rgba(226, 232, 240, 0.8)";

  if (skillsChartInstance) {
    skillsChartInstance.destroy();
  }

  skillsChartInstance = new Chart(ctx, {
    type: "radar",
    data: {
      labels: categories,
      datasets: [{
        label: "Identified Skills",
        data: counts,
        backgroundColor: "rgba(99, 102, 241, 0.25)",
        borderColor: "#6366f1",
        borderWidth: 2,
        pointBackgroundColor: "#6366f1",
        pointBorderColor: "#fff",
        pointHoverBackgroundColor: "#fff",
        pointHoverBorderColor: "#6366f1"
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        r: {
          angleLines: { color: gridColor },
          grid: { color: gridColor },
          pointLabels: {
            font: { size: 11, weight: "600" },
            color: textColor
          },
          ticks: {
            display: false,
            stepSize: 1
          },
          suggestedMin: 0
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

function renderMissingSkills(gapAnalysis, matchData) {
  const container = document.getElementById("missingSkillsContainer");
  container.innerHTML = "";

  const critical = (gapAnalysis && gapAnalysis.critical_missing) || matchData.missing_skills || [];
  const topKeywords = matchData.top_missing_keywords || [];

  if (critical.length === 0 && topKeywords.length === 0) {
    container.innerHTML = `<span class="text-xs text-emerald-600 font-medium flex items-center space-x-1"><i data-lucide="check-circle" class="w-3.5 h-3.5"></i><span>No major skill gaps identified! Great alignment.</span></span>`;
    return;
  }

  critical.forEach(skill => {
    const badge = document.createElement("span");
    badge.className = "px-2.5 py-1 rounded-lg text-xs font-semibold bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border border-rose-200 dark:border-rose-800 flex items-center space-x-1";
    badge.innerHTML = `<i data-lucide="alert-circle" class="w-3 h-3 text-rose-500"></i><span>${skill}</span>`;
    container.appendChild(badge);
  });

  topKeywords.forEach(kw => {
    const badge = document.createElement("span");
    badge.className = "px-2.5 py-1 rounded-lg text-xs font-semibold bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800 flex items-center space-x-1";
    badge.innerHTML = `<i data-lucide="tag" class="w-3 h-3 text-amber-500"></i><span>${kw}</span>`;
    container.appendChild(badge);
  });

  // Recommended learning
  const roadmapList = document.getElementById("recommendedLearningList");
  roadmapList.innerHTML = "";
  const learning = (gapAnalysis && gapAnalysis.recommended_learning) || [
    "Build a hands-on project utilizing the missing target technologies.",
    "Obtain industry-standard cloud/framework certifications."
  ];

  learning.forEach(item => {
    const li = document.createElement("li");
    li.className = "flex items-start space-x-2";
    li.innerHTML = `<i data-lucide="arrow-right" class="w-3.5 h-3.5 text-purple-500 mt-0.5 flex-shrink-0"></i><span>${item}</span>`;
    roadmapList.appendChild(li);
  });
}

function renderCategorizedSkills(skillsDict) {
  const container = document.getElementById("categorizedSkillsContainer");
  container.innerHTML = "";

  for (const [category, skills] of Object.entries(skillsDict || {})) {
    const card = document.createElement("div");
    card.className = "p-4 bg-slate-50/80 dark:bg-slate-900/60 rounded-xl border border-slate-200/70 dark:border-slate-800/70 space-y-2";
    card.innerHTML = `
      <h5 class="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">${category}</h5>
      <div class="flex flex-wrap gap-1.5">
        ${skills.map(s => `<span class="px-2 py-0.5 rounded-md text-[11px] font-medium bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300">${s}</span>`).join("")}
      </div>
    `;
    container.appendChild(card);
  }
}

/* ==========================================================================
   STAR Bullet Improvements & Custom Rewriter
   ========================================================================== */
function renderBulletImprovements(improvements) {
  const container = document.getElementById("bulletImprovementsList");
  container.innerHTML = "";

  if (!improvements || improvements.length === 0) {
    container.innerHTML = `<p class="text-xs text-slate-500">Your bullet points are well structured with clear metrics and action verbs!</p>`;
    return;
  }

  improvements.forEach((item, idx) => {
    const card = document.createElement("div");
    card.className = "glass-card rounded-2xl p-5 space-y-3";
    card.innerHTML = `
      <div class="flex items-center justify-between">
        <span class="text-xs font-bold px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">Example ${idx + 1}</span>
        <button onclick="copyToClipboard('improvedBullet-${idx}', this)" class="text-xs text-slate-400 hover:text-indigo-600 flex items-center space-x-1">
          <i data-lucide="copy" class="w-3.5 h-3.5"></i>
          <span>Copy Improved</span>
        </button>
      </div>

      <div class="space-y-2 text-xs">
        <div class="p-2.5 bg-rose-50/60 dark:bg-rose-950/30 rounded-lg border border-rose-100 dark:border-rose-900/50">
          <span class="font-bold text-rose-600 dark:text-rose-400 block mb-1">Before (Weak / Passive):</span>
          <p class="text-slate-700 dark:text-slate-300">${item.original}</p>
        </div>

        <div class="p-3 bg-emerald-50/70 dark:bg-emerald-950/40 rounded-lg border border-emerald-200 dark:border-emerald-900/60">
          <span class="font-bold text-emerald-600 dark:text-emerald-400 block mb-1">After (STAR Method & Quantified Impact):</span>
          <p id="improvedBullet-${idx}" class="text-slate-800 dark:text-slate-100 font-medium">${item.improved}</p>
        </div>

        <div class="text-[11px] text-slate-500 italic pl-1">
          <strong>Why this works:</strong> ${item.explanation}
        </div>
      </div>
    `;
    container.appendChild(card);
  });
}

async function rewriteCustomBullet() {
  const input = document.getElementById("customBulletInput");
  const bullet = input.value.trim();
  if (!bullet) {
    alert("Please enter a bullet point to rewrite.");
    return;
  }

  const btn = document.getElementById("rewriteBulletBtn");
  btn.disabled = true;
  btn.innerHTML = `<i data-lucide="loader" class="w-3.5 h-3.5 animate-spin"></i><span>Rewriting...</span>`;
  lucide.createIcons();

  try {
    const headers = { "Content-Type": "application/json" };
    const apiKey = getStoredApiKey();
    if (apiKey) headers["X-Gemini-Key"] = apiKey;

    const res = await fetch("/api/rewrite-bullet", {
      method: "POST",
      headers: headers,
      body: JSON.stringify({ bullet: bullet })
    });

    const data = await res.json();
    if (data.status === "success" && data.result) {
      renderCustomBulletResults(data.result);
    }
  } catch (err) {
    alert("Failed to rewrite bullet point.");
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<i data-lucide="sparkles" class="w-3.5 h-3.5"></i><span>Rewrite Bullet</span>`;
    lucide.createIcons();
  }
}

function renderCustomBulletResults(result) {
  const container = document.getElementById("customBulletResults");
  container.classList.remove("hidden");
  container.innerHTML = `
    <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
      <div class="p-3 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-bold text-indigo-600 dark:text-indigo-400 uppercase">1. STAR Metric Driven</span>
          <button onclick="copyToClipboard('customStarText', this)" class="text-xs text-slate-400 hover:text-indigo-600"><i data-lucide="copy" class="w-3 h-3"></i></button>
        </div>
        <p id="customStarText" class="text-xs text-slate-700 dark:text-slate-200">${result.star_version}</p>
      </div>

      <div class="p-3 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-bold text-purple-600 dark:text-purple-400 uppercase">2. Leadership & Impact</span>
          <button onclick="copyToClipboard('customLeadText', this)" class="text-xs text-slate-400 hover:text-purple-600"><i data-lucide="copy" class="w-3 h-3"></i></button>
        </div>
        <p id="customLeadText" class="text-xs text-slate-700 dark:text-slate-200">${result.leadership_version}</p>
      </div>

      <div class="p-3 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 uppercase">3. Keyword Dense ATS</span>
          <button onclick="copyToClipboard('customKeywordText', this)" class="text-xs text-slate-400 hover:text-emerald-600"><i data-lucide="copy" class="w-3 h-3"></i></button>
        </div>
        <p id="customKeywordText" class="text-xs text-slate-700 dark:text-slate-200">${result.keyword_dense_version}</p>
      </div>
    </div>
  `;
  lucide.createIcons();
}

/* ==========================================================================
   ATS Diagnostics & Section Compliance
   ========================================================================== */
function renderAtsDiagnostics(heuristics, redFlags) {
  // Word count
  document.getElementById("wordCountStat").textContent = `${heuristics.word_count} words`;
  document.getElementById("wordCountFeedback").textContent = heuristics.word_count_feedback;
  const wordBadge = document.getElementById("wordCountBadge");
  if (heuristics.word_count_score >= 85) {
    wordBadge.textContent = "Optimal";
    wordBadge.className = "text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700";
  } else {
    wordBadge.textContent = "Needs Adjustment";
    wordBadge.className = "text-xs font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-700";
  }

  // Action verbs
  document.getElementById("actionVerbCount").textContent = `${(heuristics.found_action_verbs || []).length} verbs`;
  document.getElementById("actionVerbScoreBadge").textContent = `${heuristics.action_verb_score}%`;
  document.getElementById("actionVerbsList").textContent = (heuristics.found_action_verbs || []).join(", ") || "None detected";

  // Metrics
  document.getElementById("metricCount").textContent = `${heuristics.metric_count} metrics`;
  document.getElementById("metricScoreBadge").textContent = `${heuristics.metric_score}%`;
  document.getElementById("metricFeedback").textContent = heuristics.metric_feedback;

  // Sections Checklist
  const sectionChecklist = document.getElementById("sectionChecklist");
  sectionChecklist.innerHTML = "";
  const standardSections = ["summary", "experience", "education", "skills", "projects", "certifications"];
  const presentSections = heuristics.present_sections || [];

  standardSections.forEach(sec => {
    const present = presentSections.includes(sec);
    const div = document.createElement("div");
    div.className = `p-3 rounded-xl border text-center ${present ? 'bg-emerald-50/80 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800/80 text-emerald-800 dark:text-emerald-300' : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-400'}`;
    div.innerHTML = `
      <i data-lucide="${present ? 'check-circle' : 'circle-dashed'}" class="w-4 h-4 mx-auto mb-1 ${present ? 'text-emerald-600' : 'text-slate-400'}"></i>
      <p class="text-xs font-bold capitalize">${sec}</p>
    `;
    sectionChecklist.appendChild(div);
  });

  // Red Flags
  const flagsContainer = document.getElementById("atsRedFlagsList");
  flagsContainer.innerHTML = "";
  redFlags.forEach(flag => {
    const li = document.createElement("li");
    li.className = "flex items-start space-x-2";
    li.innerHTML = `<i data-lucide="alert-circle" class="w-3.5 h-3.5 text-amber-500 mt-0.5 flex-shrink-0"></i><span>${flag}</span>`;
    flagsContainer.appendChild(li);
  });
}

/* ==========================================================================
   Interview Questions Generator
   ========================================================================== */
async function fetchInterviewPrep(resumeText, jdText) {
  const container = document.getElementById("interviewQuestionsContainer");
  container.innerHTML = `<div class="p-6 text-center text-xs text-slate-500"><i data-lucide="loader" class="w-5 h-5 mx-auto animate-spin mb-2"></i>Generating tailored interview questions...</div>`;
  lucide.createIcons();

  try {
    const headers = { "Content-Type": "application/json" };
    const apiKey = getStoredApiKey();
    if (apiKey) headers["X-Gemini-Key"] = apiKey;

    const res = await fetch("/api/interview-prep", {
      method: "POST",
      headers: headers,
      body: JSON.stringify({ resume_text: resumeText, job_description: jdText })
    });

    const data = await res.json();
    if (data.status === "success" && data.prep) {
      renderInterviewQuestions(data.prep);
    }
  } catch (err) {
    container.innerHTML = `<p class="text-xs text-rose-500">Failed to load interview prep questions.</p>`;
  }
}

function refreshInterviewQuestions() {
  if (currentAnalysisData) {
    fetchInterviewPrep(currentAnalysisData.resume_text, document.getElementById("jdTextarea").value.trim());
  }
}

function renderInterviewQuestions(prep) {
  const container = document.getElementById("interviewQuestionsContainer");
  container.innerHTML = "";

  const renderCategory = (title, icon, items) => {
    if (!items || items.length === 0) return "";
    return `
      <div class="space-y-3">
        <h4 class="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400 flex items-center space-x-2">
          <i data-lucide="${icon}" class="w-4 h-4"></i>
          <span>${title}</span>
        </h4>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          ${items.map(item => `
            <div class="glass-card rounded-xl p-4 space-y-2 border border-slate-200/80 dark:border-slate-800">
              <p class="text-xs font-bold text-slate-900 dark:text-white">${item.question}</p>
              <p class="text-[11px] text-slate-500"><strong>Why asked:</strong> ${item.why_asked}</p>
              <div class="p-2 bg-indigo-50/70 dark:bg-indigo-950/40 rounded-lg text-[11px] text-indigo-900 dark:text-indigo-200 border border-indigo-100 dark:border-indigo-900/50">
                <strong>Answering Strategy:</strong> ${item.star_tip}
              </div>
            </div>
          `).join("")}
        </div>
      </div>
    `;
  };

  container.innerHTML = `
    ${renderCategory("Behavioral & Leadership", "users", prep.behavioral_questions)}
    ${renderCategory("Technical & System Architecture", "cpu", prep.technical_questions)}
    ${renderCategory("Resume & Project Deep Dives", "layers", prep.project_deep_dives)}
  `;
  lucide.createIcons();
}

/* ==========================================================================
   Cover Letter Generator
   ========================================================================== */
async function generateCustomCoverLetter() {
  if (!currentAnalysisData) {
    alert("Please analyze a resume first.");
    return;
  }

  const jd = document.getElementById("jdTextarea").value.trim();
  if (!jd) {
    alert("Please paste a target Job Description in step 2 to generate a tailored cover letter.");
    return;
  }

  const tone = document.getElementById("coverLetterTone").value;
  const textarea = document.getElementById("coverLetterContent");
  textarea.value = "Drafting your tailored cover letter with AI...";

  try {
    const headers = { "Content-Type": "application/json" };
    const apiKey = getStoredApiKey();
    if (apiKey) headers["X-Gemini-Key"] = apiKey;

    const res = await fetch("/api/generate-cover-letter", {
      method: "POST",
      headers: headers,
      body: JSON.stringify({
        resume_text: currentAnalysisData.resume_text,
        job_description: jd,
        tone: tone
      })
    });

    const data = await res.json();
    if (data.status === "success" && data.result) {
      textarea.value = data.result.cover_letter;
    } else {
      throw new Error(data.message || "Failed to generate cover letter.");
    }
  } catch (err) {
    textarea.value = `Error generating cover letter: ${err.message}`;
  }
}

function downloadCoverLetter() {
  const content = document.getElementById("coverLetterContent").value;
  if (!content) return;
  const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "Cover_Letter.txt";
  a.click();
  URL.revokeObjectURL(url);
}

/* ==========================================================================
   Export & Clipboard Utilities
   ========================================================================== */
function copyToClipboard(elementId, btn) {
  const el = document.getElementById(elementId);
  const text = el.tagName === "TEXTAREA" || el.tagName === "INPUT" ? el.value : el.innerText;
  navigator.clipboard.writeText(text).then(() => {
    const orig = btn.innerHTML;
    btn.innerHTML = `<i data-lucide="check" class="w-3.5 h-3.5 text-emerald-500"></i><span class="text-emerald-500">Copied!</span>`;
    lucide.createIcons();
    setTimeout(() => {
      btn.innerHTML = orig;
      lucide.createIcons();
    }, 2000);
  });
}

function exportMarkdownReport() {
  if (!currentAnalysisData) return;
  const ai = currentAnalysisData.ai_analysis;
  const match = currentAnalysisData.match;
  const heuristics = currentAnalysisData.heuristics;

  let md = `# Resume ATS Analysis & Evaluation Report\n\n`;
  md += `**Candidate:** ${currentAnalysisData.contact_info.name || 'Candidate'}\n`;
  md += `**Overall ATS Score:** ${ai.overall_score}/100 (${ai.recruiter_verdict})\n`;
  md += `**JD Match Rate:** ${match.match_percentage ? match.match_percentage + '%' : 'N/A'}\n\n`;
  
  md += `## Sub-Scores Breakdown\n`;
  md += `- ATS Compatibility: ${ai.sub_scores.ats_compatibility}/100\n`;
  md += `- Content Impact: ${ai.sub_scores.content_impact}/100\n`;
  md += `- Skills Alignment: ${ai.sub_scores.skills_alignment}/100\n`;
  md += `- Brevity & Flow: ${ai.sub_scores.brevity_clarity}/100\n\n`;

  md += `## Executive Summary\n${ai.executive_summary}\n\n`;
  md += `## Tailored Professional Summary\n${ai.tailored_summary}\n\n`;

  md += `## Key Strengths\n`;
  (ai.strengths || []).forEach(s => md += `- ${s}\n`);
  md += `\n`;

  md += `## Critical Gaps & Areas for Improvement\n`;
  (ai.weaknesses || []).forEach(w => md += `- ${w}\n`);
  md += `\n`;

  md += `## Quick Wins\n`;
  (ai.quick_wins || []).forEach((qw, i) => md += `${i+1}. ${qw}\n`);
  md += `\n`;

  md += `## STAR Bullet Point Improvements\n`;
  (ai.bullet_improvements || []).forEach((b, i) => {
    md += `### Bullet #${i+1}\n`;
    md += `**Original:** ${b.original}\n\n`;
    md += `**Improved (STAR):** ${b.improved}\n\n`;
    md += `*Rationale:* ${b.explanation}\n\n`;
  });

  const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `Resume_Analysis_Report_${(currentAnalysisData.contact_info.name || 'Candidate').replace(/\s+/g, '_')}.md`;
  a.click();
  URL.revokeObjectURL(url);
}

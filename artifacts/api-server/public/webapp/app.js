// Same-origin app served under /api/app, calling the API under /api/mini-app.
// No build step -- plain HTML/CSS/JS, kept intentionally simple.
const API_BASE = "/api/mini-app";

const tg = window.Telegram && window.Telegram.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
}

const textEl = document.getElementById("text");
const charCountEl = document.getElementById("charCount");
const languageGrid = document.getElementById("languageGrid");
const genderButtons = Array.from(document.querySelectorAll(".gender-btn"));
const generateBtn = document.getElementById("generateBtn");
const generateBtnLabel = document.getElementById("generateBtnLabel");
const statusMsg = document.getElementById("statusMsg");
const playerWrap = document.getElementById("playerWrap");
const player = document.getElementById("player");
const downloadLink = document.getElementById("downloadLink");

let selectedLanguage = null;
let selectedGender = "female";
let currentAudioUrl = null;

textEl.addEventListener("input", () => {
  charCountEl.textContent = String(textEl.value.length);
  updateGenerateEnabled();
});

genderButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    genderButtons.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    selectedGender = btn.dataset.gender;
  });
});

function updateGenerateEnabled() {
  generateBtn.disabled = !(textEl.value.trim() && selectedLanguage);
}

function setStatus(message, isError) {
  statusMsg.textContent = message || "";
  statusMsg.classList.toggle("error", Boolean(isError));
}

async function loadLanguages() {
  try {
    const res = await fetch(`${API_BASE}/languages`);
    if (!res.ok) throw new Error(`status ${res.status}`);
    const data = await res.json();
    renderLanguages(data.languages || [], data.unsupported || {}, data.defaultLanguage);
  } catch (err) {
    languageGrid.innerHTML = "";
    setStatus("Language list load nahi hui. Page refresh karke dekho.", true);
  }
}

function renderLanguages(languages, unsupported, defaultLanguage) {
  languageGrid.innerHTML = "";

  languages.forEach((name) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = name;
    chip.addEventListener("click", () => {
      selectedLanguage = name;
      Array.from(languageGrid.querySelectorAll(".chip")).forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      updateGenerateEnabled();
    });
    languageGrid.appendChild(chip);

    if (name === defaultLanguage) {
      chip.click();
    }
  });

  Object.entries(unsupported).forEach(([name, note]) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip unsupported";
    chip.textContent = `${name} 🚫`;
    chip.title = note;
    chip.addEventListener("click", () => setStatus(note, true));
    languageGrid.appendChild(chip);
  });
}

generateBtn.addEventListener("click", async () => {
  const text = textEl.value.trim();
  if (!text || !selectedLanguage) return;

  generateBtn.disabled = true;
  generateBtnLabel.textContent = "🎤 Generating…";
  setStatus("Voice generate ho rahi hai, thoda ruko...");
  playerWrap.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language: selectedLanguage, gender: selectedGender }),
    });

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.error || `Server error (${res.status})`);
    }

    const blob = await res.blob();
    if (currentAudioUrl) URL.revokeObjectURL(currentAudioUrl);
    currentAudioUrl = URL.createObjectURL(blob);

    player.src = currentAudioUrl;
    downloadLink.href = currentAudioUrl;
    playerWrap.classList.remove("hidden");
    setStatus("✅ Voice ban gayi!");

    if (tg && tg.HapticFeedback) {
      tg.HapticFeedback.notificationOccurred("success");
    }
  } catch (err) {
    setStatus(err.message || "Kuch gadbad ho gayi, dobara try karo.", true);
  } finally {
    generateBtn.disabled = false;
    generateBtnLabel.textContent = "✨ Generate Voice";
    updateGenerateEnabled();
  }
});

loadLanguages();

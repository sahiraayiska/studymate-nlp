const $ = (sel) => document.querySelector(sel);

const chatBox = $("#chat-box");
const input = $("#user-input");
const btnSend = $("#btn-send");
const loadingEl = $("#loading");

const panels = {
  chat: $("#panel-chat"),
  dokumen: $("#panel-dokumen"),
  summary: $("#panel-summary"),
  quiz: $("#panel-quiz"),
  about: $("#panel-about"),
};

const viewTitle = $("#view-title");
const viewSubtitle = $("#view-subtitle");

// ========================
// State dokumen aktif
// ========================
let activeDocument = null; // { filename, text, charCount, truncated }

function setLoading(show) {
  loadingEl.style.display = show ? "flex" : "none";
}

function addMessage(text, kind) {
  const div = document.createElement("div");
  div.className = `message ${kind}`;
  div.innerText = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
}

function renderReply(text) {
  const loadingMsgs = chatBox.querySelectorAll(".message.loading");
  loadingMsgs.forEach((n) => n.remove());
  addMessage(text, "bot");
}

async function callBackend(message, documentContext = "", forcedIntent = "") {
  const body = { message };
  if (documentContext) body.document_context = documentContext;
  if (forcedIntent) body.forced_intent = forcedIntent;

  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await res.json();
  if (!res.ok) throw new Error(data?.reply || "Gagal memproses request");
  return data.reply;
}

async function sendChat() {
  const msg = (input.value || "").trim();
  if (!msg) return;

  addMessage(msg, "user");
  input.value = "";

  addMessage("StudyMate sedang berpikir...", "loading");
  setLoading(true);

  try {
    const docCtx = activeDocument ? activeDocument.text : "";
    const reply = await callBackend(msg, docCtx);
    renderReply(reply);
  } catch (e) {
    renderReply(`Terjadi kesalahan: ${e.message}`);
  } finally {
    setLoading(false);
  }
}

function setView(view) {
  Object.keys(panels).forEach((k) => {
    panels[k].classList.toggle("active", k === view);
  });

  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === view);
  });

  const meta = {
    chat: {
      title: "Chat AI",
      subtitle: "Tanya materi kuliah apa saja. AI akan menjawab dengan jelas.",
    },
    dokumen: {
      title: "Upload Dokumen",
      subtitle: "Upload file PDF atau DOCX untuk diringkas, dibuat soal, atau ditanya.",
    },
    summary: {
      title: "Ringkasan Materi",
      subtitle: "Tempel teks materi lalu buat ringkasan poin-poin penting.",
    },
    quiz: {
      title: "Quiz Generator",
      subtitle: "Tempel materi lalu buat minimal 5 soal untuk latihan.",
    },
    about: {
      title: "About",
      subtitle: "Deskripsi singkat StudyMate AI Assistant.",
    },
  };

  viewTitle.innerText = meta[view].title;
  viewSubtitle.innerText = meta[view].subtitle;
}

// ========================
// Banner dokumen aktif
// ========================
function updateDocBanner() {
  const banner = $("#doc-banner");
  const bannerName = $("#doc-banner-name");
  if (activeDocument) {
    bannerName.innerText = `📄 ${activeDocument.filename}`;
    banner.style.display = "flex";
  } else {
    banner.style.display = "none";
  }
}

$("#btn-remove-doc").addEventListener("click", () => {
  clearDocument();
  showToast("Dokumen dihapus.");
});

function clearDocument() {
  activeDocument = null;
  updateDocBanner();
  // Reset panel dokumen
  $("#doc-preview-card").style.display = "none";
  $("#doc-status").style.display = "none";
  $("#doc-drop-zone").style.display = "flex";
  $("#doc-file-input").value = "";
}

// ========================
// Upload dokumen
// ========================
function showDocStatus(icon, name, msg) {
  $("#doc-status").style.display = "block";
  $("#doc-status-icon").innerText = icon;
  $("#doc-status-name").innerText = name;
  $("#doc-status-msg").innerText = msg;
}

function showDocPreview(doc) {
  $("#doc-drop-zone").style.display = "none";
  $("#doc-status").style.display = "none";
  $("#doc-preview-card").style.display = "block";
  $("#doc-preview-filename").innerText = doc.filename;
  $("#doc-preview-chars").innerText = `${doc.charCount.toLocaleString()} karakter`;
  $("#doc-preview-truncated").style.display = doc.truncated ? "block" : "none";
  // Tampilkan 600 karakter pertama sebagai preview
  const preview = doc.text.length > 600 ? doc.text.slice(0, 600) + "..." : doc.text;
  $("#doc-preview-text").innerText = preview;
}

async function uploadFile(file) {
  $("#doc-drop-zone").style.display = "none";
  showDocStatus("⏳", file.name, "Sedang mengekstrak teks dari dokumen...");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/upload", {
      method: "POST",
      body: formData,
    });

    const data = await res.json();

    if (!res.ok) {
      showDocStatus("❌", file.name, data.error || "Upload gagal.");
      $("#doc-drop-zone").style.display = "flex";
      return;
    }

    activeDocument = {
      filename: data.filename,
      text: data.text,
      charCount: data.char_count,
      truncated: data.truncated,
    };

    showDocPreview(activeDocument);
    updateDocBanner();
    showToast(`✅ Dokumen "${data.filename}" berhasil dimuat!`);
  } catch (e) {
    showDocStatus("❌", file.name, `Terjadi kesalahan: ${e.message}`);
    $("#doc-drop-zone").style.display = "flex";
  }
}

// Pilih file via button
$("#btn-pick-file").addEventListener("click", () => {
  $("#doc-file-input").click();
});

$("#doc-file-input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) uploadFile(file);
});

// Drag & Drop
const dropZone = $("#doc-drop-zone");

dropZone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropZone.classList.add("drag-over");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("drag-over");
});

dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

// Aksi dari panel dokumen
$("#btn-doc-clear").addEventListener("click", () => {
  clearDocument();
  showToast("Dokumen dihapus.");
});

$("#btn-doc-to-summary").addEventListener("click", () => {
  if (!activeDocument) return;
  // Isi textarea summary dengan teks dokumen lalu pindah ke tab Summary
  $("#summary-input").value = activeDocument.text;
  setView("summary");
});

$("#btn-doc-to-quiz").addEventListener("click", () => {
  if (!activeDocument) return;
  $("#quiz-input").value = activeDocument.text;
  quizQuestions = [];
  quizAnswers = [];
  quizCurrentIndex = 0;
  showQuizSetup();
  setView("quiz");
});

$("#btn-doc-to-chat").addEventListener("click", () => {
  setView("chat");
  // Tampilkan hint di chat
  const hint = document.createElement("div");
  hint.className = "message bot";
  hint.innerText = `📄 Dokumen "${activeDocument.filename}" aktif. Silakan ajukan pertanyaan tentang dokumen ini!`;
  chatBox.appendChild(hint);
  chatBox.scrollTop = chatBox.scrollHeight;
});

// ========================
// Ringkasan
// ========================
$("#btn-summary").addEventListener("click", async () => {
  const text = ($("#summary-input").value || "").trim();
  if (!text) return;

  $("#summary-result").innerText = "StudyMate sedang berpikir...";
  setLoading(true);

  try {
    const reply = await callBackend(text, "", "summary");
    $("#summary-result").innerText = reply;
  } catch (e) {
    $("#summary-result").innerText = `Terjadi kesalahan: ${e.message}`;
  } finally {
    setLoading(false);
  }
});

// ========================
// Quiz Interaktif
// ========================
let quizQuestions = [];   // array soal dari backend
let quizAnswers = [];     // jawaban user per soal (huruf "A"/"B"/"C"/"D" atau null)
let quizCurrentIndex = 0; // index soal yang sedang ditampilkan

const quizSetupEl = $("#quiz-setup");
const quizInteractiveEl = $("#quiz-interactive");
const quizResultScreenEl = $("#quiz-result-screen");

function showQuizSetup() {
  quizSetupEl.style.display = "block";
  quizInteractiveEl.style.display = "none";
  quizResultScreenEl.style.display = "none";
}

function showQuizInteractive() {
  quizSetupEl.style.display = "none";
  quizInteractiveEl.style.display = "block";
  quizResultScreenEl.style.display = "none";
}

function showQuizResultScreen() {
  quizSetupEl.style.display = "none";
  quizInteractiveEl.style.display = "none";
  quizResultScreenEl.style.display = "block";
}

async function generateQuiz() {
  const text = ($("#quiz-input").value || "").trim();
  if (!text) return;

  $("#quiz-result").style.display = "block";
  $("#quiz-result").innerText = "StudyMate sedang membuat soal...";
  setLoading(true);

  try {
    const res = await fetch("/api/quiz", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ material: text }),
    });

    const data = await res.json();

    if (!res.ok) {
      $("#quiz-result").innerText = data.error || "Gagal membuat quiz.";
      return;
    }

    quizQuestions = data.questions || [];
    if (quizQuestions.length === 0) {
      $("#quiz-result").innerText = "Tidak ada soal yang berhasil dibuat. Coba materi lain.";
      return;
    }

    quizAnswers = new Array(quizQuestions.length).fill(null);
    quizCurrentIndex = 0;

    $("#quiz-result").style.display = "none";
    renderQuizQuestion();
    showQuizInteractive();
  } catch (e) {
    $("#quiz-result").innerText = `Terjadi kesalahan: ${e.message}`;
  } finally {
    setLoading(false);
  }
}

function renderQuizQuestion() {
  const q = quizQuestions[quizCurrentIndex];
  const total = quizQuestions.length;

  $("#quiz-progress-text").innerText = `Soal ${quizCurrentIndex + 1} dari ${total}`;
  $("#quiz-progress-fill").style.width = `${((quizCurrentIndex + 1) / total) * 100}%`;
  $("#quiz-question-text").innerText = q.question;

  const optionsEl = $("#quiz-options");
  optionsEl.innerHTML = "";

  const letters = ["A", "B", "C", "D"];
  letters.forEach((letter) => {
    if (!q.options || !(letter in q.options)) return;

    const btn = document.createElement("button");
    btn.className = "quiz-option";
    btn.dataset.letter = letter;
    if (quizAnswers[quizCurrentIndex] === letter) {
      btn.classList.add("selected");
    }

    btn.innerHTML = `<span class="quiz-option-letter">${letter}</span><span class="quiz-option-text"></span>`;
    btn.querySelector(".quiz-option-text").innerText = q.options[letter];

    btn.addEventListener("click", () => {
      quizAnswers[quizCurrentIndex] = letter;
      renderQuizQuestion();
    });

    optionsEl.appendChild(btn);
  });

  // Update tombol navigasi
  $("#btn-quiz-prev").style.display = quizCurrentIndex > 0 ? "inline-block" : "none";

  const isLast = quizCurrentIndex === total - 1;
  $("#btn-quiz-next").style.display = isLast ? "none" : "inline-block";
  $("#btn-quiz-finish").style.display = isLast ? "inline-block" : "none";

  const answered = quizAnswers[quizCurrentIndex] !== null;
  $("#btn-quiz-next").disabled = !answered;
  $("#btn-quiz-finish").disabled = !answered;
}

$("#btn-quiz-prev").addEventListener("click", () => {
  if (quizCurrentIndex > 0) {
    quizCurrentIndex--;
    renderQuizQuestion();
  }
});

$("#btn-quiz-next").addEventListener("click", () => {
  if (quizCurrentIndex < quizQuestions.length - 1) {
    quizCurrentIndex++;
    renderQuizQuestion();
  }
});

$("#btn-quiz-finish").addEventListener("click", () => {
  renderQuizResults();
  showQuizResultScreen();
});

function renderQuizResults() {
  let correctCount = 0;
  const reviewListEl = $("#quiz-review-list");
  reviewListEl.innerHTML = "";

  quizQuestions.forEach((q, idx) => {
    const userAnswer = quizAnswers[idx];
    const isCorrect = userAnswer === q.correct_answer;
    if (isCorrect) correctCount++;

    const item = document.createElement("div");
    item.className = "quiz-review-item";

    const userAnswerText = userAnswer ? `${userAnswer}. ${q.options[userAnswer] || ""}` : "Tidak dijawab";
    const correctAnswerText = `${q.correct_answer}. ${q.options[q.correct_answer] || ""}`;

    item.innerHTML = `
      <div class="quiz-review-question">${idx + 1}. ${escapeHtml(q.question)}</div>
      <div class="quiz-review-answer ${isCorrect ? "correct" : "incorrect"}">
        ${isCorrect ? "✅" : "❌"} Jawabanmu: ${escapeHtml(userAnswerText)}
      </div>
      ${!isCorrect ? `<div class="quiz-review-answer correct">✔️ Jawaban benar: ${escapeHtml(correctAnswerText)}</div>` : ""}
      ${q.explanation ? `<div class="quiz-review-explanation">${escapeHtml(q.explanation)}</div>` : ""}
    `;

    reviewListEl.appendChild(item);
  });

  $("#quiz-score-value").innerText = correctCount;
  $("#quiz-score-total").innerText = quizQuestions.length;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.innerText = str ?? "";
  return div.innerHTML;
}

$("#btn-quiz-restart").addEventListener("click", () => {
  quizQuestions = [];
  quizAnswers = [];
  quizCurrentIndex = 0;
  showQuizSetup();
});

$("#btn-quiz").addEventListener("click", generateQuiz);

// ========================
// Kirim chat (button + Enter)
// ========================
btnSend.addEventListener("click", sendChat);
input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendChat();
  }
});

// ========================
// Sidebar navigation
// ========================
$(".sidebar").addEventListener("click", (e) => {
  const btn = e.target.closest(".nav-item");
  if (!btn) return;
  const view = btn.dataset.view;
  setView(view);
});

// ========================
// Clear history
// ========================
$("#btn-clear").addEventListener("click", () => {
  chatBox.innerHTML = "";
});

// ========================
// Toast
// ========================
function showToast(msg, duration = 3000) {
  const toast = $("#toast");
  toast.innerText = msg;
  toast.style.display = "block";
  setTimeout(() => {
    toast.style.display = "none";
  }, duration);
}

// Init
setView("chat");

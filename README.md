# 🎓 StudyMate AI Assistant

> Aplikasi web berbasis AI untuk membantu mahasiswa belajar — menggunakan LLM lokal **tanpa OpenAI API**.  
> Dibangun dengan **Flask + LangChain + LangGraph + Ollama (model: Gemma3:1b)**.

---

## ✨ Fitur Utama

| Fitur | Deskripsi |
|---|---|
| 💬 **Chat AI** | Tanya konsep atau penjelasan materi kuliah secara interaktif |
| 📄 **Upload Dokumen** | Upload file PDF/DOC/DOCX → AI membaca & memahami isi dokumen |
| 📝 **Ringkasan Materi** | Tempel teks atau gunakan dokumen → AI membuat ringkasan poin penting |
| 🧪 **Quiz Generator** | Tempel teks atau gunakan dokumen → AI membuat minimal 5 soal pilihan ganda + kunci jawaban |
| 🕓 **Riwayat Chat** | Percakapan tersimpan selama sesi berjalan & di-persist ke `chat_history.json` |
| 🌙 **UI Modern** | Tampilan dark theme ala ChatGPT, sidebar navigasi, loading animation |
| 🔍 **LangSmith Tracing** | Observabilitas penuh untuk setiap request AI |

---

## 🖼️ Screenshot

### 💬 Chat AI
Tanya apa saja tentang materi kuliah, AI menjawab dengan detail.

![Chat AI](static/screenshots/chat.png)

---

### 📄 Upload Dokumen
Upload file PDF atau DOCX, lalu ringkas, buat quiz, atau tanya langsung ke AI.

![Upload Dokumen](static/screenshots/dokumen.png)

---

### 📝 Ringkasan Materi
AI merangkum isi dokumen menjadi poin-poin penting secara otomatis.

![Ringkasan Materi](static/screenshots/ringkasan.png)

---

### 🧪 Quiz Generator — Soal
AI membuat soal pilihan ganda dari dokumen yang diupload.

![Quiz Soal](static/screenshots/quiz_soal.png)

---

### 🧪 Quiz Generator — Hasil
Tampilkan skor dan pembahasan jawaban setelah quiz selesai.

![Quiz Hasil](static/screenshots/quiz_hasil.png)

---

### 💬 Chat dengan Konteks Dokumen
Tanya langsung tentang isi dokumen yang sedang aktif.

![Chat dengan Dokumen](static/screenshots/chat_dokumen.png)

---

### ℹ️ About
Informasi singkat tentang StudyMate AI Assistant.

![About](static/screenshots/about.png)

---

## 🛠️ Teknologi yang Digunakan

| Layer | Teknologi |
|---|---|
| **Backend** | Python Flask |
| **AI Workflow** | LangGraph (routing intent: Chat → Summary → Quiz) |
| **LLM** | LangChain `ChatOllama` — model **`gemma3:1b`** via Ollama (lokal) |
| **Prompting** | `SystemMessage`, `HumanMessage`, `AIMessage` |
| **Observabilitas** | LangSmith (tracing setiap request) |
| **Frontend** | HTML + CSS + JavaScript (tanpa framework) |
| **Parsing Dokumen** | `pdfplumber`, `python-docx` |

---

## 📁 Struktur Proyek

```
studymate/
│
├── app.py                  # Entry point Flask
├── agent.py                # LangGraph workflow & node AI
├── tools.py                # Utilitas tambahan
├── requirements.txt        # Daftar dependency
├── .env.example            # Contoh konfigurasi environment
├── README.md
│
├── templates/
│   └── index.html          # Halaman utama
│
├── static/
│   ├── style.css
│   ├── script.js
│   └── screenshots/        # Screenshot aplikasi
│       ├── chat.png
│       ├── dokumen.png
│       ├── ringkasan.png
│       ├── quiz_soal.png
│       ├── quiz_hasil.png
│       ├── chat_dokumen.png
│       └── about.png
│
├── uploads/                # Folder file yang diupload user
└── chat_history.json       # Riwayat percakapan (auto-generated)
```

---

## ✅ Prasyarat

Pastikan hal berikut sudah terpasang sebelum menjalankan aplikasi:

1. **Python 3.10+**
2. **Ollama** — sudah terinstall dan service sedang berjalan
3. **Model Gemma3:1b** — tersedia di Ollama lokal

---

## 🚀 Cara Menjalankan

### 1. Install & Setup Ollama

```bash
# Download model Gemma3:1b
ollama pull gemma3:1b

# Verifikasi model tersedia
ollama list
```

### 2. Masuk ke Folder Proyek

```bash
cd studymate
```

### 3. Buat Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 4. Install Dependency

```bash
pip install -r requirements.txt
```

### 5. Konfigurasi Environment

```bash
# Windows
copy .env.example .env

# Mac/Linux
cp .env.example .env
```

Isi file `.env` (minimal):

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=StudyMate AI
# LANGCHAIN_API_KEY=your_key_here  ← isi jika ingin LangSmith cloud tracing
```

### 6. Jalankan Aplikasi

```bash
python app.py
```

Buka browser dan akses: **http://127.0.0.1:5000**

---

## 📖 Cara Menggunakan

1. **Buka** `http://127.0.0.1:5000` di browser
2. **Chat AI** → ketik pertanyaan materi → tekan Enter atau klik **Kirim**
3. **Dokumen** → upload file PDF/DOC/DOCX → pilih **Buat Ringkasan**, **Buat Quiz**, atau **Tanya Dokumen**
4. **Ringkasan** → tempel teks materi secara manual → klik **Buat Ringkasan**
5. **Quiz** → tempel teks materi secara manual → klik **Buat Quiz** → jawab soal → lihat skor & pembahasan
6. Riwayat percakapan tersimpan otomatis di `chat_history.json`

---

## 🔄 Alur Kerja LangGraph

```
User Input
    │
    ▼
[analyze_intent]
    │
    ├──► chat     → Node Chat AI      → Response
    ├──► summary  → Node Ringkasan    → Response
    └──► quiz     → Node Quiz         → Response
                                           │
                                          END
```

Semua node menggunakan:
```python
ChatOllama(model="gemma3:1b", temperature=0.3)
```

> ⚠️ Proyek ini **tidak** menggunakan Tool Calling, `bind_tools()`, `tool_calls`, maupun `ToolNode`.

---

## 📦 Dependencies Utama

```
flask>=3.0.0
langchain>=0.3.0
langchain-community>=0.3.0
langchain-ollama>=0.2.0
langgraph>=0.2.0
langsmith>=0.1.0
pdfplumber>=0.11.0
python-docx>=1.1.0
python-dotenv>=1.0.0
```

---

## 📌 Catatan Penting

- Proyek ini **100% lokal** — tidak membutuhkan koneksi ke OpenAI atau cloud AI lainnya.
- Semua inferensi dilakukan oleh **Ollama** yang berjalan di mesin sendiri.
- Pastikan Ollama sudah aktif **sebelum** menjalankan `python app.py`.
- Dokumen yang diupload (PDF/DOCX) akan dibaca sebagai konteks oleh AI untuk ringkasan, quiz, dan tanya-jawab.

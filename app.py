import json
import os
from typing import Dict, List

from flask import Flask, jsonify, render_template, request

from agent import run_agent, run_agent_full


app = Flask(__name__)

CHAT_HISTORY_FILE = "chat_history.json"
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def _load_chat_history() -> List[Dict[str, str]]:
    if not os.path.exists(CHAT_HISTORY_FILE):
        return []
    try:
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def _save_chat_history(history: List[Dict[str, str]]) -> None:
    with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _extract_text_from_file(filepath: str) -> str:
    """Ekstrak teks dari file PDF atau DOCX."""
    ext = filepath.rsplit(".", 1)[1].lower()

    if ext == "pdf":
        try:
            import pdfplumber
            text_parts = []
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            return "\n".join(text_parts).strip()
        except Exception as e:
            raise ValueError(f"Gagal membaca PDF: {e}")

    elif ext in ("doc", "docx"):
        try:
            import docx
            doc = docx.Document(filepath)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n".join(paragraphs).strip()
        except Exception as e:
            raise ValueError(f"Gagal membaca DOCX: {e}")

    raise ValueError(f"Format file tidak didukung: {ext}")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    document_context = (data.get("document_context") or "").strip()
    forced_intent = (data.get("forced_intent") or "").strip()

    if not message:
        return jsonify({"reply": "Pesan kosong."}), 400

    history = _load_chat_history()

    reply = run_agent(message, history, document_context=document_context, forced_intent=forced_intent)

    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": reply})

    _save_chat_history(history)

    return jsonify({"reply": reply})


@app.route("/api/quiz", methods=["POST"])
def api_quiz():
    """Endpoint khusus quiz interaktif: mengembalikan soal pilihan ganda
    dalam format JSON terstruktur (bukan teks bebas), supaya bisa dirender
    sebagai pilihan jawaban yang bisa diklik di frontend."""
    data = request.get_json(silent=True) or {}
    material = (data.get("material") or "").strip()
    document_context = (data.get("document_context") or "").strip()

    text_source = material or document_context
    if not text_source:
        return jsonify({"error": "Materi atau dokumen kosong."}), 400

    result = run_agent_full(
        text_source,
        chat_history=[],
        document_context=document_context,
        forced_intent="quiz",
    )

    quiz_data = result.get("quiz_data")

    if not quiz_data or "questions" not in quiz_data or not quiz_data["questions"]:
        return jsonify({"error": "Gagal membuat soal dari materi ini. Coba lagi atau gunakan materi yang lebih lengkap."}), 422

    return jsonify({"questions": quiz_data["questions"]})


@app.route("/api/upload", methods=["POST"])
def api_upload():
    if "file" not in request.files:
        return jsonify({"error": "Tidak ada file yang diunggah."}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "Nama file kosong."}), 400

    if not _allowed_file(file.filename):
        return jsonify({"error": "Format file tidak didukung. Gunakan PDF, DOC, atau DOCX."}), 400

    # Simpan file sementara
    filename = file.filename
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    try:
        text = _extract_text_from_file(filepath)
    except ValueError as e:
        os.remove(filepath)
        return jsonify({"error": str(e)}), 422

    if not text:
        os.remove(filepath)
        return jsonify({"error": "Dokumen tidak mengandung teks yang dapat dibaca."}), 422

    # Hapus file setelah teks diekstrak (tidak perlu disimpan permanen)
    os.remove(filepath)

    # Batasi panjang teks agar tidak membebani LLM (max ~50000 karakter / ~12500 token)
    MAX_CHARS = 50000
    truncated = False
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]
        truncated = True

    return jsonify({
        "text": text,
        "filename": filename,
        "char_count": len(text),
        "truncated": truncated,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)

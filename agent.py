import json
import os
from typing import Dict, Literal, TypedDict, List, Any

from dotenv import load_dotenv

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from langgraph.graph import StateGraph, END


load_dotenv()


# =========================
# LLM (WAJIB)
# =========================
llm = ChatOllama(
    model="gemma3:1b",
    temperature=0.3,
)


# =========================
# Konstanta sistem
# =========================
SYSTEM_PROMPT_BASE = """
Kamu adalah StudyMate AI Assistant.

Tugas:
- Membantu mahasiswa memahami materi kuliah
- Respon dalam Bahasa Indonesia
- Jawaban jelas, terstruktur, dan mudah dipahami

Aturan:
- Jangan menyebut menggunakan tool atau melakukan tool-calling.
- Jika informasi tidak cukup, tanyakan klarifikasi singkat.
""".strip()


INTENT_PROMPT = """
Kamu adalah router intent untuk StudyMate.

Kamu akan menerima input pengguna.
Tentukan jenis permintaan berikut (pilih salah satu):
- chat: pengguna meminta penjelasan materi, bertanya konsep, atau bantuan belajar umum
- summary: pengguna meminta ringkasan, rangkuman, TL;DR, atau meringkas teks
- quiz: pengguna meminta soal, latihan soal, kuis, atau pertanyaan untuk menguji pemahaman

Keluaran WAJIB format JSON saja dengan skema:
{
  "intent": "chat" | "summary" | "quiz",
  "reason": "..." 
}

Jangan ada teks lain selain JSON.
""".strip()


SUMMARY_SYSTEM_PROMPT = """
Kamu adalah asisten ringkasan materi.

Buat ringkasan dari teks berikut dengan:
- Poin-poin utama (bullet)
- Sertakan definisi penting
- Jika ada istilah, jelaskan singkat
- Gunakan Bahasa Indonesia

Output jangan panjang, fokus pada inti.
""".strip()


QUIZ_SYSTEM_PROMPT = """
Kamu adalah pembuat soal pilihan ganda untuk latihan mahasiswa.

Buat TEPAT 5 soal pilihan ganda dari materi berikut.
Aturan:
- Setiap soal punya 4 pilihan jawaban (A, B, C, D)
- Hanya ada SATU jawaban yang benar per soal
- Bahasa Indonesia
- Soal harus berdasarkan materi yang diberikan

Keluaran WAJIB berupa JSON saja, tanpa teks lain, tanpa markdown code block, dengan skema PERSIS seperti ini:
{
  "questions": [
    {
      "question": "teks soal di sini",
      "options": {
        "A": "isi pilihan A",
        "B": "isi pilihan B",
        "C": "isi pilihan C",
        "D": "isi pilihan D"
      },
      "correct_answer": "A",
      "explanation": "penjelasan singkat kenapa jawaban itu benar"
    }
  ]
}

PENTING: Keluarkan HANYA JSON valid, tidak ada teks pembuka/penutup, tidak ada ```json.
""".strip()


def _parse_quiz_json(raw_text: str) -> Dict[str, Any] | None:
    """Parse output LLM menjadi struktur quiz JSON. Mencoba ekstrak JSON walau
    LLM menambahkan teks/markdown di sekitarnya."""
    text = raw_text.strip()

    # Hilangkan markdown code fence jika ada
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    # Coba parse langsung
    try:
        data = json.loads(text)
        if isinstance(data, dict) and "questions" in data:
            return data
    except Exception:
        pass

    # Coba cari blok JSON pertama dengan regex sederhana (dari { pertama sampai } terakhir)
    import re
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            if isinstance(data, dict) and "questions" in data:
                return data
        except Exception:
            pass

    return None


# =========================
# State LangGraph
# =========================
class AgentState(TypedDict):
    user_input: str
    intent: Literal["chat", "summary", "quiz"] | None
    forced_intent: Literal["chat", "summary", "quiz"] | None  # bypass routing LLM
    material: str | None
    document_context: str | None
    response: str | None
    quiz_data: Dict[str, Any] | None


def _extract_material_if_present(user_input: str) -> str | None:
    """Ekstrak materi jika user menempel teks.

    Karena requirement UI memerlukan mode Ringkasan/Quiz, tetapi endpoint bisa menerima teks tambahan.
    Strategi sederhana: jika input panjang (heuristik) atau mengandung label, anggap sebagai materi.
    """
    normalized = user_input.strip()
    if not normalized:
        return None

    lowered = normalized.lower()
    # Heuristik label umum
    for key in ["materi:", "teks:", "ringkas:", "bahan:", "soal:"]:
        if key in lowered:
            idx = lowered.index(key)
            return normalized[idx + len(key):].strip() or None

    # Jika sangat panjang, kemungkinan materi
    if len(normalized) >= 300:
        return normalized

    return None


def _build_context_prompt(document_context: str | None) -> str:
    """Buat tambahan prompt jika ada dokumen yang di-upload."""
    if not document_context:
        return ""
    return f"""

--- KONTEKS DOKUMEN YANG DIUNGGAH PENGGUNA ---
{document_context}
--- AKHIR KONTEKS DOKUMEN ---

Gunakan konteks dokumen di atas sebagai sumber utama untuk menjawab pertanyaan, membuat ringkasan, atau membuat soal. Jika pertanyaan pengguna tidak berkaitan langsung dengan dokumen, tetap jawab dengan pengetahuanmu.
""".strip()


def analyze_intent_node(state: AgentState) -> Dict[str, Any]:
    user_input = state["user_input"]
    forced_intent = state.get("forced_intent")

    # Jika forced_intent di-set dari UI (panel Quiz/Ringkasan), langsung pakai tanpa tanya LLM
    if forced_intent in {"chat", "summary", "quiz"}:
        material = state.get("material") or _extract_material_if_present(user_input)
        document_context = state.get("document_context")
        if document_context and not material:
            material = document_context
        return {"intent": forced_intent, "material": material}

    material = _extract_material_if_present(user_input)

    # Jika ada dokumen, materi bisa dari dokumen
    document_context = state.get("document_context")
    if document_context and not material:
        material = document_context

    messages = [
        SystemMessage(content=SYSTEM_PROMPT_BASE),
        SystemMessage(content=INTENT_PROMPT),
        HumanMessage(content=user_input),
    ]
    resp = llm.invoke(messages)

    # resp.content harus JSON
    raw = resp.content.strip()
    intent: Literal["chat", "summary", "quiz"]

    try:
        data = json.loads(raw)
        intent = data.get("intent")
        if intent not in {"chat", "summary", "quiz"}:
            intent = "chat"  # fallback
    except Exception:
        # fallback heuristik
        l = user_input.lower()
        if "ringkas" in l or "rangkuman" in l or "ringkasan" in l or "tldr" in l:
            intent = "summary"
        elif "soal" in l or "kuis" in l or "latihan" in l or "pertanyaan" in l:
            intent = "quiz"
        else:
            intent = "chat"

    return {
        "intent": intent,
        "material": material,
    }


def chat_node(state: AgentState) -> Dict[str, Any]:
    user_input = state["user_input"]
    document_context = state.get("document_context")

    context_addition = _build_context_prompt(document_context)
    system = SYSTEM_PROMPT_BASE + "\n\nKonteks: Jawablah pertanyaan pengguna dengan runtut."
    if context_addition:
        system += "\n\n" + context_addition

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=user_input),
    ]
    resp = llm.invoke(messages)

    return {"response": resp.content}


def summary_node(state: AgentState) -> Dict[str, Any]:
    user_input = state["user_input"]
    material = state.get("material")
    document_context = state.get("document_context")

    # Prioritas: dokumen > material dari input > user_input
    if document_context:
        text = document_context
    elif material:
        text = material
    else:
        text = user_input

    context_addition = _build_context_prompt(document_context) if not document_context else ""
    system = SYSTEM_PROMPT_BASE + "\n\n" + SUMMARY_SYSTEM_PROMPT
    if context_addition:
        system += "\n\n" + context_addition

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=text),
    ]
    resp = llm.invoke(messages)

    return {"response": resp.content}


def quiz_node(state: AgentState) -> Dict[str, Any]:
    user_input = state["user_input"]
    material = state.get("material")
    document_context = state.get("document_context")

    # Prioritas: dokumen > material dari input > user_input
    if document_context:
        text = document_context
    elif material:
        text = material
    else:
        text = user_input

    context_addition = _build_context_prompt(document_context) if not document_context else ""
    system = SYSTEM_PROMPT_BASE + "\n\n" + QUIZ_SYSTEM_PROMPT
    if context_addition:
        system += "\n\n" + context_addition

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=text),
    ]
    resp = llm.invoke(messages)

    quiz_data = _parse_quiz_json(resp.content)

    if quiz_data is None:
        # Fallback: LLM gagal menghasilkan JSON valid yang bisa diparse
        return {
            "response": "Maaf, StudyMate gagal membuat soal pilihan ganda dari materi ini. Coba lagi atau gunakan materi yang lebih jelas.",
            "quiz_data": None,
        }

    return {
        "response": resp.content,
        "quiz_data": quiz_data,
    }


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("analyze_intent", analyze_intent_node)
    graph.add_node("chat", chat_node)
    graph.add_node("summary", summary_node)
    graph.add_node("quiz", quiz_node)

    graph.set_entry_point("analyze_intent")

    # Conditional routing: sesuai requirement
    def route(state: AgentState) -> str:
        intent = state.get("intent")
        if intent == "summary":
            return "summary"
        if intent == "quiz":
            return "quiz"
        return "chat"

    graph.add_conditional_edges(
        "analyze_intent",
        route,
        {
            "chat": "chat",
            "summary": "summary",
            "quiz": "quiz",
        },
    )

    graph.add_edge("chat", END)
    graph.add_edge("summary", END)
    graph.add_edge("quiz", END)

    return graph.compile()


app_graph = build_graph()


def run_agent(user_input: str, chat_history: List[Dict[str, str]], document_context: str = "", forced_intent: str = "") -> str:
    """Menjalankan workflow LangGraph.

    chat_history dipakai untuk konteks chat. Untuk summary/quiz, tetap pakai input pengguna.
    document_context adalah teks yang diekstrak dari dokumen yang di-upload pengguna.
    forced_intent: jika diisi ("summary"/"quiz"/"chat"), bypass routing LLM — langsung ke node yang sesuai.
    """
    result = run_agent_full(user_input, chat_history, document_context=document_context, forced_intent=forced_intent)
    return result["response"]


def run_agent_full(user_input: str, chat_history: List[Dict[str, str]], document_context: str = "", forced_intent: str = "") -> Dict[str, Any]:
    """Sama seperti run_agent, tapi mengembalikan dict lengkap termasuk quiz_data
    (untuk endpoint quiz interaktif). Dipakai oleh /api/quiz.
    """

    valid_intents = {"chat", "summary", "quiz"}
    state: AgentState = {
        "user_input": user_input,
        "intent": None,
        "forced_intent": forced_intent if forced_intent in valid_intents else None,
        "material": None,
        "document_context": document_context or None,
        "response": None,
        "quiz_data": None,
    }

    result = app_graph.invoke(state)
    return {
        "response": result.get("response") or "Maaf, terjadi kesalahan menghasilkan jawaban.",
        "quiz_data": result.get("quiz_data"),
        "intent": result.get("intent"),
    }

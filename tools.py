import json
import os
from datetime import datetime
from langchain_core.tools import tool

TASKS_FILE = "tasks.json"


def _load_tasks():
    if not os.path.exists(TASKS_FILE):
        return []
    with open(TASKS_FILE, "r") as f:
        return json.load(f)


def _save_tasks(tasks):
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2)


@tool
def add_task(judul: str, deadline: str = "tidak ditentukan") -> str:
    """Menambahkan tugas baru. Gunakan ini ketika user minta menambahkan/mencatat tugas baru.
    judul: nama/deskripsi tugas.
    deadline: kapan deadline tugas (boleh kosong jika tidak disebutkan)."""
    tasks = _load_tasks()
    new_id = (max([t["id"] for t in tasks]) + 1) if tasks else 1
    tasks.append({
        "id": new_id,
        "judul": judul,
        "deadline": deadline,
        "selesai": False,
        "dibuat_pada": datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    _save_tasks(tasks)
    return f"Tugas '{judul}' berhasil ditambahkan dengan deadline {deadline}. (ID: {new_id})"


@tool
def list_tasks() -> str:
    """Menampilkan semua daftar tugas yang ada, baik yang sudah maupun belum selesai.
    Gunakan ini ketika user minta melihat/menampilkan daftar tugas."""
    tasks = _load_tasks()
    if not tasks:
        return "Belum ada tugas yang tercatat."
    hasil = []
    for t in tasks:
        status = "✅ Selesai" if t["selesai"] else "⏳ Belum selesai"
        hasil.append(f"[ID {t['id']}] {t['judul']} | Deadline: {t['deadline']} | {status}")
    return "\n".join(hasil)


@tool
def complete_task(task_id: int) -> str:
    """Menandai sebuah tugas sebagai sudah selesai berdasarkan ID tugas.
    task_id: nomor ID tugas yang ingin ditandai selesai."""
    tasks = _load_tasks()
    for t in tasks:
        if t["id"] == task_id:
            t["selesai"] = True
            _save_tasks(tasks)
            return f"Tugas '{t['judul']}' (ID {task_id}) ditandai sebagai selesai."
    return f"Tugas dengan ID {task_id} tidak ditemukan."


@tool
def delete_task(task_id: int) -> str:
    """Menghapus tugas berdasarkan ID tugas.
    task_id: nomor ID tugas yang ingin dihapus."""
    tasks = _load_tasks()
    new_tasks = [t for t in tasks if t["id"] != task_id]
    if len(new_tasks) == len(tasks):
        return f"Tugas dengan ID {task_id} tidak ditemukan."
    _save_tasks(new_tasks)
    return f"Tugas dengan ID {task_id} berhasil dihapus."


all_tools = [add_task, list_tasks, complete_task, delete_task]
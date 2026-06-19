# TODO - StudyMate AI Assistant

- [ ] Plan sesuai requirement: Full stack Flask + modern UI (sidebar, dark theme, responsive, loading)
- [x] Implement backend sesuai workflow LangGraph (Analyze intent -> Chat/Summary/Quiz nodes)
- [x] Gunakan ChatOllama model=gemma3:1b temperature=0.3 di semua node
- [ ] Hindari Tool Calling / bind_tools / tool_calls / ToolNode
- [ ] Pastikan komunikasi langsung lewat model.invoke() dengan System/Human messages
- [ ] Implement riwayat chat tersimpan selama aplikasi berjalan (memory + chat_history.json)
- [ ] Integrasi LangSmith tracing: LANGCHAIN_TRACING_V2=true LANGCHAIN_PROJECT=StudyMate AI
- [x] Update requirements.txt versi terbaru & README.md lengkap
- [ ] Update index.html, style.css, script.js sesuai UI/UX ChatGPT-like
- [ ] Pastikan bisa dijalankan: python app.py dan akses http://127.0.0.1:5000


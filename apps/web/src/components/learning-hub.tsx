"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest } from "../lib/api";

type Mode = "library" | "tutor" | "flashcards" | "planner";
type StudyDocument = { id: number; filename: string; file_type: string; character_count: number; processing_status: string; processing_error?: string };
type Flashcard = { id: number; document_id: number; question: string; answer: string; interval_days: number };
type PlanTask = { id: number; day_number: number; title: string; description: string; estimated_minutes: number; completed: boolean };
type TutorAnswer = { answer: string; key_points: string[]; sources: string[] };

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const titles: Record<Mode, string> = {
  library: "Your study library",
  tutor: "Ask your AI tutor",
  flashcards: "Active recall",
  planner: "Your study plan",
};

export function LearningHub({ mode }: { mode: Mode }) {
  const [documents, setDocuments] = useState<StudyDocument[]>([]);
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [tasks, setTasks] = useState<PlanTask[]>([]);
  const [selectedDoc, setSelectedDoc] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<TutorAnswer | null>(null);
  const [goal, setGoal] = useState("");
  const [days, setDays] = useState(7);
  const [minutes, setMinutes] = useState(30);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revealed, setRevealed] = useState<number[]>([]);

  async function loadData() {
    if (mode === "library" || mode === "tutor" || mode === "flashcards" || mode === "planner") {
      const docs = await apiRequest<StudyDocument[]>("/documents");
      setDocuments(docs);
      if (!selectedDoc && docs.length) setSelectedDoc(String(docs[0].id));
    }
    if (mode === "flashcards") setCards(await apiRequest<Flashcard[]>("/flashcards"));
    if (mode === "planner") setTasks(await apiRequest<PlanTask[]>("/study-plan"));
  }

  useEffect(() => {
    loadData().catch((err) => setError(err instanceof Error ? err.message : "Could not load your workspace."));
    // Reload when switching workspace sections.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode]);

  useEffect(() => {\n    if (mode !== "library") return;\n    const timer = window.setInterval(() => {\n      apiRequest<StudyDocument[]>("/documents").then(setDocuments).catch(() => undefined);\n    }, 4000);\n    return () => window.clearInterval(timer);\n  }, [mode]);\n\n  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("study-file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const data = new FormData(); data.append("file", file);
      const response = await fetch(`${API_BASE}/documents`, { method: "POST", credentials: "include", body: data });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.detail || "Upload failed.");
      }
      const uploaded = await response.json() as StudyDocument;\n      setNotice(uploaded.processing_status === "queued" ? "Scanned PDF uploaded. OCR is processing it in the background." : "Your study material is ready.");
      input.value = "";
      await loadData();
    } catch (err) { setError(err instanceof Error ? err.message : "Upload failed."); }
    finally { setBusy(false); }
  }

  async function removeDocument(id: number) {
    setError(""); setNotice("");
    try {
      await apiRequest<void>(`/documents/${id}`, { method: "DELETE" });
      setNotice("Document deleted."); await loadData();
    } catch (err) { setError(err instanceof Error ? err.message : "Could not delete document."); }
  }

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setAnswer(null);
    try {
      const result = await apiRequest<TutorAnswer>("/tutor/ask", {
        method: "POST", body: JSON.stringify({ question, document_ids: documents.map((doc) => doc.id) }),
      });
      setAnswer(result);
    } catch (err) { setError(err instanceof Error ? err.message : "Tutor request failed."); }
    finally { setBusy(false); }
  }

  async function makeCards(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!selectedDoc) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await apiRequest<{ created: number }>("/flashcards/generate", {
        method: "POST", body: JSON.stringify({ document_id: Number(selectedDoc), count: 8 }),
      });
      setNotice(`Created ${result.created} flashcards.`);
      setCards(await apiRequest<Flashcard[]>("/flashcards"));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not generate flashcards."); }
    finally { setBusy(false); }
  }

  async function reviewCard(id: number) {
    try {
      await apiRequest(`/flashcards/${id}/review?rating=4`, { method: "POST" });
      setNotice("Review saved. Your next review interval has been updated.");
      setCards(await apiRequest<Flashcard[]>("/flashcards"));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save review."); }
  }

  async function createPlan(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      const result = await apiRequest<{ tasks: PlanTask[] }>("/study-plan/generate", {
        method: "POST", body: JSON.stringify({ goal: goal || null, days, minutes_per_day: minutes }),
      });
      setTasks(result.tasks); setNotice("Your study plan has been created.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create your plan."); }
    finally { setBusy(false); }
  }

  async function completeTask(id: number) {
    try {
      await apiRequest(`/study-plan/${id}/complete`, { method: "POST" });
      setTasks((current) => current.map((task) => task.id === id ? { ...task, completed: true } : task));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not update task."); }
  }

  return (
    <main className="learning-shell">
      <header className="learning-top"><Link href="/" className="learning-brand">✦ study<span>mate</span></Link><nav><Link href="/library">Library</Link><Link href="/tutor">AI Tutor</Link><Link href="/flashcards">Flashcards</Link><Link href="/planner">Planner</Link></nav></header>
      <section className="learning-content">
        <Link href="/" className="learning-back">← Dashboard</Link>
        <div className="eyebrow">YOUR PERSONAL LEARNING WORKSPACE</div>
        <h1>{titles[mode]}<span>.</span></h1>
        <p className="learning-subtitle">Your materials, learning tools and progress stay private to your account.</p>
        {error && <div className="learning-alert error" role="alert">{error}</div>}
        {notice && <div className="learning-alert success" role="status">{notice}</div>}

        {mode === "library" && <>
          <section className="learning-card">
            <h2>Add study material</h2><p>Upload notes to make them searchable by your study tools. PDF, DOCX, TXT and Markdown are supported.</p>
            <form className="learning-form upload-form" onSubmit={upload}><input name="study-file" type="file" accept=".pdf,.docx,.txt,.md" required /><button className="primary-button" disabled={busy}>{busy ? "Uploading…" : "Upload notes"}</button></form>
          </section>
          <section className="learning-card"><h2>Your documents <span className="count-pill">{documents.length}</span></h2>
            {documents.length === 0 ? <p className="empty-state">Your library is empty. Upload your first set of notes above.</p> : <div className="document-list">{documents.map((doc) => <div className="document-item" key={doc.id}><span className="document-icon">▤</span><div><strong>{doc.filename}</strong><small>{doc.file_type.toUpperCase()} · {doc.character_count.toLocaleString()} characters</small><span className={`processing-badge ${doc.processing_status}`}>{doc.processing_status === "ready" ? "Ready" : doc.processing_status === "running" ? "OCR in progress" : doc.processing_status === "queued" ? "OCR queued" : "Processing failed"}</span>{doc.processing_error && <small className="processing-error">{doc.processing_error}</small>}</div><button className="danger-link" onClick={() => removeDocument(doc.id)}>Delete</button></div>)}</div>}
          </section>
        </>}

        {mode === "tutor" && <>
          <section className="learning-card"><h2>Ask about your notes</h2><p>The tutor uses your uploaded study material as its source. It will tell you when your notes do not contain the answer.</p>
            {documents.length === 0 ? <p className="empty-state">Upload notes in <Link href="/library">My Library</Link> before asking a question.</p> : <form className="learning-form" onSubmit={ask}><label>Your question<textarea value={question} onChange={(e) => setQuestion(e.target.value)} minLength={3} maxLength={2000} required placeholder="Explain the key stages of photosynthesis…" /></label><small>Using {documents.length} of your documents</small><button className="primary-button" disabled={busy}>{busy ? "Thinking…" : "Ask AI tutor"}</button></form>}
          </section>
          {answer && <section className="learning-card answer-card"><h2>StudyMate says</h2><p className="answer-text">{answer.answer}</p>{answer.key_points?.length > 0 && <><h3>Key points</h3><ul>{answer.key_points.map((point, i) => <li key={i}>{point}</li>)}</ul></>}<small>Sources: {(answer.sources || []).join(", ")}</small></section>}
        </>}

        {mode === "flashcards" && <>
          <section className="learning-card"><h2>Generate from your notes</h2><p>Turn one of your documents into short question-and-answer cards.</p>{documents.length === 0 ? <p className="empty-state">Upload notes in <Link href="/library">My Library</Link> to create flashcards.</p> : <form className="learning-form inline-form" onSubmit={makeCards}><label>Choose a document<select value={selectedDoc} onChange={(e) => setSelectedDoc(e.target.value)}>{documents.map((doc) => <option value={doc.id} key={doc.id}>{doc.filename}</option>)}</select></label><button className="primary-button" disabled={busy}>{busy ? "Creating…" : "Generate 8 cards"}</button></form>}</section>
          <section className="learning-card"><h2>Your flashcards <span className="count-pill">{cards.length}</span></h2>{cards.length === 0 ? <p className="empty-state">No flashcards yet. Generate a set from your notes above.</p> : <div className="flashcard-grid">{cards.map((card) => <article className="flashcard" key={card.id}><span className="card-label">QUESTION</span><h3>{card.question}</h3>{revealed.includes(card.id) ? <div className="card-answer"><span className="card-label">ANSWER</span><p>{card.answer}</p><button className="text-button" onClick={() => reviewCard(card.id)}>I remembered this · Review</button></div> : <button className="reveal-button" onClick={() => setRevealed((ids) => [...ids, card.id])}>Reveal answer</button>}</article>)}</div>}</section>
        </>}

        {mode === "planner" && <>
          <section className="learning-card"><h2>Build a realistic plan</h2><p>Your plan uses your learning goal and uploaded materials to create daily study sessions.</p><form className="learning-form plan-form" onSubmit={createPlan}><label>What are you working towards?<input value={goal} onChange={(e) => setGoal(e.target.value)} maxLength={500} placeholder="e.g. Prepare for my biology exam" /></label><div className="plan-options"><label>Days<select value={days} onChange={(e) => setDays(Number(e.target.value))}>{[3,5,7,10,14].map((n) => <option key={n} value={n}>{n} days</option>)}</select></label><label>Minutes per day<select value={minutes} onChange={(e) => setMinutes(Number(e.target.value))}>{[15,25,30,45,60,90].map((n) => <option key={n} value={n}>{n} min</option>)}</select></label></div><button className="primary-button" disabled={busy}>{busy ? "Building plan…" : "Create my study plan"}</button></form></section>
          <section className="learning-card"><h2>Your plan <span className="count-pill">{tasks.length} sessions</span></h2>{tasks.length === 0 ? <p className="empty-state">Create a plan to get your next study steps.</p> : <div className="plan-list">{tasks.map((task) => <div className="plan-item" key={task.id}><span className={task.completed ? "plan-day done" : "plan-day"}>{task.completed ? "✓" : `D${task.day_number}`}</span><div><strong>{task.title}</strong><p>{task.description}</p><small>{task.estimated_minutes} minutes</small></div>{!task.completed && <button className="text-button" onClick={() => completeTask(task.id)}>Complete</button>}</div>)}</div>}</section>
        </>}
      </section>
    </main>
  );
}

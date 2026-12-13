"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest } from "../lib/api";

type DocumentItem = { id: number; filename: string };
type QuizItem = { id: number; title: string; question_count: number };
type Question = { question: string; options: string[] };
type Result = { score: number; total: number; percentage: number; results: { correct: boolean; correct_index: number; explanation: string }[] };
type Analytics = { documents: number; flashcards: number; reviews_completed: number; cards_due: number; tasks_completed: number; tasks_total: number; quizzes_completed: number; quiz_accuracy: number; recent_attempts: { score: number; total: number; percentage: number; completed_at: string }[] };
type Recommendation = { key: string; title: string; description: string; reason: string; priority: number; minutes: number; href: string; action: string };
type AdaptivePlan = { quiz_accuracy: number | null; due_cards: number; open_tasks: number; recommendations: Recommendation[] };

export function QuizAnalytics({ mode }: { mode: "quizzes" | "analytics" }) {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [quizzes, setQuizzes] = useState<QuizItem[]>([]);
  const [selectedDoc, setSelectedDoc] = useState("");
  const [activeQuiz, setActiveQuiz] = useState<{ id: number; title: string; questions: Question[] } | null>(null);
  const [answers, setAnswers] = useState<number[]>([]);
  const [result, setResult] = useState<Result | null>(null);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);\n  const [adaptive, setAdaptive] = useState<AdaptivePlan | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    const load = async () => {
      if (mode === "quizzes") {
        const [documents, saved] = await Promise.all([apiRequest<DocumentItem[]>("/documents"), apiRequest<QuizItem[]>("/quizzes")]);
        setDocs(documents); setQuizzes(saved); if (documents.length) setSelectedDoc(String(documents[0].id));
      } else {\n        const [summary, plan] = await Promise.all([apiRequest<Analytics>("/analytics/summary"), apiRequest<AdaptivePlan>("/adaptive/recommendations")]);\n        setAnalytics(summary); setAdaptive(plan);\n      }
    };
    load().catch((e) => setError(e instanceof Error ? e.message : "Could not load this page."));
  }, [mode]);

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError(""); setNotice(""); setResult(null);
    try {
      const created = await apiRequest<{ id: number }>("/quizzes/generate", { method: "POST", body: JSON.stringify({ document_id: Number(selectedDoc), count: 5 }) });
      await loadQuiz(created.id);
      setQuizzes(await apiRequest<QuizItem[]>("/quizzes"));
      setNotice("Your practice quiz is ready.");
    } catch (e) { setError(e instanceof Error ? e.message : "Quiz generation failed."); }
    finally { setBusy(false); }
  }

  async function loadQuiz(id: number) {
    const quiz = await apiRequest<{ id: number; title: string; questions: Question[] }>(`/quizzes/${id}`);
    setActiveQuiz(quiz); setAnswers(Array(quiz.questions.length).fill(-1)); setResult(null);
  }

  async function submitQuiz() {
    if (!activeQuiz || answers.some((answer) => answer < 0)) { setError("Answer every question before submitting."); return; }
    setBusy(true); setError("");
    try {
      setResult(await apiRequest<Result>(`/quizzes/${activeQuiz.id}/attempts`, { method: "POST", body: JSON.stringify({ answers }) }));
    } catch (e) { setError(e instanceof Error ? e.message : "Could not submit your quiz."); }
    finally { setBusy(false); }
  }

  return <main className="learning-shell">
    <header className="learning-top"><Link href="/" className="learning-brand">✦ study<span>mate</span></Link><nav><Link href="/library">Library</Link><Link href="/tutor">AI Tutor</Link><Link href="/flashcards">Flashcards</Link><Link href="/planner">Planner</Link><Link href="/analytics">Analytics</Link></nav></header>
    <section className="learning-content"><Link href="/" className="learning-back">← Dashboard</Link><div className="eyebrow">YOUR PERSONAL LEARNING WORKSPACE</div>
      <h1>{mode === "quizzes" ? "Practice quizzes" : "Learning analytics"}<span>.</span></h1>
      <p className="learning-subtitle">{mode === "quizzes" ? "Turn your notes into scored practice and learn from every attempt." : "A private snapshot of your study activity and practice performance."}</p>
      {error && <div className="learning-alert error" role="alert">{error}</div>}{notice && <div className="learning-alert success" role="status">{notice}</div>}
      {mode === "quizzes" && <>
        <section className="learning-card"><h2>Generate a quiz</h2><p>Create a five-question multiple-choice quiz from one of your uploaded documents.</p>
          {docs.length ? <form className="learning-form inline-form" onSubmit={generate}><label>Study document<select value={selectedDoc} onChange={(e) => setSelectedDoc(e.target.value)}>{docs.map((d) => <option key={d.id} value={d.id}>{d.filename}</option>)}</select></label><button className="primary-button" disabled={busy}>{busy ? "Generating…" : "Generate quiz"}</button></form> : <p className="empty-state">Upload notes in <Link href="/library">your library</Link> first.</p>}
        </section>
        <section className="learning-card"><h2>Saved quizzes</h2>{quizzes.length ? <div className="document-list">{quizzes.map((q) => <div className="document-item" key={q.id}><span className="document-icon">✓</span><div><strong>{q.title}</strong><small>{q.question_count} questions</small></div><button className="text-button" onClick={() => loadQuiz(q.id)}>Take quiz</button></div>)}</div> : <p className="empty-state">Your generated quizzes will appear here.</p>}</section>
        {activeQuiz && <section className="learning-card"><h2>{activeQuiz.title}</h2>{activeQuiz.questions.map((q, i) => <div className="quiz-question" key={i}><h3>{i + 1}. {q.question}</h3>{q.options.map((option, j) => <label className="quiz-option" key={j}><input type="radio" name={`question-${i}`} checked={answers[i] === j} disabled={!!result} onChange={() => setAnswers((old) => old.map((v, index) => index === i ? j : v))} />{option}</label>)}{result && <p className={result.results[i].correct ? "quiz-feedback correct" : "quiz-feedback"}>{result.results[i].correct ? "Correct." : `Correct answer: ${q.options[result.results[i].correct_index]}. `}{result.results[i].explanation}</p>}</div>)}{!result ? <button className="primary-button" disabled={busy} onClick={submitQuiz}>{busy ? "Submitting…" : "Submit answers"}</button> : <div className="quiz-result"><strong>{result.score}/{result.total} · {result.percentage}%</strong><p>Your result has been saved to learning analytics.</p><button className="reveal-button" onClick={() => { setActiveQuiz(null); setResult(null); }}>Close review</button></div>}</section>}
      </>}
      {mode === "analytics" && analytics && <>
        <div className="stats-grid analytics-grid">{[["Documents",analytics.documents],["Flashcards",analytics.flashcards],["Reviews completed",analytics.reviews_completed],["Cards due",analytics.cards_due],["Quizzes taken",analytics.quizzes_completed],["Quiz accuracy",`${analytics.quiz_accuracy}%`],["Tasks completed",analytics.tasks_completed],["Planned tasks",analytics.tasks_total]].map(([label,value]) => <div className="stat-card" key={String(label)}><div><small>{label}</small><strong>{value}</strong></div></div>)}</div>
        <section className="learning-card adaptive-card"><div className="adaptive-heading"><div><span className="eyebrow">PERSONALIZED NEXT STEPS</span><h2>Your adaptive study plan</h2><p>Recommendations update as you review cards, complete tasks and submit quizzes.</p></div><span className="count-pill">Live insights</span></div>{adaptive && <><div className="adaptive-signals"><span>Quiz accuracy: <strong>{adaptive.quiz_accuracy === null ? "Not enough data" : `${adaptive.quiz_accuracy}%`}</strong></span><span>Cards due: <strong>{adaptive.due_cards}</strong></span><span>Open tasks: <strong>{adaptive.open_tasks}</strong></span></div><div className="adaptive-list">{adaptive.recommendations.map((item) => <article className="adaptive-item" key={item.key}><div className="adaptive-rank">{item.priority}</div><div className="adaptive-copy"><strong>{item.title}</strong><p>{item.description}</p><small>{item.reason} · About {item.minutes} min</small></div><Link className="text-button" href={item.href}>{item.action} →</Link></article>)}</div></>}</section>\n        <section className="learning-card"><h2>Recent quiz attempts</h2>{analytics.recent_attempts.length ? analytics.recent_attempts.map((attempt,i) => <div className="document-item" key={i}><span className="document-icon">◎</span><div><strong>{attempt.score} / {attempt.total} correct</strong><small>{new Date(attempt.completed_at).toLocaleString()}</small></div><span className="count-pill">{attempt.percentage}%</span></div>) : <p className="empty-state">Complete a practice quiz to see your scores here. <Link href="/quizzes">Start a quiz</Link>.</p>}</section>
      </>}
    </section>
  </main>;
}

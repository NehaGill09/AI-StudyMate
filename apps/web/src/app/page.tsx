"use client";

import { useEffect, useState } from "react";
import { AuthStatus } from "../components/auth-status";
import { apiRequest } from "../lib/api";
import {
  BookOpen, BrainCircuit, CalendarDays, ChartNoAxesCombined, CheckCircle2,
  ChevronRight, Clock3, FileText, Flame, GraduationCap, LayoutDashboard,
  Library, MessageCircle, Plus, Search, Sparkles, Target, UploadCloud
} from "lucide-react";

const apiBase = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
type ActivitySummary = { timezone: string; daily_goal: number; today_actions: number; current_streak: number; best_streak: number; active_days: number; reminder_enabled: boolean; reminder_time: string; reminder_due: boolean; week: { date: string; label: string; actions: number; goal_met: boolean; is_today: boolean }[] };

const tasks = [
  { title: "Review cell biology flashcards", detail: "Biology · 18 cards", time: "15 min", done: true },
  { title: "Complete calculus practice quiz", detail: "Mathematics · 12 questions", time: "25 min", done: false },
  { title: "Read chapter 04 summary", detail: "Physics · Motion", time: "20 min", done: false }
];

const subjects = [
  { name: "Biology", progress: 78, color: "mint", detail: "4 topics in progress" },
  { name: "Mathematics", progress: 64, color: "violet", detail: "6 topics in progress" },
  { name: "Physics", progress: 42, color: "orange", detail: "3 topics in progress" }
];

export default function Home() {
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [activeNav, setActiveNav] = useState("Overview");
  const [completed, setCompleted] = useState(tasks.filter((task) => task.done).length);
  const [query, setQuery] = useState("");
  const [activity, setActivity] = useState<ActivitySummary | null>(null);
  const [goalDraft, setGoalDraft] = useState("3");
  const [reminderEnabledDraft, setReminderEnabledDraft] = useState(false);
  const [reminderTimeDraft, setReminderTimeDraft] = useState("18:00");
  const [preferencesSaving, setPreferencesSaving] = useState(false);
  const [preferencesMessage, setPreferencesMessage] = useState("");

  useEffect(() => {
    let alive = true;
    fetch(`${apiBase}/health`)
      .then((response) => { if (!response.ok) throw new Error("API unavailable"); return response.json(); })
      .then(() => { if (alive) setApiStatus("online"); })
      .catch(() => { if (alive) setApiStatus("offline"); });
    apiRequest<ActivitySummary>("/analytics/activity").then((data) => { if (alive) { setActivity(data); setGoalDraft(String(data.daily_goal)); setReminderEnabledDraft(data.reminder_enabled); setReminderTimeDraft(data.reminder_time); } }).catch(() => undefined);
    return () => { alive = false; };
  }, []);

  async function saveStudyPreferences() {
    const goal = Number(goalDraft);
    if (!Number.isInteger(goal) || goal < 1 || goal > 20) { setPreferencesMessage("Choose a daily goal between 1 and 20 actions."); return; }
    setPreferencesSaving(true); setPreferencesMessage("");
    try {
      await apiRequest("/users/me/study-preferences", { method: "PUT", body: JSON.stringify({ daily_goal_actions: goal, reminder_enabled: reminderEnabledDraft, reminder_time: reminderTimeDraft }) });
      const updated = await apiRequest<ActivitySummary>("/analytics/activity");
      setActivity(updated); setPreferencesMessage("Your study preferences are saved.");
    } catch (error) { setPreferencesMessage(error instanceof Error ? error.message : "Could not save preferences."); }
    finally { setPreferencesSaving(false); }
  }

  const navItems = [
    { label: "Overview", icon: LayoutDashboard, href: "/" },
    { label: "My Library", icon: Library, href: "/library" },
    { label: "AI Tutor", icon: MessageCircle, href: "/tutor" },
    { label: "Flashcards", icon: BrainCircuit, href: "/flashcards" },
    { label: "Study Planner", icon: CalendarDays, href: "/planner" },
    { label: "Quizzes", icon: CheckCircle2, href: "/quizzes" },
    { label: "Analytics", icon: ChartNoAxesCombined, href: "/analytics" }
  ];

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#"><span className="brand-mark"><GraduationCap size={21}/></span><span>study<span className="brand-accent">mate</span><small>YOUR AI LEARNING SPACE</small></span></a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="nav-list" aria-label="Main navigation">
          {navItems.map(({ label, icon: Icon, href }) => <a key={label} href={href} className={`nav-link ${activeNav === label ? "active" : ""}`}><Icon size={18}/><span>{label}</span>{label === "AI Tutor" && <span className="nav-new">AI</span>}</a>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="upgrade-card"><span className="upgrade-icon"><Sparkles size={17}/></span><strong>Make learning click.</strong><p>Your personal study companion is getting ready.</p><button onClick={() => setActiveNav("AI Tutor")}>Explore AI Tutor <ChevronRight size={14}/></button></div>
          <div className="profile-row"><div className="avatar">S</div><div><strong>Student workspace</strong><small>Free plan · Local preview</small></div><span className="profile-dots">···</span></div>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">Workspace <ChevronRight size={14}/> <strong>{activeNav}</strong></div>
          <div className="top-actions"><div className="api-indicator"><span className={`status-dot ${apiStatus}`}/>{apiStatus === "checking" ? "Connecting" : apiStatus === "online" ? "API connected" : "Preview mode"}</div><AuthStatus /><button className="icon-button" aria-label="Search"><Search size={18}/></button><div className="avatar small">S</div></div>
        </header>

        <div className="content">
          <section className="welcome-row"><div><div className="eyebrow"><Sparkles size={14}/> YOUR LEARNING JOURNEY</div><h1>Make today <span>count.</span></h1><p>A little progress each day adds up to big results.</p></div><button className="primary-button" onClick={() => { window.location.href = "/library"; }}><Plus size={17}/> Add study material</button></section>

          <section className="hero-card">
            <div className="hero-copy"><div className="hero-kicker"><span className="sparkle-dot"/> YOUR DAILY MOMENTUM</div><h2>Small steps.<br/><em>Brilliant results.</em></h2><p>You’re building a learning habit. Keep your focus and let’s make this session count.</p><button className="hero-button" onClick={() => { window.location.href = "/planner"; }}>View today’s plan <ChevronRight size={16}/></button></div>
            <div className="hero-art" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="book-illustration"><BookOpen size={76} strokeWidth={1.15}/><Sparkles className="book-spark" size={25}/></div><div className="float-tag tag-top"><Flame size={15}/> {activity ? `${activity.current_streak} day streak` : "Build a streak"}</div><div className="float-tag tag-bottom"><Target size={15}/> Stay curious</div></div>
          </section>

          <section className="stats-grid" aria-label="Study statistics">
            <article className="stat-card"><span className="stat-icon lilac"><Clock3 size={19}/></span><div><small>Today’s actions</small><strong>{activity ? `${activity.today_actions}/${activity.daily_goal}` : "—"}</strong><span className="stat-note">Daily study goal</span></div></article>
            <article className="stat-card"><span className="stat-icon peach"><Flame size={19}/></span><div><small>Current streak</small><strong>{activity ? `${activity.current_streak} days` : "—"}</strong><span className="stat-note">{activity ? `Best: ${activity.best_streak} days` : "Keep showing up"}</span></div></article>
            <article className="stat-card"><span className="stat-icon aqua"><CheckCircle2 size={19}/></span><div><small>Active days</small><strong>{activity ? activity.active_days : "—"}</strong><span className="stat-note">Since you started</span></div></article>
            <article className="stat-card"><span className="stat-icon butter"><Target size={19}/></span><div><small>Best streak</small><strong>{activity ? `${activity.best_streak} days` : "—"}</strong><span className="stat-note">Personal record</span></div></article>
          </section>

          {activity && <section className="daily-goal-card"><div className="daily-goal-heading"><div><div className="eyebrow">YOUR DAILY MOMENTUM</div><h3>Your daily study goal</h3><p>{activity.today_actions >= activity.daily_goal ? "Daily goal complete — great work." : `${activity.daily_goal - activity.today_actions} more ${activity.daily_goal - activity.today_actions === 1 ? "action" : "actions"} to reach today’s goal.`}</p></div><strong>{Math.min(100, Math.round(activity.today_actions / activity.daily_goal * 100))}%</strong></div><div className="daily-goal-track"><span style={{width: `${Math.min(100, activity.today_actions / activity.daily_goal * 100)}%`}}/></div><div className="activity-week" aria-label="Last seven days of study activity">{activity.week.map((day) => <div className={`activity-day ${day.goal_met ? "goal-met" : ""} ${day.is_today ? "today" : ""}`} key={day.date} title={`${day.date}: ${day.actions} study actions`}><span>{day.label}</span><i>{day.actions || "·"}</i></div>)}</div><div className="study-preferences"><label>Daily action goal<input type="number" min="1" max="20" value={goalDraft} onChange={(event) => setGoalDraft(event.target.value)}/></label><label className="reminder-toggle"><input type="checkbox" checked={reminderEnabledDraft} onChange={(event) => setReminderEnabledDraft(event.target.checked)}/> Enable in-app reminder</label><label>Reminder time<input type="time" value={reminderTimeDraft} onChange={(event) => setReminderTimeDraft(event.target.value)} disabled={!reminderEnabledDraft}/></label><button className="primary-button" onClick={saveStudyPreferences} disabled={preferencesSaving}>{preferencesSaving ? "Saving…" : "Save preferences"}</button>{preferencesMessage && <span className="preferences-message" role="status">{preferencesMessage}</span>}</div>{activity.reminder_due && <div className="study-reminder" role="status"><strong>Time for a study check-in.</strong><span>You’re at {activity.today_actions} of {activity.daily_goal} actions today. A quick review can keep your streak moving.</span></div>}</section>}

          <div className="section-grid">
            <section className="panel-card"><div className="panel-heading"><div><h3>Today’s focus</h3><p>Your next best steps</p></div><button className="text-button" onClick={() => setActiveNav("Study Planner")}>View plan <ChevronRight size={14}/></button></div><div className="task-list">{tasks.map((task) => <button className="task-row" key={task.title} onClick={() => setCompleted((value) => Math.min(3, value + (task.done ? 0 : 1)))}><span className={`task-check ${task.done ? "checked" : ""}`}>{task.done && <CheckCircle2 size={16}/>}</span><span className="task-info"><strong>{task.title}</strong><small>{task.detail}</small></span><span className="task-time">{task.time}</span></button>)}</div><div className="task-footer"><span>{completed} of 3 tasks completed</span><div className="mini-progress"><span style={{width:`${(completed/3)*100}%`}}/></div></div></section>

            <section className="panel-card"><div className="panel-heading"><div><h3>Subject progress</h3><p>Keep your learning balanced</p></div><button className="more-button" aria-label="More options">···</button></div><div className="subject-list">{subjects.map((subject) => <div className="subject-row" key={subject.name}><div className={`subject-icon ${subject.color}`}>{subject.name === "Biology" ? <Sparkles size={17}/> : subject.name === "Mathematics" ? <ChartNoAxesCombined size={17}/> : <Target size={17}/>}</div><div className="subject-main"><div className="subject-meta"><strong>{subject.name}</strong><b>{subject.progress}%</b></div><div className="progress-track"><span className={subject.color} style={{width:`${subject.progress}%`}}/></div><small>{subject.detail}</small></div></div>)}</div></section>
          </div>

          <section className="bottom-grid"><div className="panel-card quick-card"><div className="panel-heading"><div><h3>Jump back in</h3><p>Pick up where you left off</p></div></div><div className="quick-actions"><button onClick={() => { window.location.href = "/library"; }}><span className="quick-icon lavender"><UploadCloud size={19}/></span><strong>Upload notes</strong><small>PDF, DOCX & more</small></button><button onClick={() => { window.location.href = "/flashcards"; }}><span className="quick-icon mint"><BrainCircuit size={19}/></span><strong>Make flashcards</strong><small>Practice active recall</small></button><button onClick={() => { window.location.href = "/tutor"; }}><span className="quick-icon peach"><MessageCircle size={19}/></span><strong>Ask your tutor</strong><small>Learn at your pace</small></button><button onClick={() => { window.location.href = "/quizzes"; }}><span className="quick-icon lavender"><CheckCircle2 size={19}/></span><strong>Practice quiz</strong><small>Test your knowledge</small></button></div></div><div className="quote-card"><span><Sparkles size={17}/></span><p>“The beautiful thing about learning is that nobody can take it away from you.”</p><small>— B.B. King</small></div></section>
          <footer className="footer-note"><span><FileText size={14}/> AI StudyMate · Your private learning activity</span><span>Built for curious minds <span className="heart">♥</span></span></footer>
        </div>
      </section>
    </main>
  );
}

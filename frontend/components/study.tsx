"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronDown, Globe, MessageSquarePlus, Send, Trash2, X } from "lucide-react";
import { api, del, post, type Json } from "@/lib/api";
import { Markdown } from "./md";
import { AiMeta } from "./ui";

type Msg = { id: number | string; role: "user" | "assistant"; text: string; sources?: Json[]; ai?: Json; followups?: string[]; mode?: string; search_entry?: string };

const WIDTH_KEY = "cos-study-width";

/** Course or learning-path tutor. Docked on the right like a browser side panel; drag its left edge to resize. */
export function StudyChat({ scope, refId, title, starters, onOpenMaterial, onClose, initialAsk }: {
  scope: "course" | "path"; refId: string; title: string; starters: string[];
  onOpenMaterial?: (materialId: number) => void; onClose?: () => void; initialAsk?: string | null;
}) {
  const [threads, setThreads] = useState<Json[]>([]);
  const [active, setActive] = useState<number | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [web, setWeb] = useState(true);
  const [menu, setMenu] = useState(false);
  const [err, setErr] = useState("");
  const [width, setWidth] = useState(440);
  const end = useRef<HTMLDivElement>(null);
  const asked = useRef(false);

  useEffect(() => {
    try { const w = Number(localStorage.getItem(WIDTH_KEY)); if (w >= 320 && w <= 900) setWidth(w); } catch { /* storage unavailable */ }
  }, []);

  const loadThreads = useCallback(async () => {
    const r = await api<Json>(`/api/student/study/threads?scope_kind=${scope}&ref=${encodeURIComponent(refId)}`);
    setThreads(r.threads);
    return r.threads as Json[];
  }, [scope, refId]);

  const open = useCallback(async (id: number) => {
    const t = await api<Json>(`/api/student/study/threads/${id}`);
    setActive(id); setMsgs(t.messages); setMenu(false); setErr("");
  }, []);

  useEffect(() => {
    loadThreads().then((ts) => { if (ts.length && !initialAsk) open(ts[0].id); }).catch((e) => setErr(e.message));
  }, [loadThreads, open, initialAsk]);

  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, busy]);

  const newThread = async () => {
    const t = await post<Json>("/api/student/study/threads", { scope, ref: refId });
    setActive(t.id); setMsgs([]); setMenu(false);
    await loadThreads();
    return t.id as number;
  };

  const send = useCallback(async (q: string) => {
    const question = q.trim();
    if (!question || busy) return;
    setErr(""); setBusy(true); setText("");
    let tid = active;
    try {
      if (!tid) tid = await newThread();
      setMsgs((m) => [...m, { id: `tmp${Date.now()}`, role: "user", text: question }]);
      const r = await post<Json>(`/api/student/study/threads/${tid}/messages`, { text: question, web });
      setMsgs((m) => [...m.filter((x) => !String(x.id).startsWith("tmp")), r.user, r.reply]);
      loadThreads();
    } catch (e) {
      setErr((e as Error).message);
      setMsgs((m) => m.filter((x) => !String(x.id).startsWith("tmp")));
      setText(question);
    } finally { setBusy(false); }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, busy, web, scope, refId]);

  useEffect(() => {
    if (initialAsk && !asked.current) { asked.current = true; newThread().then(() => send(initialAsk)); }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialAsk]);

  const remove = async (id: number) => {
    await del(`/api/student/study/threads/${id}`);
    const ts = await loadThreads();
    if (id === active) { if (ts.length) open(ts[0].id); else { setActive(null); setMsgs([]); } }
  };

  const startDrag = (e: React.PointerEvent) => {
    e.preventDefault();
    const startX = e.clientX, startW = width;
    const move = (ev: PointerEvent) => setWidth(Math.max(320, Math.min(900, startW + (startX - ev.clientX))));
    const up = () => {
      window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up);
      setWidth((w) => { try { localStorage.setItem(WIDTH_KEY, String(w)); } catch { /* ignore */ } return w; });
    };
    window.addEventListener("pointermove", move); window.addEventListener("pointerup", up);
  };
  const nudge = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowLeft") setWidth((w) => Math.min(900, w + 24));
    if (e.key === "ArrowRight") setWidth((w) => Math.max(320, w - 24));
  };

  const current = threads.find((t) => t.id === active);
  return (
    <aside className="study" style={{ width }} aria-label={`Study chat for ${title}`}>
      <div className="study-grip" role="separator" aria-orientation="vertical" aria-label="Resize the study chat" tabIndex={0}
        aria-valuenow={width} aria-valuemin={320} aria-valuemax={900} onPointerDown={startDrag} onKeyDown={nudge} />
      <header className="study-head">
        <div className="study-switch">
          <button className="btn ghost sm" onClick={() => setMenu((m) => !m)} aria-expanded={menu} type="button" style={{ maxWidth: "100%" }}>
            <span className="ellipsis">{current?.title ?? "New conversation"}</span><ChevronDown size={14} />
          </button>
          {menu ? (
            <div className="study-menu" role="menu">
              <button className="study-menu-new" onClick={newThread} type="button" role="menuitem"><MessageSquarePlus size={15} />New conversation</button>
              {threads.length === 0 ? <p className="small muted" style={{ padding: "6px 10px" }}>No past conversations</p> : null}
              {threads.map((t) => (
                <div key={t.id} className={`study-menu-item ${t.id === active ? "on" : ""}`}>
                  <button onClick={() => open(t.id)} type="button" role="menuitem"><span className="ellipsis">{t.title}</span></button>
                  <button className="icon" onClick={() => remove(t.id)} aria-label={`Delete conversation ${t.title}`} type="button"><Trash2 size={14} /></button>
                </div>
              ))}
            </div>
          ) : null}
        </div>
        <button className="btn ghost icon-btn" onClick={newThread} aria-label="New conversation" title="New conversation" type="button"><MessageSquarePlus size={17} /></button>
        {onClose ? <button className="btn ghost icon-btn" onClick={onClose} aria-label="Close study chat" type="button"><X size={18} /></button> : null}
      </header>

      <div className="study-msgs">
        {msgs.length === 0 && !busy ? (
          <div className="study-empty">
            <p className="serif" style={{ fontSize: 20 }}>Study {title}</p>
            <p className="small text-2">{scope === "course"
              ? "Ask anything about the course. Answers come from your course materials first and cite them; when the materials don't cover it, the tutor can search the web."
              : "Ask anything about this plan: explanations, worked examples or a quick quiz. The tutor can search the web for up-to-date answers."}</p>
            <div className="stack tight" style={{ marginTop: 8 }}>
              {starters.map((s) => <button key={s} className="starter" onClick={() => send(s)} type="button">{s}</button>)}
            </div>
          </div>
        ) : null}
        {msgs.map((m) => (
          <div key={m.id} className={`smsg ${m.role}`}>
            {m.role === "user" ? <p>{m.text}</p> : (
              <>
                <Markdown text={m.text} onCite={(n) => {
                  const s = (m.sources || []).find((x: Json) => x.kind === "material" && x.n === n);
                  if (s && onOpenMaterial) onOpenMaterial(s.material_id);
                }} />
                {m.sources?.length ? (
                  <div className="sources">
                    {m.sources.map((s: Json, i: number) => s.kind === "web"
                      ? <a key={i} className="src web" href={s.url} target="_blank" rel="noopener noreferrer"><Globe size={12} aria-hidden />{s.title}</a>
                      : <button key={i} className="src" onClick={() => onOpenMaterial?.(s.material_id)} type="button"><span className="n">{s.n}</span>{s.title}{s.heading ? ` · ${s.heading}` : ""}</button>)}
                  </div>
                ) : null}
                {m.search_entry ? <iframe className="gsearch" title="Google Search suggestions" sandbox="allow-popups allow-popups-to-escape-sandbox" srcDoc={m.search_entry} /> : null}
                <div className="row" style={{ marginTop: 6 }}>
                  <AiMeta ai={m.ai} />
                  {m.mode === "general" ? <span className="chip outline">Not from course materials</span> : null}
                  {m.mode === "web" ? <span className="chip outline"><Globe size={12} aria-hidden />Web search</span> : null}
                </div>
                {m.followups?.length ? (
                  <div className="row" style={{ marginTop: 8 }}>
                    {m.followups.map((f) => <button key={f} className="starter sm" onClick={() => send(f)} type="button">{f}</button>)}
                  </div>
                ) : null}
              </>
            )}
          </div>
        ))}
        {busy ? <div className="smsg assistant"><span className="typing" aria-label="The tutor is writing"><i /><i /><i /></span></div> : null}
        <div ref={end} />
      </div>

      {err ? <p className="err" role="alert" style={{ padding: "0 14px" }}>{err}</p> : null}
      <form className="study-input" onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder={`Ask about ${title}…`} rows={2} maxLength={2000}
          aria-label="Your question" onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(text); } }} />
        <div className="row between">
          <label className="row small" style={{ gap: 6, cursor: "pointer" }}>
            <input type="checkbox" checked={web} onChange={(e) => setWeb(e.target.checked)} />
            <Globe size={14} aria-hidden />Search the web when the materials don&apos;t cover it
          </label>
          <button className="btn primary sm" disabled={busy || !text.trim()} type="submit"><Send size={14} />Ask</button>
        </div>
      </form>
    </aside>
  );
}

import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, Check, CheckCheck, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Clock3, FileText, FlaskConical, History, Layers3, Leaf, ListChecks, LoaderCircle, Plus, Search, ShieldCheck, Sparkles, Trash2, Upload, X, AlertTriangle, Minus, Database, Code2 } from 'lucide-react';
import { request } from './api';
import './styles.css';

const verdicts = {
  supported: { label: 'Supported', icon: Check, short: 'Supported' },
  partially_supported: { label: 'Partially supported', icon: Minus, short: 'Partial' },
  not_supported: { label: 'Not supported', icon: CircleHelp, short: 'Unsupported' },
  contradicted: { label: 'Contradicted', icon: X, short: 'Contradicted' },
};
const demo = {
  title: 'Museum visitor guide',
  reference: 'The museum opens at 9 AM. Entry costs $10. Children under five enter free.',
  answer: 'The museum opens at 9 AM. Entry costs $20. Children under five enter free and receive a gift. Jupiter is a planet.',
  required_facts: ['The museum opens at 9 AM.', 'Entry costs $10.'],
};

function Badge({ verdict }) {
  const { label, icon: Icon } = verdicts[verdict];
  return <span className={`badge ${verdict}`}><Icon size={13} strokeWidth={2.5} />{label}</span>;
}

function App() {
  const [page, setPage] = useState('workspace');
  const [form, setForm] = useState({ title: demo.title, reference: demo.reference, answer: demo.answer, facts: demo.required_facts.join('\n') });
  const [examples, setExamples] = useState([]);
  const [sample, setSample] = useState('');
  const [result, setResult] = useState(null);
  const [savedDocument, setSavedDocument] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('A sample is ready below. Edit it or run your first check.');
  const [filter, setFilter] = useState('all');
  const [history, setHistory] = useState({ items: [], total: 0, offset: 0, limit: 8 });
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [deleteId, setDeleteId] = useState(null);
  const fileInput = useRef(null);
  const resultRef = useRef(null);
  const dialogRef = useRef(null);
  const historySequence = useRef(0);

  async function loadHistory(offset = 0) {
    const sequence = ++historySequence.current;
    setHistoryBusy(true); setHistoryError('');
    try {
      const data = await request(`/checks?limit=8&offset=${offset}`);
      if (sequence === historySequence.current) setHistory(data);
    } catch (err) { if (sequence === historySequence.current) setHistoryError(err.message); }
    finally { if (sequence === historySequence.current) setHistoryBusy(false); }
  }
  useEffect(() => {
    request('/examples').then(setExamples).catch(err => setError(err.message));
    loadHistory();
  }, []);
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }); }, [page]);
  useEffect(() => {
    if (deleteId !== null) dialogRef.current?.showModal();
    else dialogRef.current?.close();
  }, [deleteId]);

  function update(field, value) {
    setForm(previous => ({ ...previous, [field]: value }));
    setResult(null); setError(''); setNotice('');
  }
  function loadSample(example) {
    if (busy) return;
    setForm({ title: example.title, reference: example.reference, answer: example.answer, facts: (example.required_facts || []).join('\n') });
    setSavedDocument(null); setResult(null); setError(''); setFilter('all');
    setNotice(`${example.name || 'Complete walkthrough'} loaded. Run a check to see the results.`);
    setPage('workspace');
  }
  function newCheck() {
    if (busy) return;
    setPage('workspace'); setForm({ title: '', reference: '', answer: '', facts: '' });
    setSavedDocument(null); setResult(null); setError(''); setNotice('Start with a reference document and the answer you want to check.');
    setSample('');
  }
  async function upload(event) {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.txt')) { setError('Please choose a plain-text (.txt) file.'); return; }
    if (file.size > 250_000) { setError('Please choose a smaller text file (maximum 250 KB).'); return; }
    try {
      const text = (await file.text()).replace(/^\uFEFF/, '');
      if (text.length > 50_000) throw new Error('The reference must contain at most 50,000 characters.');
      setForm(previous => ({ ...previous, title: file.name.replace(/\.txt$/i, '').slice(0, 200), reference: text }));
      setResult(null); setError(''); setNotice(`Loaded ${file.name}.`);
    } catch (err) { setError(err.message || 'Could not read that file.'); }
  }
  async function runCheck(event) {
    event.preventDefault(); setError(''); setNotice('');
    const facts = form.facts.split('\n').map(s => s.trim()).filter(Boolean);
    if (!form.reference.trim() || !form.answer.trim()) { setError('Add both a reference and an answer before checking.'); return; }
    if (facts.length > 20 || facts.some(f => f.length > 500)) { setError('Use at most 20 required facts, up to 500 characters per fact.'); return; }
    setBusy(true);
    try {
      const payload = { title: form.title.trim() || 'Untitled reference', content: form.reference.trim(), required_facts: facts };
      const signature = JSON.stringify(payload);
      let document = savedDocument?.signature === signature ? savedDocument.document : null;
      if (!document) {
        document = await request('/documents', { method: 'POST', body: JSON.stringify(payload) });
        setSavedDocument({ signature, document });
      }
      const data = await request('/checks', { method: 'POST', body: JSON.stringify({ document_id: document.document_id, answer_text: form.answer }) });
      setResult(data); setFilter('all'); loadHistory();
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  async function openCheck(id) {
    setBusy(true); setError('');
    try {
      const data = await request(`/checks/${id}`);
      const document = data.document;
      const facts = document.required_facts.map(f => f.fact_text);
      setForm({ title: document.title, reference: document.content, answer: data.answer_text, facts: facts.join('\n') });
      setSavedDocument({ document, signature: JSON.stringify({ title: document.title, content: document.content, required_facts: facts }) });
      setResult(data); setFilter('all'); setPage('workspace'); setNotice(`Opened saved check #${id}.`);
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  async function confirmDelete() {
    setBusy(true); setError('');
    try {
      await request(`/checks/${deleteId}`, { method: 'DELETE' });
      if (result?.check_id === deleteId) setResult(null);
      setDeleteId(null);
      const offset = history.items.length === 1 ? Math.max(0, history.offset - 8) : history.offset;
      await loadHistory(offset); setNotice('The saved check was deleted. Its reference document is retained.');
    } catch (err) { setError(err.message); setDeleteId(null); }
    finally { setBusy(false); }
  }
  function exportResult() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' }));
    const link = document.createElement('a'); link.href = url; link.download = `sourcecheck-${result.check_id}.json`; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const factCount = form.facts.split('\n').filter(f => f.trim()).length;
  const shownClaims = result?.claims.filter(c => filter === 'all' || (filter === 'off_topic' ? c.off_topic : c.verdict === filter)) || [];

  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#workspace" onClick={e => { e.preventDefault(); setPage('workspace'); }}><span className="brand-symbol"><Layers3 size={22} /></span>SourceCheck<span className="brand-dot">.</span></a>
      <div className="workspace-label">YOUR WORKSPACE</div>
      <nav aria-label="Main navigation">
        <button className={page === 'workspace' ? 'nav-link active' : 'nav-link'} onClick={() => setPage('workspace')}><ListChecks size={18} /> Answer checker <span className="nav-end">↗</span></button>
        <button className={page === 'history' ? 'nav-link active' : 'nav-link'} onClick={() => { setPage('history'); loadHistory(); }}><History size={18} /> Check history <span className="count">{history.total}</span></button>
        <button className={page === 'guide' ? 'nav-link active' : 'nav-link'} onClick={() => setPage('guide')}><BookOpen size={18} /> How it works</button>
      </nav>
      <div className="sidebar-note"><div className="leaf-icon"><Leaf size={23} /></div><h3>A little more clarity.</h3><p>Your source is the starting point. Every verdict comes with a reason.</p><button onClick={() => setPage('guide')}>Meet the checker <ArrowUpRight size={15} /></button></div>
      <div className="sidebar-footer"><span className="status-dot" /> Runs locally <span>v1.0</span></div>
    </aside>

    <div className="main-shell">
      <header className="topbar"><div className="breadcrumb">Workspace <ChevronRight size={14} /><strong>{page === 'workspace' ? 'Answer checker' : page === 'history' ? 'Check history' : 'How it works'}</strong></div><span className="local-label"><ShieldCheck size={15} /> No external AI API</span></header>
      <main>
        {error && <div className="alert error" role="alert"><AlertTriangle size={18} /><span>{error}</span><button aria-label="Dismiss error" onClick={() => setError('')}><X size={16} /></button></div>}
        {page === 'workspace' && <>
          <section className="page-heading"><div><div className="eyebrow"><span /> EVIDENCE BEFORE CONFIDENCE</div><h1>Every claim.<br /><em>A clear source.</em></h1><p>See what your reference supports, what it doesn’t,<br className="desktop-break" /> and what your answer might be missing.</p></div><div className="heading-illustration" aria-hidden="true"><div className="paper paper-back" /><div className="paper paper-front"><FileText size={22} /><i /><i /><i /><div className="paper-check"><Check size={23} /></div></div><span className="orbit orbit-one" /><span className="orbit orbit-two" /></div></section>

          <div className="steps" aria-label="Checking process"><div className="step current"><span>01</span>Add your reference</div><div className="step-line" /><div className="step"><span>02</span>Paste an answer</div><div className="step-line" /><div className={`step ${result ? 'current' : ''}`}><span>03</span>Follow the evidence</div></div>

          <form onSubmit={runCheck}>
            <div className="section-toolbar"><h2>Make a new check <span className="subtle-tag">PLAIN TEXT</span></h2><button type="button" className="text-button" onClick={newCheck} disabled={busy}><Plus size={15} /> Start fresh</button></div>
            <div className="editor-grid">
              <section className="editor-card reference-card"><div className="editor-header"><div className="section-icon"><FileText size={18} /></div><div><h3>Reference document</h3><p>The source you’re checking against</p></div><button type="button" className="icon-button" title="Upload a .txt reference" aria-label="Upload a .txt reference" onClick={() => fileInput.current?.click()} disabled={busy}><Upload size={17} /></button><input ref={fileInput} type="file" accept=".txt,text/plain" onChange={upload} hidden /></div><label className="sr-only" htmlFor="reference-title">Reference title</label><input id="reference-title" className="title-input" value={form.title} maxLength={200} placeholder="Give your reference a title…" onChange={e => update('title', e.target.value)} disabled={busy} /><label className="sr-only" htmlFor="reference">Reference text</label><textarea id="reference" value={form.reference} onChange={e => update('reference', e.target.value)} placeholder="Paste your reference document here…" maxLength={50000} disabled={busy} required /><div className="editor-footer"><span><ShieldCheck size={13} /> Your source of evidence</span><span>{form.reference.length.toLocaleString()} / 50,000</span></div></section>
              <section className="editor-card answer-card"><div className="editor-header"><div className="section-icon amber"><Sparkles size={18} /></div><div><h3>Answer to check</h3><p>The response you want to verify</p></div><span className="small-label">INPUT</span></div><div className="answer-hint">One sentence, one claim. We’ll check each one.</div><label className="sr-only" htmlFor="answer">Answer text</label><textarea id="answer" value={form.answer} onChange={e => update('answer', e.target.value)} placeholder="Paste the AI-generated answer here…" maxLength={10000} disabled={busy} required /><div className="editor-footer"><span><ListChecks size={13} /> Checked sentence by sentence</span><span>{form.answer.length.toLocaleString()} / 10,000</span></div></section>
            </div>
            <details className="facts-editor"><summary><span className="facts-summary"><ListChecks size={17} /><strong>Required facts</strong><span className="muted">Check what was left out</span></span><span className="facts-summary"><span className="subtle-tag">{factCount ? `${factCount} ADDED` : 'OPTIONAL'}</span><ChevronDown size={16} /></span></summary><div className="facts-content"><label htmlFor="facts">Which facts should the answer include?</label><p>Copy facts from your reference, one complete sentence per line. Up to 20 facts.</p><textarea id="facts" rows={4} value={form.facts} onChange={e => update('facts', e.target.value)} placeholder={'The museum opens at 9 AM.\nEntry costs $10.'} disabled={busy} /><p className="small-text">Paraphrased or ambiguous coverage is marked uncertain, so you can review it.</p></div></details>
            <div className="run-toolbar"><div className="sample-tools"><FlaskConical size={16} /><label className="sr-only" htmlFor="example">Choose an example</label><select id="example" value={sample} onChange={e => { setSample(e.target.value); if (e.target.value === 'demo') loadSample(demo); else if (e.target.value !== '') loadSample(examples[Number(e.target.value)]); }} disabled={busy}><option value="">Try an example</option><option value="demo">Complete walkthrough</option>{examples.map((example, index) => <option key={example.name} value={index}>{example.name}</option>)}</select></div><button className="primary-button" type="submit" disabled={busy}>{busy ? <LoaderCircle size={17} className="spin" /> : <Search size={17} />}{busy ? 'Checking your answer…' : 'Check answer'}{!busy && <ArrowRight size={17} />}</button></div>
            {notice && <p className="notice" role="status">{notice}</p>}
          </form>

          <section className="results-section" ref={resultRef} aria-live="polite" aria-busy={busy}>
            <div className="section-toolbar"><h2>{result ? 'Your results' : 'The evidence, at a glance'}{result && <span className="subtle-tag">SAVED #{result.check_id}</span>}</h2>{result && <button className="text-button" onClick={exportResult}><ArrowDownToLine size={15} /> Export JSON</button>}</div>
            {result ? <>
              <div className="summary-grid">{Object.entries(verdicts).map(([key, { short, icon: Icon }]) => <button key={key} className={`summary-card ${key} ${filter === key ? 'selected' : ''}`} onClick={() => setFilter(filter === key ? 'all' : key)} aria-pressed={filter === key}><span><Icon size={16} />{short}</span><strong>{result.summary[key]}<small> / {result.summary.total}</small></strong></button>)}</div>
              <div className="result-filters" aria-label="Filter claim results"><button className={filter === 'all' ? 'selected' : ''} onClick={() => setFilter('all')}>All claims <span>{result.summary.total}</span></button><button className={filter === 'off_topic' ? 'selected' : ''} onClick={() => setFilter('off_topic')}>Possibly off topic <span>{result.summary.off_topic}</span></button><span className="result-count">{shownClaims.length} {shownClaims.length === 1 ? 'claim' : 'claims'} shown</span></div>
              <div className="claim-list">{shownClaims.length ? shownClaims.map(claim => <article className="claim-card" key={claim.claim_order}><div className="claim-top"><span className="claim-index">{String(claim.claim_order).padStart(2, '0')}</span><h3>{claim.claim_text}</h3><Badge verdict={claim.verdict} /></div><div className="claim-body">{claim.evidence_text && <div className="evidence"><span className="micro-label">{claim.verdict === 'contradicted' ? 'CONFLICTING REFERENCE' : 'REFERENCE PASSAGE'}</span><blockquote>{claim.evidence_text}</blockquote></div>}<p>{claim.reason}</p>{claim.off_topic && <span className="topic-label"><ArrowUpRight size={12} /> Possibly off topic</span>}</div></article>) : <div className="empty-filter">No claims in this category.<button className="text-button" onClick={() => setFilter('all')}>Show all claims</button></div>}</div>
              {result.fact_checks.length > 0 && <section className="coverage-section"><div className="section-toolbar"><h3>Did the answer cover the essentials?</h3><span className="subtle-tag">REQUIRED FACTS</span></div>{result.fact_checks.map(fact => <div className="coverage-row" key={fact.fact_text}><span className={`coverage-status ${fact.status}`}>{fact.status === 'covered' ? <CheckCheck size={17} /> : fact.status === 'missing' ? <Minus size={17} /> : <CircleHelp size={17} />}{fact.status}</span><div><strong>{fact.fact_text}</strong><p>{fact.reason}</p></div></div>)}</section>}
              <p className="result-footnote"><Clock3 size={13} /> Checked {new Date(result.created_at).toLocaleString()} · {result.checker_version} · Results are estimates, not a guarantee of truth.</p>
            </> : <div className="empty-results"><div className="empty-result-icon"><CheckCheck size={27} /></div><div><h3>A clearer answer starts with a check.</h3><p>Your claim-by-claim verdicts and reference passages will appear here.</p></div><div className="empty-badges"><Badge verdict="supported" /><Badge verdict="partially_supported" /><Badge verdict="not_supported" /></div></div>}
          </section>
          <div className="honesty-note"><CircleHelp size={17} /><p><strong>Support isn’t the same as truth.</strong> This checker uses transparent matching rules. It can miss paraphrases and context. “Not supported” means the source hasn’t established the claim.</p><button className="text-button" onClick={() => setPage('guide')}>Learn more <ArrowUpRight size={14} /></button></div>
        </>}

        {page === 'history' && <><section className="simple-heading"><div className="eyebrow">YOUR PREVIOUS WORK</div><h1>A trail of evidence.</h1><p>Reopen a check, review its source, or make room for something new.</p></section><div className="section-toolbar"><h2>Saved checks <span className="subtle-tag">{history.total} TOTAL</span></h2><button className="primary-button" onClick={newCheck} disabled={busy}><Plus size={16} /> New check</button></div>{notice && <p className="notice" role="status">{notice}</p>}{historyError && <div className="alert error" role="alert">{historyError}<button className="text-button" onClick={() => loadHistory(history.offset)}>Retry</button></div>}{historyBusy ? <div className="loading"><LoaderCircle className="spin" /> Loading checks…</div> : history.items.length ? <div className="history-list">{history.items.map(item => <article className="history-card" key={item.check_id}><div className="history-icon"><FileText size={21} /></div><div className="history-info"><span className="micro-label">CHECK #{item.check_id} · {new Date(item.created_at).toLocaleString()}</span><h3>{item.title}</h3><p>{item.answer_text}</p><div className="history-tags"><span>{item.summary.total} claims</span><span className="green-text">{item.summary.supported} supported</span><span>{item.summary.total - item.summary.supported} to review</span></div></div><button className="secondary-button" onClick={() => openCheck(item.check_id)} disabled={busy}>Open <ArrowUpRight size={15} /></button><button className="icon-button delete-button" aria-label={`Delete check ${item.check_id}`} onClick={() => setDeleteId(item.check_id)} disabled={busy}><Trash2 size={17} /></button></article>)}</div> : !historyError && <div className="empty-history"><History size={35} /><h3>Your first check starts the story.</h3><p>Run a check and it will be saved here automatically.</p><button className="primary-button" onClick={() => setPage('workspace')}>Go to checker <ArrowRight size={16} /></button></div>}<div className="pagination"><span>{history.total ? `${history.offset + 1}–${Math.min(history.offset + 8, history.total)} of ${history.total}` : 'No saved checks'}</span><button className="icon-button" aria-label="Previous page" disabled={history.offset === 0 || historyBusy} onClick={() => loadHistory(history.offset - 8)}><ChevronLeft size={17} /></button><button className="icon-button" aria-label="Next page" disabled={history.offset + 8 >= history.total || historyBusy} onClick={() => loadHistory(history.offset + 8)}><ChevronRight size={17} /></button></div></>}

        {page === 'guide' && <Guide onTry={() => loadSample(demo)} />}
        <footer className="main-footer"><span><Layers3 size={14} /> SourceCheck</span><p>Less guessing. More grounding.</p><span>Made for a closer look.</span></footer>
      </main>
    </div>
    <dialog ref={dialogRef} className="delete-dialog" onCancel={event => { if (busy) event.preventDefault(); else setDeleteId(null); }}><div className="dialog-icon"><Trash2 size={23} /></div><h2>Delete this saved check?</h2><p>Check #{deleteId} and its claim results will be removed. The reference document will remain. This can’t be undone.</p><div className="dialog-actions"><button className="secondary-button" onClick={() => setDeleteId(null)} disabled={busy}>Keep check</button><button className="danger-button" onClick={confirmDelete} disabled={busy}>{busy ? 'Deleting…' : 'Delete check'}</button></div></dialog>
  </div>;
}

function Guide({ onTry }) {
  return <><section className="simple-heading"><div className="eyebrow">A LOOK UNDER THE HOOD</div><h1>Clear rules.<br /><em>Visible evidence.</em></h1><p>A small checker you can understand, explain, and improve.</p></section><div className="guide-steps">{[{ n: '01', icon: FileText, title: 'Bring a reference', text: 'Paste plain text or upload a .txt file. This is the source the checker uses—not the whole internet.' }, { n: '02', icon: ListChecks, title: 'Give it an answer', text: 'The Python engine treats each sentence as a claim and compares it with reference sentences.' }, { n: '03', icon: Search, title: 'Inspect the evidence', text: 'Read each verdict, its exact source passage, and the reason. Keep human judgment in the loop.' }].map(({ n, icon: Icon, title, text }) => <article key={n}><span className="micro-label">STEP {n}</span><Icon size={25} /><h3>{title}</h3><p>{text}</p></article>)}</div><section className="guide-panel"><h2>What each result means</h2><div className="verdict-guide">{Object.entries(verdicts).map(([key]) => <div key={key}><Badge verdict={key} /><p>{{ supported: 'A sentence directly matches after normalizing case, spacing, and ending punctuation.', partially_supported: 'A reference sentence matches the beginning, followed by an unverified “and” addition.', not_supported: 'The rules cannot establish support. A true paraphrase can still receive this verdict.', contradicted: 'The same wording contains different numbers or opposite negation. Treat it as an apparent conflict to review.' }[key]}</p></div>)}</div></section><section className="guide-panel"><h2>Missing facts and off-topic statements</h2><p>Required facts are sentences you explicitly ask the answer to include. A matching fact is covered. An absent or conflicting fact can be missing. Related wording that cannot be verified is uncertain. Facts not established by the reference are also uncertain.</p><p>The off-topic flag means there is no meaningful vocabulary overlap. It is a rough indicator, not a reliable understanding of the subject.</p></section><section className="guide-panel architecture"><h2>How the pieces connect</h2><div className="architecture-flow"><span><Code2 />React interface</span><ArrowRight /><span><ListChecks />Python API + rules</span><ArrowRight /><span><Database />SQLite history</span></div><p>The browser talks to the local Python API. The checker produces results, and SQLite saves them. The checker itself can also run from a terminal without the website or database.</p><a className="text-button" href="/docs" target="_blank" rel="noreferrer">Explore the API documentation <ArrowUpRight size={15} /></a></section><section className="guide-panel"><h2>Where it needs your judgment</h2><ul className="limitations"><li>Paraphrases, pronouns, and facts spread across sentences can be missed.</li><li>One sentence can contain several independent facts. The partial-match rule is deliberately narrow.</li><li>Different numbers can sometimes both be valid. Contradictions are apparent conflicts, not definitive conclusions.</li><li>A reference can be incorrect or inconsistent. Source support does not prove real-world truth.</li></ul><p>This local, single-user app makes no paid AI calls. A shared public deployment would need user accounts and access controls.</p></section><div className="guide-cta"><div><h3>See it in practice.</h3><p>One example, four verdicts, and required-fact coverage.</p></div><button className="primary-button" onClick={onTry}>Load the walkthrough <ArrowRight size={16} /></button></div></>;
}

createRoot(document.getElementById('root')).render(<App />);

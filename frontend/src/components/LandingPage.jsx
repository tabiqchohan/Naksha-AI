import React, { useState } from 'react';
import { Compass, Sparkles, Box, Calculator, FileDown, ShieldCheck, ArrowRight, Layers, CheckCircle2, Globe, Cpu, HelpCircle, Menu, X } from 'lucide-react';

export default function LandingPage({ onStartDesigning, onOpenAuth, onOpenPolicy, lang = 'en', setLang, user, onOpenStudio }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const t = (en, ur) => (lang === 'ur' ? ur : en);
  const nav = [
    { href: '#features', label: t('Features', 'خصوصیات') },
    { href: '#workflow', label: t('Workflow', 'ورک فلو') },
    { href: '#pricing', label: t('Pricing', 'قیمت') },
    { href: '#faq', label: t('FAQ', 'سوالات') },
  ];
  const plans = [
    { name: 'Free', price: 'Rs 0', desc: t('Closed-testing baseline with limited credits.', 'محدود کریڈٹس کے ساتھ کلوزڈ ٹیسٹنگ۔'), credits: '10 Credits / plan baseline', badge: 'Baseline' },
    { name: 'Starter', price: 'Rs 1,499', desc: t('For individual residential planning.', 'انفرادی رہائشی منصوبہ بندی کے لیے۔'), credits: '80 Credits / mo', badge: 'Starter' },
    { name: 'Pro', price: 'Rs 4,499', desc: t('For active architects and engineers.', 'فعال آرکیٹیکٹس اور انجینئرز کے لیے۔'), credits: '300 Credits / mo', badge: 'Popular' },
    { name: 'Architect', price: 'Rs 11,999', desc: t('For professional practice workflows.', 'پیشہ ورانہ ورک فلو کے لیے۔'), credits: '1,000 Credits / mo', badge: 'Pro' },
    { name: 'Studio', price: 'Rs 29,999', desc: t('For teams and high-volume work.', 'ٹیموں اور زیادہ حجم کے کام کے لیے۔'), credits: '3,000 Credits / mo', badge: 'Studio' },
  ];

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100 font-sans selection:bg-blue-600 selection:text-white overflow-x-hidden">
      <header className="fixed top-0 left-0 right-0 z-50 bg-[#090d16]/90 backdrop-blur-xl border-b border-slate-800/80 px-4 sm:px-6 lg:px-12 py-4">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center space-x-3 min-w-0">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white font-bold shadow-lg shadow-blue-500/20 shrink-0">
              <Compass className="w-6 h-6" />
            </div>
            <div className="min-w-0">
              <div className="font-extrabold text-white tracking-wider text-base truncate">NAKSHA <span className="text-blue-500">AI</span></div>
              <div className="text-[10px] text-slate-400 font-medium tracking-wide truncate">CONCEPT ARCHITECTURAL INTELLIGENCE</div>
            </div>
          </div>

          <nav className="hidden lg:flex items-center space-x-6 text-sm font-medium text-slate-300">
            {nav.map((item) => <a key={item.href} href={item.href} className="hover:text-white transition">{item.label}</a>)}
          </nav>

          <div className="flex items-center gap-2 sm:gap-3">
            <button onClick={() => setLang(lang === 'ur' ? 'en' : 'ur')} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800/80 border border-slate-700 text-xs font-semibold text-slate-300 hover:text-white transition min-h-[44px]">
              <Globe className="w-3.5 h-3.5" />
              {lang === 'ur' ? 'EN' : 'اردو'}
            </button>
            <button onClick={user ? onOpenStudio : onOpenAuth} className="hidden sm:inline-flex px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white transition min-h-[44px] items-center">
              {user ? t('Open Studio', 'اسٹوڈیو کھولیں') : t('Sign In', 'سائن ان')}
            </button>
            <button onClick={onStartDesigning} className="hidden sm:inline-flex px-4 py-2.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-xs font-semibold shadow-lg shadow-blue-600/30 hover:shadow-blue-600/50 transition items-center gap-2 min-h-[44px]">
              <span>{t('Start Designing', 'ڈیزائن شروع کریں')}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button onClick={() => setMenuOpen((v) => !v)} className="lg:hidden inline-flex items-center justify-center w-11 h-11 rounded-lg border border-slate-700 bg-slate-800/80 text-slate-200" aria-label="Open menu">
              {menuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
        {menuOpen && (
          <div className="lg:hidden mt-4 border-t border-slate-800 pt-4 space-y-2">
            {nav.map((item) => <a key={item.href} href={item.href} onClick={() => setMenuOpen(false)} className="block px-3 py-3 rounded-lg hover:bg-slate-800 text-sm">{item.label}</a>)}
            <button onClick={() => { setMenuOpen(false); (user ? onOpenStudio : onOpenAuth)(); }} className="w-full text-left px-3 py-3 rounded-lg hover:bg-slate-800 text-sm min-h-[44px]">{user ? t('Open Studio', 'اسٹوڈیو کھولیں') : t('Sign In', 'سائن ان')}</button>
            <button onClick={() => { setMenuOpen(false); onStartDesigning(); }} className="w-full px-3 py-3 rounded-lg bg-blue-600 text-white text-sm font-semibold min-h-[44px]">{t('Start Designing', 'ڈیزائن شروع کریں')}</button>
          </div>
        )}
      </header>

      <section className="relative pt-28 sm:pt-32 pb-16 lg:pt-44 lg:pb-24 px-4 sm:px-6 lg:px-12 max-w-7xl mx-auto text-center">
        <div className="absolute inset-0 -z-10 flex items-center justify-center opacity-30 pointer-events-none">
          <div className="w-[min(600px,90vw)] h-[min(600px,90vw)] bg-gradient-to-tr from-blue-600/20 to-indigo-600/20 rounded-full blur-3xl"></div>
        </div>
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-xs font-semibold mb-8 backdrop-blur-md">
          <Sparkles className="w-3.5 h-3.5" />
          <span>{t('AI-assisted concept planning for buildings', 'عمارتوں کے لیے AI معاون تصوراتی منصوبہ بندی')}</span>
        </div>
        <h1 className="text-4xl sm:text-6xl lg:text-7xl font-extrabold text-white tracking-tight max-w-5xl mx-auto leading-[1.1] mb-8">
          {t('Architectural planning,', 'آرکیٹیکچرل منصوبہ بندی،')}<br />
          <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-blue-500 bg-clip-text text-transparent">{t('from concept to coordinated outputs.', 'تصور سے مربوط آؤٹ پٹس تک۔')}</span>
        </h1>
        <p className="text-base sm:text-lg text-slate-400 max-w-3xl mx-auto mb-10 leading-relaxed">
          {t('Generate concept 2D floor plans, review 3D previews, run traceable bylaw compliance assistance, estimate BOQ/cost, and export drawings. All outputs are concept/design assistance and must be verified by qualified professionals and local authorities before construction.', 'تصوراتی 2D پلان بنائیں، 3D پیش نظارہ دیکھیں، قابلِ سراغ بائی لاز کمپلائنس مدد چلائیں، BOQ/لاگت کا اندازہ لگائیں، اور ڈرائنگز ایکسپورٹ کریں۔ تمام آؤٹ پٹس تصوراتی معاونت ہیں اور تعمیر سے پہلے اہل پیشہ ور افراد اور مقامی اتھارٹیز سے تصدیق ضروری ہے۔')}
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-14">
          <button onClick={onStartDesigning} className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-bold text-sm shadow-xl shadow-blue-600/30 hover:shadow-blue-600/50 transition flex items-center justify-center gap-3 min-h-[48px]">
            <Compass className="w-4 h-4" /><span>{user ? t('Open Design Studio', 'ڈیزائن اسٹوڈیو کھولیں') : t('Launch Design Studio', 'ڈیزائن اسٹوڈیو شروع کریں')}</span><ArrowRight className="w-4 h-4" />
          </button>
          <a href="#workflow" className="w-full sm:w-auto px-8 py-4 rounded-2xl bg-slate-900 border border-slate-800 text-slate-300 font-bold text-sm hover:bg-slate-800/80 hover:text-white transition flex items-center justify-center gap-2 min-h-[48px]">
            <span>{t('See Workflow', 'ورک فلو دیکھیں')}</span>
          </a>
        </div>

        <div className="relative rounded-2xl bg-slate-900/90 border border-slate-800 shadow-2xl p-4 sm:p-6 backdrop-blur-2xl max-w-5xl mx-auto text-left">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
            <div className="bg-slate-950/80 rounded-xl p-5 border border-slate-800/60"><div className="flex items-center justify-between mb-3"><span className="text-xs font-semibold text-blue-400 uppercase tracking-wider">Canonical Model</span><Cpu className="w-4 h-4 text-blue-400" /></div><p className="text-sm font-semibold text-white">Same CBM drives 2D, 3D, exports, and BOQ.</p></div>
            <div className="bg-slate-950/80 rounded-xl p-5 border border-slate-800/60"><div className="flex items-center justify-between mb-3"><span className="text-xs font-semibold text-emerald-400 uppercase tracking-wider">Compliance Assistance</span><ShieldCheck className="w-4 h-4 text-emerald-400" /></div><p className="text-sm font-semibold text-white">Traceable rule checks with source/status labels.</p><p className="text-xs text-slate-400 mt-1">Not official approval.</p></div>
            <div className="bg-slate-950/80 rounded-xl p-5 border border-slate-800/60"><div className="flex items-center justify-between mb-3"><span className="text-xs font-semibold text-indigo-400 uppercase tracking-wider">BOQ & Exports</span><Calculator className="w-4 h-4 text-indigo-400" /></div><p className="text-sm font-semibold text-white">Estimates and drawings generated from project data.</p><p className="text-xs text-slate-400 mt-1">Verify before procurement/construction.</p></div>
          </div>
          <div className="rounded-xl bg-gradient-to-br from-[#0b1329] to-[#0f172a] border border-slate-800 p-6 sm:p-8">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div><h3 className="text-xl font-bold text-white mb-2">Design Studio Workspace</h3><p className="text-sm text-slate-400 max-w-2xl">Edit canonical plans, inspect 3D, review compliance assistance, manage credits, and export project artifacts from one workspace.</p></div>
              <button onClick={onStartDesigning} className="px-6 py-3 rounded-xl bg-blue-600 text-white font-semibold text-xs shadow-lg hover:bg-blue-500 transition min-h-[44px]">{user ? 'Open Studio' : 'Sign In to Start'}</button>
            </div>
          </div>
        </div>
      </section>

      <section id="workflow" className="py-20 px-4 sm:px-6 lg:px-12 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-12"><h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">Workflow</h2><h3 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">From requirements to coordinated outputs</h3></div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { n: '01', title: 'Input brief', desc: 'Set plot, floors, rooms, and requirements.' },
            { n: '02', title: 'Generate & edit', desc: 'Create and refine canonical CBM in 2D.' },
            { n: '03', title: 'Review outputs', desc: 'Inspect 3D, drawings, BOQ, and compliance assistance.' },
            { n: '04', title: 'Export responsibly', desc: 'Export artifacts and verify with qualified professionals.' },
          ].map((s) => (
            <div key={s.n} className="bg-slate-900/70 border border-slate-800 rounded-2xl p-6"><div className="text-blue-400 font-bold text-sm mb-2">{s.n}</div><h4 className="text-lg font-bold text-white mb-2">{s.title}</h4><p className="text-sm text-slate-400">{s.desc}</p></div>
          ))}
        </div>
      </section>

      <section id="features" className="py-20 bg-[#0c1222] border-y border-slate-800/80 px-4 sm:px-6 lg:px-12">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-3xl mx-auto mb-12"><h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">Capabilities</h2><h3 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">Built around the canonical building model</h3><p className="text-slate-400 text-sm sm:text-base mt-4">Concept-generation and design-assistance tools. Outputs require professional and authority verification before construction.</p></div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              { icon: Sparkles, title: 'AI Concept Generation', desc: 'Generate draft layouts from plot and requirement inputs, then refine manually.' },
              { icon: Layers, title: 'Canonical CBM Workflow', desc: '2D editor, 3D preview, exports, and estimates share the same canonical model.' },
              { icon: ShieldCheck, title: 'Traceable Compliance Assistance', desc: 'Rule checks show status and source metadata; not official approval.' },
              { icon: Calculator, title: 'BOQ / Cost Estimation', desc: 'Material and cost estimates derived from project data; verify before procurement.' },
              { icon: Box, title: '3D Preview', desc: 'Interactive 3D visualization for spatial review of concept designs.' },
              { icon: FileDown, title: 'Drawing & Data Exports', desc: 'Export PDF/DXF/image/project data artifacts for review workflows.' },
            ].map((f) => { const Icon = f.icon; return (
              <div key={f.title} className="bg-slate-900/80 border border-slate-800/80 rounded-2xl p-6 sm:p-8 hover:border-blue-500/50 transition group">
                <div className="w-12 h-12 rounded-xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center text-blue-400 mb-6 group-hover:bg-blue-600 group-hover:text-white transition"><Icon className="w-6 h-6" /></div>
                <h4 className="text-lg font-bold text-white mb-2">{f.title}</h4><p className="text-sm text-slate-400 leading-relaxed">{f.desc}</p>
              </div>
            ); })}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section id="pricing" className="py-20 px-4 sm:px-6 lg:px-12 max-w-7xl mx-auto">
        <div className="text-center max-w-3xl mx-auto mb-12">
          <h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">Plans</h2>
          <h3 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">Pricing aligned to current catalog</h3>
          <p className="text-slate-400 text-sm sm:text-base mt-4">Paid purchases are disabled during owner-approved closed testing unless separately enabled. Prices shown are catalog values; verify active availability in-app.</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
          {plans.map((p) => (
            <div key={p.name} className="rounded-2xl p-6 flex flex-col justify-between bg-slate-900/60 border border-slate-800">
              <div>
                <div className="flex items-center justify-between mb-4 gap-2"><span className="text-sm font-bold text-white">{p.name}</span><span className="text-[10px] font-semibold px-2.5 py-1 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">{p.badge}</span></div>
                <div className="text-3xl font-extrabold text-white mb-2">{p.price}<span className="text-xs font-normal text-slate-400"> /mo</span></div>
                <p className="text-xs text-slate-400 mb-4">{p.desc}</p>
                <div className="text-xs font-semibold text-blue-400 mb-5 bg-blue-500/10 p-2.5 rounded-xl border border-blue-500/20 text-center">{p.credits}</div>
                <ul className="space-y-2 text-xs text-slate-300 mb-6">
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-blue-400 shrink-0" /> Concept generation & editing</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-blue-400 shrink-0" /> 2D/3D/BOQ/compliance assistance</li>
                  <li className="flex items-center gap-2"><CheckCircle2 className="w-4 h-4 text-blue-400 shrink-0" /> Export artifacts</li>
                </ul>
              </div>
              <button onClick={onStartDesigning} className="w-full py-3 rounded-xl font-semibold text-xs transition bg-slate-800 text-white hover:bg-slate-700 min-h-[44px]">{user ? 'Open Studio' : 'Sign In'}</button>
            </div>
          ))}
        </div>
      </section>

      <section id="faq" className="py-20 bg-[#0c1222] border-t border-slate-800/80 px-4 sm:px-6 lg:px-12">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-12"><h2 className="text-xs font-bold text-blue-400 uppercase tracking-widest mb-3">FAQ</h2><h3 className="text-3xl font-extrabold text-white tracking-tight">Important details</h3></div>
          <div className="space-y-4">
            {[
              { q: 'Are outputs construction-ready?', a: 'No. Outputs are AI-assisted concept/design artifacts. Verify dimensions, bylaws, structure, MEP, and safety with licensed professionals and local authorities before construction or permit submission.' },
              { q: 'Does compliance assistance mean approval?', a: 'No. Compliance checks are traceable assistance based on configured rules and project data. They are not official authority approval.' },
              { q: 'Are paid purchases available during closed testing?', a: 'During owner-approved closed testing, subscriptions/purchases are disabled by policy. The app may show catalog pricing for transparency, but checkout remains disabled unless separately enabled.' },
            ].map((faq) => (
              <div key={faq.q} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-6">
                <h4 className="text-base font-bold text-white mb-2 flex items-center gap-3"><HelpCircle className="w-5 h-5 text-blue-400 shrink-0" />{faq.q}</h4>
                <p className="text-sm text-slate-400 pl-8 leading-relaxed">{faq.a}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="bg-[#070a12] border-t border-slate-800 py-10 px-4 sm:px-6 lg:px-12 text-xs text-slate-500">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-6 text-center md:text-left">
          <div className="flex items-center space-x-3"><div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold"><Compass className="w-4 h-4" /></div><span className="font-bold text-white tracking-wider">NAKSHA AI</span></div>
          <div>© 2026 Naksha AI. Concept/design assistance only; verify before construction.</div>
          <div className="flex gap-4 sm:gap-6 text-slate-400">
            <button onClick={() => onOpenPolicy?.('terms')} className="hover:text-white transition min-h-[44px]">Terms</button>
            <button onClick={() => onOpenPolicy?.('privacy')} className="hover:text-white transition min-h-[44px]">Privacy</button>
            <button onClick={() => onOpenPolicy?.('billing')} className="hover:text-white transition min-h-[44px]">Billing & Credits</button>
            <button onClick={() => onOpenPolicy?.('support')} className="hover:text-white transition min-h-[44px]">Support & FAQ</button>
          </div>
        </div>
      </footer>
    </div>
  );
}

import React, { useState } from 'react';
import { Compass, Box, Calculator, Sparkles, User, Save, FileDown, FolderOpen, Layers3, FileCode2, FileJson, Image as ImageIcon, Languages, Menu, X, Home } from 'lucide-react';

export default function Header({
  projectName, setProjectName, prompt, setPrompt, onGenerate, onGenerateVariants, isGenerating,
  show3D, setShow3D, onOpenEstimator, onExportPdf, onExportDxf, onExportImage, onExportProjectData, onSavePlan, user,
  onOpenAuth, onOpenProfile, onOpenProjects, onOpenLanding, onLogout, bylawsPack, setBylawsPack, bylawsPacks = [],
  lang = 'en', setLang,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const t = (en, ur) => (lang === 'ur' ? ur : en);
  const actionBtn = 'min-h-[44px] px-3 py-2 rounded-lg text-xs font-semibold flex items-center gap-1.5';
  return (
    <header className="bg-white border-b border-slate-200 px-3 sm:px-4 py-2 shadow-sm z-30 select-none">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <button onClick={onOpenLanding} className="flex items-center gap-2 min-w-0" title={t('Home', 'ہوم')}>
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-blue-600 to-blue-700 flex items-center justify-center text-white font-bold shadow-md shrink-0"><Compass className="w-5 h-5" /></div>
            <div className="hidden sm:block min-w-0 text-left">
              <div className="font-extrabold text-slate-900 tracking-wider text-sm truncate">NAKSHA <span className="text-blue-600">AI</span></div>
              <div className="text-[9px] text-slate-400 font-medium -mt-0.5 truncate">{t('Concept Design Studio','تصوراتی ڈیزائن اسٹوڈیو')}</div>
            </div>
          </button>
          <input type="text" value={projectName} onChange={(e) => setProjectName(e.target.value)} className="hidden md:block bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 font-bold uppercase tracking-wide text-xs w-36 min-h-[44px]" placeholder={t('PROJECT NAME','پروجیکٹ نام')} />
        </div>
        <form onSubmit={(e) => { e.preventDefault(); onGenerate(); }} className="hidden lg:flex relative items-center flex-1 max-w-xl mx-2 min-w-[260px]">
          <Sparkles className="absolute left-3 w-4 h-4 text-blue-500" />
          <input type="text" value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={t('e.g. 5 Marla, 3 bedrooms, parking, open kitchen','مثال: 5 مرلہ، 3 بیڈروم، پارکنگ، اوپن کچن')} className="w-full bg-white text-slate-800 text-sm rounded-xl pl-9 pr-52 py-2.5 border border-slate-300 focus:border-blue-500 outline-none min-h-[44px]" />
          <div className="absolute right-1.5 flex gap-1.5">
            <button type="button" onClick={onGenerateVariants} disabled={isGenerating} className="px-2.5 py-2 bg-white border border-slate-200 text-slate-700 text-xs font-semibold rounded-lg flex items-center gap-1 disabled:opacity-50 min-h-[36px]"><Layers3 className="w-3.5 h-3.5" />{t('3 Options','3 آپشن')}</button>
            <button type="submit" disabled={isGenerating} className="px-3 py-2 bg-gradient-to-r from-blue-600 to-blue-700 text-white text-xs font-semibold rounded-lg flex items-center gap-1.5 disabled:opacity-50 min-h-[36px]"><Sparkles className={`w-3.5 h-3.5 ${isGenerating ? 'animate-pulse' : ''}`} />{isGenerating ? '...' : t('Generate','بنائیں')}</button>
          </div>
        </form>
        <div className="flex items-center gap-1.5">
          <button onClick={() => setLang?.(lang === 'ur' ? 'en' : 'ur')} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`} title={t('Switch language','زبان بدلیں')}><Languages className="w-3.5 h-3.5" /><span className="hidden sm:inline">{lang === 'ur' ? 'EN' : 'اردو'}</span></button>
          {user ? (
            <button onClick={onOpenProfile} className={`${actionBtn} bg-blue-50 border border-blue-200 text-slate-800`}><User className="w-3.5 h-3.5" /><span className="hidden sm:inline max-w-[120px] truncate">{user.username}</span><span className="text-blue-700">{user.credits ?? 0}cr</span></button>
          ) : (
            <button onClick={onOpenAuth} className={`${actionBtn} bg-blue-600 text-white`}><User className="w-3.5 h-3.5" />{t('Sign In','سائن ان')}</button>
          )}
          <button onClick={() => setMobileOpen((v) => !v)} className="lg:hidden min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-lg border border-slate-200 text-slate-700" aria-label="Menu">{mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}</button>
        </div>
      </div>

      <div className={`${mobileOpen ? 'block' : 'hidden'} lg:block mt-2`}>
        <div className="lg:hidden mb-2 space-y-2">
          <input type="text" value={projectName} onChange={(e) => setProjectName(e.target.value)} className="w-full bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 font-bold uppercase tracking-wide text-xs min-h-[44px]" placeholder={t('PROJECT NAME','پروجیکٹ نام')} />
          <form onSubmit={(e) => { e.preventDefault(); onGenerate(); setMobileOpen(false); }} className="space-y-2">
            <input type="text" value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={t('Describe your plan','اپنے پلان کی تفصیل لکھیں')} className="w-full bg-white text-slate-800 text-sm rounded-xl px-3 py-2.5 border border-slate-300 focus:border-blue-500 outline-none min-h-[44px]" />
            <div className="flex gap-2">
              <button type="button" onClick={() => { onGenerateVariants(); setMobileOpen(false); }} disabled={isGenerating} className={`${actionBtn} bg-white border border-slate-200 text-slate-700 flex-1 justify-center`}><Layers3 className="w-3.5 h-3.5" />{t('3 Options','3 آپشن')}</button>
              <button type="submit" disabled={isGenerating} className={`${actionBtn} bg-blue-600 text-white flex-1 justify-center`}><Sparkles className="w-3.5 h-3.5" />{isGenerating ? '...' : t('Generate','بنائیں')}</button>
            </div>
          </form>
        </div>
        <div className="flex flex-wrap gap-1.5 items-center">
          <select value={bylawsPack || 'pakistan_generic'} onChange={(e) => setBylawsPack?.(e.target.value)} className="text-[11px] border border-slate-200 rounded-lg px-2 py-2 bg-white min-h-[44px] max-w-full sm:max-w-52">
            {bylawsPacks.length ? bylawsPacks.map((p) => <option key={p.id} value={p.id}>{p.name}</option>) : <option value="pakistan_generic">Pakistan Generic</option>}
          </select>
          <button onClick={() => setShow3D(!show3D)} className={`${actionBtn} ${show3D ? 'bg-blue-600 text-white' : 'bg-white text-slate-700 border border-slate-200'}`}><Box className="w-3.5 h-3.5" />3D</button>
          <button onClick={onOpenEstimator} className={`${actionBtn} bg-white text-emerald-700 border border-slate-200`}><Calculator className="w-3.5 h-3.5" />BOQ</button>
          <button onClick={onExportPdf} className={`${actionBtn} bg-orange-500 text-white`}><FileDown className="w-3.5 h-3.5" />PDF</button>
          <button onClick={onExportDxf} className={`${actionBtn} bg-slate-700 text-white`}><FileCode2 className="w-3.5 h-3.5" />DXF</button>
          <button onClick={onExportImage} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`}><ImageIcon className="w-3.5 h-3.5" />PNG</button>
          <button onClick={onExportProjectData} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`}><FileJson className="w-3.5 h-3.5" />DATA</button>
          <button onClick={user ? onSavePlan : onOpenAuth} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`}><Save className="w-3.5 h-3.5" />{t('Save','محفوظ')}</button>
          <button onClick={user ? onOpenProjects : onOpenAuth} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`}><FolderOpen className="w-3.5 h-3.5" />{t('Projects','پروجیکٹس')}</button>
          <button onClick={onOpenLanding} className={`${actionBtn} bg-white text-slate-700 border border-slate-200`}><Home className="w-3.5 h-3.5" />{t('Home','ہوم')}</button>
          {user && <button onClick={onLogout} className={`${actionBtn} bg-white text-red-600 border border-red-200`}>{t('Logout','لاگ آؤٹ')}</button>}
        </div>
        <p className="text-[10px] text-slate-500 mt-2">{t('Concept/design assistance only. Verify with licensed professionals and local authorities before construction.', 'صرف تصوراتی/ڈیزائن معاونت۔ تعمیر سے پہلے اہل پیشہ ور افراد اور مقامی اتھارٹیز سے تصدیق کریں۔')}</p>
      </div>
    </header>
  );
}

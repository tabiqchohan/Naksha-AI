import React, { useMemo, useState } from 'react';
import { X, ShieldCheck, FileText, Scale, CreditCard, AlertTriangle, Database, HelpCircle, Mail, Bug, MessageSquare, ExternalLink } from 'lucide-react';
import { FAQ_ITEMS, LEGAL_LAST_UPDATED, LEGAL_REVIEW_STATUS, LEGAL_VERSION, POLICIES, SUPPORT_INFO } from '../lib/legalContent';

const ICONS = { terms: FileText, privacy: ShieldCheck, billing: CreditCard, refunds: Scale, credits: CreditCard, aup: AlertTriangle, 'ai-disclaimer': AlertTriangle, 'engineering-disclaimer': Scale, 'data-retention': Database };
const Section = ({ title, body }) => (<section className="space-y-1"><h4 className="font-semibold text-slate-800 text-sm">{title}</h4><p className="text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">{body}</p></section>);

export default function PolicyCenterModal({ isOpen, onClose, initialTab = 'terms' }) {
  const [tab, setTab] = useState(initialTab);
  const [prevOpen, setPrevOpen] = useState(isOpen);
  const [prevInitial, setPrevInitial] = useState(initialTab);
  if (isOpen !== prevOpen || initialTab !== prevInitial) { setPrevOpen(isOpen); setPrevInitial(initialTab); if (isOpen) setTab(initialTab); }
  const activePolicy = useMemo(() => POLICIES.find((p) => p.id === tab) || POLICIES[0], [tab]);
  if (!isOpen) return null;
  const supportConfigured = Boolean(SUPPORT_INFO.supportEmail || SUPPORT_INFO.bugReportUrl || SUPPORT_INFO.feedbackUrl);
  const mailto = SUPPORT_INFO.supportEmail ? `mailto:${SUPPORT_INFO.supportEmail}?subject=${encodeURIComponent('Naksha AI Support Request')}` : '';
  const bugMailto = SUPPORT_INFO.supportEmail ? `mailto:${SUPPORT_INFO.supportEmail}?subject=${encodeURIComponent('Naksha AI Bug Report')}&body=${encodeURIComponent('Summary:\nSteps to reproduce:\nExpected:\nActual:\nDevice/Browser:\nProject ID:\nScreenshots:')}` : '';
  const feedbackMailto = SUPPORT_INFO.supportEmail ? `mailto:${SUPPORT_INFO.supportEmail}?subject=${encodeURIComponent('Naksha AI Feedback')}` : '';
  return (
    <div className="fixed inset-0 z-[1000] bg-black/60 backdrop-blur-sm flex items-center justify-center p-3 sm:p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-6xl max-h-[92vh] flex flex-col overflow-hidden">
        <div className="px-4 sm:px-6 py-4 border-b border-slate-100 flex items-center justify-between bg-slate-50 gap-3">
          <div><div className="flex items-center gap-2 text-slate-800 font-bold"><ShieldCheck className="w-5 h-5 text-blue-600" /><span>Legal, Policies & Support</span></div><p className="text-xs text-slate-500 mt-1">Version {LEGAL_VERSION} | Last updated {LEGAL_LAST_UPDATED} | {LEGAL_REVIEW_STATUS}</p></div>
          <button onClick={onClose} className="p-2 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-200/50 transition min-h-[44px] min-w-[44px] flex items-center justify-center" aria-label="Close"><X className="w-5 h-5" /></button>
        </div>
        <div className="flex flex-col md:flex-row min-h-0 flex-1">
          <aside className="md:w-72 border-b md:border-b-0 md:border-r border-slate-100 p-3 overflow-y-auto bg-white">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 px-2 mb-2">Policies</div>
            <div className="grid grid-cols-2 md:grid-cols-1 gap-1">
              {POLICIES.map((p) => { const Icon = ICONS[p.id] || FileText; const active = tab === p.id; return <button key={p.id} onClick={() => setTab(p.id)} className={`text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 min-h-[44px] ${active ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-slate-600 hover:bg-slate-50'}`}><Icon className="w-4 h-4 shrink-0" /><span className="leading-tight">{p.title}</span></button>; })}
              <button onClick={() => setTab('faq')} className={`text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 min-h-[44px] ${tab === 'faq' ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-slate-600 hover:bg-slate-50'}`}><HelpCircle className="w-4 h-4 shrink-0" />FAQ</button>
              <button onClick={() => setTab('support')} className={`text-left px-3 py-2 rounded-lg text-sm flex items-center gap-2 min-h-[44px] ${tab === 'support' ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-slate-600 hover:bg-slate-50'}`}><Mail className="w-4 h-4 shrink-0" />Support & Help</button>
            </div>
          </aside>
          <main className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4">
            {tab === 'faq' ? (
              <div className="space-y-4"><div><h3 className="text-xl font-bold text-slate-800">Frequently Asked Questions</h3><p className="text-sm text-slate-500">Answers reflect verified current behavior; unavailable/owner-dependent items are marked NOT VERIFIED. Legal review is pending.</p></div>
                {FAQ_ITEMS.map((item) => <div key={item.q} className="border border-slate-200 rounded-xl p-4 bg-slate-50/50"><h4 className="font-semibold text-slate-800 text-sm mb-1">{item.q}</h4><p className="text-sm text-slate-600 leading-relaxed">{item.a}</p></div>)}
              </div>
            ) : tab === 'support' ? (
              <div className="space-y-4">
                <div><h3 className="text-xl font-bold text-slate-800">Support, Bug Reporting & Feedback</h3><p className="text-sm text-slate-500">Support is only marked operational with owner-confirmed contact details configured.</p></div>
                <div className={`rounded-xl border p-4 ${supportConfigured ? 'bg-green-50 border-green-200' : 'bg-amber-50 border-amber-200'}`}><p className="text-sm font-semibold text-slate-800">Channel status: {supportConfigured ? 'Configured (owner-provided)' : SUPPORT_INFO.channelStatus}</p><p className="text-sm text-slate-600 mt-1">{supportConfigured ? `Support contact: ${SUPPORT_INFO.supportEmail || SUPPORT_INFO.bugReportUrl || SUPPORT_INFO.feedbackUrl}` : SUPPORT_INFO.ownerDependency}</p></div>
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="border border-slate-200 rounded-xl p-4 space-y-2"><div className="flex items-center gap-2 font-semibold text-slate-800"><Bug className="w-4 h-4 text-blue-600" />Bug report</div><p className="text-sm text-slate-600">Include summary, steps, expected/actual, device/browser, project ID, screenshots.</p>{bugMailto ? <a href={bugMailto} className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline">Open bug report email <ExternalLink className="w-3 h-3" /></a> : <p className="text-xs text-amber-700">NOT VERIFIED: owner support email not configured.</p>}</div>
                  <div className="border border-slate-200 rounded-xl p-4 space-y-2"><div className="flex items-center gap-2 font-semibold text-slate-800"><MessageSquare className="w-4 h-4 text-blue-600" />Feedback</div><p className="text-sm text-slate-600">Share usability/workflow feedback. Do not include secrets or unnecessary sensitive data.</p>{feedbackMailto ? <a href={feedbackMailto} className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline">Send feedback <ExternalLink className="w-3 h-3" /></a> : <p className="text-xs text-amber-700">NOT VERIFIED: owner support email not configured.</p>}</div>
                  <div className="border border-slate-200 rounded-xl p-4 space-y-2"><div className="flex items-center gap-2 font-semibold text-slate-800"><CreditCard className="w-4 h-4 text-blue-600" />Billing & credits</div><p className="text-sm text-slate-600">Closed testing: purchases disabled. For credit discrepancies include account email, time, project ID, and ledger details.</p>{mailto ? <a href={mailto} className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline">Contact billing support <ExternalLink className="w-3 h-3" /></a> : <p className="text-xs text-amber-700">NOT VERIFIED: owner support email not configured.</p>}</div>
                  <div className="border border-slate-200 rounded-xl p-4 space-y-2"><div className="flex items-center gap-2 font-semibold text-slate-800"><Database className="w-4 h-4 text-blue-600" />Account/data deletion</div><p className="text-sm text-slate-600">Project deletion is available in-app for owned projects. Account/data deletion requires support handling; no verified self-service account deletion endpoint.</p>{mailto ? <a href={mailto} className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline">Request data deletion <ExternalLink className="w-3 h-3" /></a> : <p className="text-xs text-amber-700">NOT VERIFIED: owner support email not configured.</p>}</div>
                </div>
                <div className="text-xs text-slate-500 border border-slate-200 rounded-lg p-3 bg-slate-50">Do not send passwords, API keys, payment secrets, or unnecessary sensitive personal data. Identity verification may be required for legal/deletion requests.</div>
              </div>
            ) : (
              <div className="space-y-4"><div><h3 className="text-xl font-bold text-slate-800">{activePolicy.title}</h3><p className="text-sm text-slate-500">{activePolicy.summary}</p></div><div className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">{LEGAL_REVIEW_STATUS}</div>{activePolicy.sections.map(([title, body]) => <Section key={title} title={title} body={body} />)}</div>
            )}
          </main>
        </div>
      </div>
    </div>
  );
}

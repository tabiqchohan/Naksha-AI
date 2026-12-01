import React from 'react';
import { X, ShieldAlert, Info } from 'lucide-react';

const STATUS_CLASSES = {
  PASS: 'bg-green-100 text-green-700',
  FAIL: 'bg-red-100 text-red-700',
  WARNING: 'bg-amber-100 text-amber-700',
  NOT_EVALUATED: 'bg-slate-100 text-slate-600',
  NOT_DETERMINED: 'bg-slate-100 text-slate-600',
};

export default function ComplianceModal({ isOpen, onClose, report, summary, onRunCompliance, loading }) {
  if (!isOpen || !report) return null;
  const checks = report.checks || [];
  const counts = summary || {};

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-6xl overflow-hidden flex flex-col max-h-[92vh]">
        <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="p-2 rounded-lg bg-amber-500/20 text-amber-400"><ShieldAlert className="w-5 h-5" /></div>
            <div>
              <h3 className="font-bold text-base">Bylaw Compliance Assistance</h3>
              <p className="text-xs text-slate-400">
                {report.jurisdictionName} · {report.jurisdictionStatus} · {report.ruleSetVersion}
              </p>
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 text-slate-400 hover:text-white rounded-lg"><X className="w-5 h-5" /></button>
        </div>

        <div className="p-6 overflow-y-auto space-y-5">
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-[11px] text-amber-900 flex gap-2">
            <Info className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <span>{report.disclaimer}</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200"><span className="text-[10px] uppercase text-slate-500 block">Display status</span><b className="text-sm text-slate-900">{report.displayStatus}</b></div>
            <div className="p-3 rounded-xl bg-green-50 border border-green-200"><span className="text-[10px] uppercase text-green-700 block">Pass</span><b className="text-sm text-green-900">{counts.PASS || 0}</b></div>
            <div className="p-3 rounded-xl bg-red-50 border border-red-200"><span className="text-[10px] uppercase text-red-700 block">Fail</span><b className="text-sm text-red-900">{counts.FAIL || 0}</b></div>
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200"><span className="text-[10px] uppercase text-amber-700 block">Warning</span><b className="text-sm text-amber-900">{counts.WARNING || 0}</b></div>
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200"><span className="text-[10px] uppercase text-slate-500 block">Not evaluated</span><b className="text-sm text-slate-900">{counts.NOT_EVALUATED || 0}</b></div>
          </div>

          {report.jurisdictionStatus === 'UNSUPPORTED' && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-[11px] text-red-800">
              <b>Compliance cannot be evaluated.</b> No configured rules exist for this jurisdiction.
              Missing rules: {(report.missingRules || []).join(', ') || 'all configured rule IDs'}.
            </div>
          )}

          {report.missingRules?.length > 0 && report.jurisdictionStatus !== 'UNSUPPORTED' && (
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-[11px] text-slate-700">
              <b>Not evaluated:</b> {report.missingRules.join(', ')}
            </div>
          )}

          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="min-w-full text-left text-[11px]">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="p-2">Rule</th>
                  <th className="p-2">Status</th>
                  <th className="p-2">Actual / Required</th>
                  <th className="p-2">Source / Effective date</th>
                  <th className="p-2">Explanation</th>
                </tr>
              </thead>
              <tbody>
                {checks.map((check) => (
                  <tr key={check.ruleId} className="border-t border-slate-100 align-top">
                    <td className="p-2"><b>{check.title}</b><div className="text-slate-500">{check.ruleId} · {check.category}</div><div className="text-slate-400">{check.jurisdictionId} · {check.provenance}</div></td>
                    <td className="p-2"><span className={`px-2 py-0.5 rounded-full ${STATUS_CLASSES[check.status] || STATUS_CLASSES.NOT_EVALUATED}`}>{check.status}</span></td>
                    <td className="p-2">{check.actual}<div className="text-slate-500">{check.required}</div></td>
                    <td className="p-2 text-slate-600">{check.sourceReference}<div>{check.effectiveDate}</div><div className="text-slate-400">{check.sourceType} · {check.ruleVersion}</div></td>
                    <td className="p-2 text-slate-600">{check.explanation}{check.sourceEntityIds?.length > 0 && <div className="text-slate-400">CBM: {check.sourceEntityIds.join(', ')}</div>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {checks.length === 0 && <div className="p-4 text-center text-[11px] text-slate-500">No rules were evaluated.</div>}
          </div>

          {report.notes?.length > 0 && (
            <div className="text-[10px] text-slate-500 space-y-1">
              {report.notes.map((note, index) => <div key={index}>• {note}</div>)}
            </div>
          )}

          <div className="flex justify-end gap-2">
            <button onClick={onClose} className="px-4 py-2 text-xs rounded-lg border border-slate-300 text-slate-700">Close</button>
            <button onClick={onRunCompliance} disabled={loading} className="px-4 py-2 text-xs rounded-lg bg-blue-600 text-white disabled:opacity-50">{loading ? 'Checking...' : 'Re-run compliance check'}</button>
          </div>
        </div>
      </div>
    </div>
  );
}

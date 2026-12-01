const SENSITIVE_KEY_RE = /(password|token|secret|api[_-]?key|authorization|cookie|email|address|prompt|project|content|floor|cbm)/i;

function env(name) {
  try { return import.meta.env?.[name]; } catch { return undefined; }
}

const PROVIDER = (env('VITE_ANALYTICS_PROVIDER') || 'none').toLowerCase();
const GA_ID = env('VITE_GA_MEASUREMENT_ID') || '';
const PLAUSIBLE_DOMAIN = env('VITE_PLAUSIBLE_DOMAIN') || '';
const DEBUG = String(env('VITE_ANALYTICS_DEBUG') || '').toLowerCase() === 'true';

export const ANALYTICS_EVENTS = Object.freeze({
  VISIT: 'site_visit',
  SIGNUP: 'signup_completed',
  FIRST_PLAN: 'first_plan_generated',
  FIRST_EXPORT: 'first_export_completed',
});

const DEDUPE_SESSION = new Set();
const DEDUPE_STORAGE_PREFIX = 'nakshai_evt_';

function canStorage() {
  try { return typeof window !== 'undefined' && !!window.localStorage; } catch { return false; }
}

export function sanitizeAnalyticsPayload(payload = {}) {
  const out = {};
  for (const [k, v] of Object.entries(payload || {})) {
    if (SENSITIVE_KEY_RE.test(k)) continue;
    if (v == null) continue;
    const t = typeof v;
    if (t === 'string') out[k] = v.length > 120 ? v.slice(0, 120) : v;
    else if (t === 'number' || t === 'boolean') out[k] = v;
  }
  return out;
}

function dedupeKey(event, payload, dedupe) {
  if (dedupe === false) return null;
  if (typeof dedupe === 'string' && dedupe) return `${event}:${dedupe}`;
  if (dedupe && typeof dedupe === 'object' && dedupe.key) return `${event}:${dedupe.key}`;
  // default: once per session for funnel milestones
  return `${event}:session`;
}

export function shouldEmitEvent(event, payload = {}, dedupe = 'session') {
  const key = dedupeKey(event, payload, dedupe);
  if (!key) return true;
  if (DEDUPE_SESSION.has(key)) return false;
  if (canStorage()) {
    const storageKey = DEDUPE_STORAGE_PREFIX + key;
    try {
      if (window.localStorage.getItem(storageKey) === '1') {
        DEDUPE_SESSION.add(key);
        return false;
      }
    } catch {}
  }
  markEmitted(event, payload, dedupe);
  return true;
}

function markEmitted(event, payload = {}, dedupe = 'session') {
  const key = dedupeKey(event, payload, dedupe);
  if (!key) return;
  DEDUPE_SESSION.add(key);
  if (canStorage()) {
    try { window.localStorage.setItem(DEDUPE_STORAGE_PREFIX + key, '1'); } catch {}
  }
}

function emitToProvider(event, payload) {
  if (typeof window === 'undefined') return { emitted: false, provider: PROVIDER, reason: 'no-window' };
  if (PROVIDER === 'ga4' && GA_ID && typeof window.gtag === 'function') {
    window.gtag('event', event, payload);
    return { emitted: true, provider: 'ga4' };
  }
  if (PROVIDER === 'plausible' && PLAUSIBLE_DOMAIN && typeof window.plausible === 'function') {
    window.plausible(event, { props: payload });
    return { emitted: true, provider: 'plausible' };
  }
  if (PROVIDER === 'none' || !PROVIDER) return { emitted: false, provider: 'none', reason: 'not-configured' };
  return { emitted: false, provider: PROVIDER, reason: 'provider-runtime-missing' };
}

export function trackEvent(event, payload = {}, options = {}) {
  const safe = sanitizeAnalyticsPayload(payload);
  const dedupe = options.dedupe ?? 'session';
  if (!shouldEmitEvent(event, safe, dedupe)) {
    return { ok: true, skipped: true, reason: 'deduped', event, payload: safe };
  }
  markEmitted(event, safe, dedupe);
  const result = emitToProvider(event, safe);
  if (DEBUG && typeof console !== 'undefined') console.info('[analytics]', event, safe, result);
  return { ok: true, skipped: false, event, payload: safe, ...result };
}

export function trackVisit() {
  return trackEvent(ANALYTICS_EVENTS.VISIT, { page: 'landing', source: 'web' }, { dedupe: 'session' });
}
export function trackSignupCompleted(method = 'password') {
  return trackEvent(ANALYTICS_EVENTS.SIGNUP, { method }, { dedupe: 'session' });
}
export function trackFirstPlanGenerated() {
  return trackEvent(ANALYTICS_EVENTS.FIRST_PLAN, { result: 'success' }, { dedupe: 'session' });
}
export function trackFirstExportCompleted(format = 'unknown') {
  const safeFormat = ['pdf', 'dxf', 'image', 'project'].includes(format) ? format : 'unknown';
  return trackEvent(ANALYTICS_EVENTS.FIRST_EXPORT, { format: safeFormat, result: 'success' }, { dedupe: 'session' });
}

export function __resetAnalyticsForTests() {
  DEDUPE_SESSION.clear();
  if (canStorage()) {
    try {
      const keys = [];
      for (let i = 0; i < window.localStorage.length; i++) {
        const k = window.localStorage.key(i);
        if (k && k.startsWith(DEDUPE_STORAGE_PREFIX)) keys.push(k);
      }
      keys.forEach((k) => window.localStorage.removeItem(k));
    } catch {}
  }
}

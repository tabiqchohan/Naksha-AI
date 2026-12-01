import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ANALYTICS_EVENTS,
  __resetAnalyticsForTests,
  sanitizeAnalyticsPayload,
  shouldEmitEvent,
  trackEvent,
  trackFirstExportCompleted,
  trackFirstPlanGenerated,
  trackSignupCompleted,
  trackVisit,
} from './analytics.js';

function setupBrowser() {
  const store = new Map();
  globalThis.window = {
    localStorage: {
      getItem: (k) => (store.has(k) ? store.get(k) : null),
      setItem: (k, v) => { store.set(k, String(v)); },
      removeItem: (k) => { store.delete(k); },
      key: (i) => Array.from(store.keys())[i] ?? null,
      get length() { return store.size; },
    },
  };
  return store;
}

test('sanitizeAnalyticsPayload strips sensitive keys and truncates strings', () => {
  const out = sanitizeAnalyticsPayload({
    password: 'secret',
    token: 'abc',
    email: 'a@b.com',
    prompt: 'my house',
    page: 'landing',
    format: 'pdf',
    long: 'x'.repeat(200),
  });
  assert.equal(out.password, undefined);
  assert.equal(out.token, undefined);
  assert.equal(out.email, undefined);
  assert.equal(out.prompt, undefined);
  assert.equal(out.page, 'landing');
  assert.equal(out.format, 'pdf');
  assert.equal(out.long.length, 120);
});

test('funnel events dedupe by session/storage', () => {
  setupBrowser();
  __resetAnalyticsForTests();
  const a = trackVisit();
  const b = trackVisit();
  assert.equal(a.skipped, false);
  assert.equal(b.skipped, true);
  assert.equal(b.reason, 'deduped');

  const s1 = trackSignupCompleted('password');
  const s2 = trackSignupCompleted('password');
  assert.equal(s1.event, ANALYTICS_EVENTS.SIGNUP);
  assert.equal(s2.skipped, true);

  const p1 = trackFirstPlanGenerated();
  const p2 = trackFirstPlanGenerated();
  assert.equal(p1.event, ANALYTICS_EVENTS.FIRST_PLAN);
  assert.equal(p2.skipped, true);

  const e1 = trackFirstExportCompleted('pdf');
  const e2 = trackFirstExportCompleted('dxf');
  assert.equal(e1.event, ANALYTICS_EVENTS.FIRST_EXPORT);
  assert.equal(e2.skipped, true); // first successful export only
});

test('shouldEmitEvent respects explicit dedupe key', () => {
  setupBrowser();
  __resetAnalyticsForTests();
  assert.equal(shouldEmitEvent('x', {}, { key: 'a' }), true);
  assert.equal(shouldEmitEvent('x', {}, { key: 'a' }), false);
  assert.equal(shouldEmitEvent('x', {}, { key: 'b' }), true);
});

test('trackEvent returns not-configured when provider is none', () => {
  setupBrowser();
  __resetAnalyticsForTests();
  const res = trackEvent('custom_event', { ok: true }, { dedupe: false });
  assert.equal(res.skipped, false);
  assert.equal(res.provider, 'none');
});

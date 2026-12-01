import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

import { validateCbm } from '../services/api';
import { clone, commitHistory, createHistory, redoHistory, undoHistory, validateCbmDraft } from '../lib/cbmEditor';

function normalizeResult(result) {
  if (result && typeof result === 'object' && 'cbm' in result) return result;
  return { cbm: result, warnings: [] };
}

export default function useCbmEditor(initialCbm) {
  const [history, setHistory] = useState(() => createHistory(initialCbm));
  const historyRef = useRef(history);
  const [selection, setSelection] = useState(null);
  const [validation, setValidation] = useState({ status: 'idle', errors: [], warnings: [] });
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    historyRef.current = history;
  }, [history]);

  const cbm = history.present;

  const load = useCallback((nextCbm, options = {}) => {
    const nextState = createHistory(nextCbm);
    historyRef.current = nextState;
    setHistory(nextState);
    setSelection(null);
    setValidation({ status: 'idle', errors: [], warnings: [] });
    setDirty(options.markDirty === true);
  }, []);

  const commit = useCallback(async (operation, options = {}) => {
    const current = historyRef.current.present;
    let candidate;
    let operationWarnings = [];
    try {
      const result = normalizeResult(operation(clone(current)));
      candidate = result.cbm;
      operationWarnings = result.warnings || [];
    } catch (error) {
      const errors = [error?.message || 'The requested edit could not be applied.'];
      setValidation({ status: 'invalid', errors, warnings: [] });
      return { ok: false, errors, warnings: [] };
    }

    const draftValidation = validateCbmDraft(candidate);
    if (!draftValidation.is_valid) {
      setValidation({ status: 'invalid', errors: draftValidation.errors, warnings: operationWarnings });
      return { ok: false, errors: draftValidation.errors, warnings: operationWarnings };
    }

    try {
      const canonical = options.validator ? await options.validator(candidate) : await validateCbm(candidate);
      if (!canonical?.is_valid) {
        const errors = canonical?.errors?.length ? canonical.errors : ['The canonical validator rejected this edit.'];
        setValidation({ status: 'invalid', errors, warnings: canonical?.warnings || operationWarnings });
        return { ok: false, errors, warnings: canonical?.warnings || operationWarnings };
      }
      const nextState = commitHistory(historyRef.current, candidate);
      historyRef.current = nextState;
      setHistory(nextState);
      setDirty(true);
      const warnings = [...(canonical.warnings || []), ...operationWarnings];
      setValidation({ status: 'valid', errors: [], warnings });
      return { ok: true, cbm: candidate, warnings };
    } catch (error) {
      const errors = [error?.message || 'Canonical validation failed. The edit was not applied.'];
      setValidation({ status: 'invalid', errors, warnings: operationWarnings });
      return { ok: false, errors, warnings: operationWarnings };
    }
  }, []);

  const undo = useCallback(() => {
    const nextState = undoHistory(historyRef.current);
    if (nextState === historyRef.current) return false;
    historyRef.current = nextState;
    setHistory(nextState);
    setDirty(true);
    setValidation({ status: 'idle', errors: [], warnings: [] });
    setSelection(null);
    return true;
  }, []);

  const redo = useCallback(() => {
    const nextState = redoHistory(historyRef.current);
    if (nextState === historyRef.current) return false;
    historyRef.current = nextState;
    setHistory(nextState);
    setDirty(true);
    setValidation({ status: 'idle', errors: [], warnings: [] });
    setSelection(null);
    return true;
  }, []);

  const markSaved = useCallback(() => {
    setDirty(false);
    setValidation((previous) => ({ ...previous, status: 'saved' }));
  }, []);

  return useMemo(() => ({
    cbm,
    selection,
    setSelection,
    validation,
    dirty,
    commit,
    load,
    undo,
    redo,
    markSaved,
    canUndo: history.past.length > 0,
    canRedo: history.future.length > 0,
  }), [cbm, selection, validation, dirty, commit, load, undo, redo, markSaved, history.past.length, history.future.length]);
}

import React, { Suspense, lazy, useEffect, useMemo, useState } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import FloorPlan2DCanvas from './components/FloorPlan2DCanvas';
import useCbmEditor from './hooks/useCbmEditor';
import { createRoom as createCbmRoom, fromLegacyPlan, toLegacyPlan, updateSiteDimensions } from './lib/cbmEditor';

const Model3DView = lazy(() => import('./components/Model3DView'));
const MaterialCostModal = lazy(() => import('./components/MaterialCostModal'));
const ComplianceModal = lazy(() => import('./components/ComplianceModal'));
const AuthModal = lazy(() => import('./components/AuthModal'));
const ProfileModal = lazy(() => import('./components/ProfileModal'));
const ProjectsModal = lazy(() => import('./components/ProjectsModal'));
const BuyCreditsModal = lazy(() => import('./components/BuyCreditsModal'));
const PolicyCenterModal = lazy(() => import('./components/PolicyCenterModal'));
const LandingPage = lazy(() => import('./components/LandingPage'));
import {
  confirmEmailVerification,
  downloadArchitecturalDxf,
  downloadArchitecturalImage,
  downloadArchitecturalPdf,
  downloadCbmEstimate,
  downloadProjectData,
  evaluateCbmCompliance,
  generateFloorPlan,
  generatePlanVariants,
  getBylawsPacks,
  getCbmEstimate,
  getMe,
  getProject,
  listCbmEstimateVersions,
  listProjects,
  saveCbmEstimateSnapshot,
  saveProject,
  updateProject,
  verifyPayment,
} from './services/api';
import { M7_RATE_PROFILE_IDS } from './lib/m7Estimates';
import { trackVisit, trackSignupCompleted, trackFirstPlanGenerated, trackFirstExportCompleted } from './lib/analytics';
import { M8_COMPLIANCE_DISCLAIMER, normalizeComplianceReport, summarizeCompliance } from './lib/m8Compliance';
import {
  M9_REVISION_CONFLICT_MESSAGE,
  buildRevisionAwareSavePayload,
  buildProjectUpdateRequest,
  isRevisionConflict,
  normalizeRevision,
  shouldClearStoredSession,
} from './lib/m9Platform';

const DEFAULT_PLOT = { width: 50, length: 60, unit: 'feet', marla_size: 13.3, total_area_sqft: 3000 };
const DISCLAIMER = 'AI-generated concept. Verify dimensions/bylaws with licensed architect/engineer and local authority before construction.';
const INITIAL_LEGACY_PLAN = {
  id: 'web_editor_draft',
  title: 'Modern Home',
  plot: DEFAULT_PLOT,
  rooms: [
    { id: 'r_master1', name: 'MASTER BED 1', type: 'master_bedroom', x: 0, y: 0, width: 26, length: 32, color: '#3B82F6' },
    { id: 'r_master2', name: 'MASTER BED 2', type: 'bedroom', x: 0, y: 32, width: 26, length: 28, color: '#60A5FA' },
    { id: 'r_bath1', name: 'BATH', type: 'attached_bath', x: 26, y: 0, width: 10, length: 18, color: '#14B8A6' },
    { id: 'r_kitchen', name: 'KITCHEN', type: 'kitchen', x: 36, y: 0, width: 14, length: 32, color: '#F59E0B' },
    { id: 'r_living', name: 'LIVING ROOM', type: 'living_room', x: 26, y: 32, width: 24, length: 28, color: '#8B5CF6' },
  ],
  doors: [
    { id: 'd1', room_name: 'MASTER BED 1', wall: 'east', position: 28, width: 3.5 },
    { id: 'd2', room_name: 'MASTER BED 2', wall: 'east', position: 2, width: 3.5 },
    { id: 'd3', room_name: 'BATH', wall: 'south', position: 1, width: 2.5 },
    { id: 'd4', room_name: 'KITCHEN', wall: 'west', position: 28, width: 3.5 },
    { id: 'd5', room_name: 'LIVING ROOM', wall: 'south', position: 12, width: 4.0 },
  ],
  windows: [],
  floors: 1,
};
const INITIAL_CBM = fromLegacyPlan(INITIAL_LEGACY_PLAN);

function readStoredUser() {
  try {
    const raw = localStorage.getItem('nakshai_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function clearStoredSession() {
  localStorage.removeItem('nakshai_token');
  localStorage.removeItem('nakshai_user');
}

function readInitialPayment() {
  const params = new URLSearchParams(window.location.search);
  const payment = params.get('payment');
  const txn = params.get('txn');
  const resetToken = params.get('reset_token') || '';
  const verifyToken = params.get('verify_token') || '';
  const view = params.get('view') || '';
  if (payment === 'cancel') localStorage.removeItem('nakshai_pending_txn');
  else if (txn) localStorage.setItem('nakshai_pending_txn', txn);
  const needsAuth = (payment === 'success' || payment === 'pending') && !localStorage.getItem('nakshai_token');
  return { payment, txn, needsAuth, resetToken, verifyToken, view };
}

export default function App() {
  const [user, setUser] = useState(readStoredUser);
  const [initialPayment] = useState(readInitialPayment);
  const [isAuthOpen, setIsAuthOpen] = useState(initialPayment.needsAuth || Boolean(initialPayment.resetToken));
  const [resetToken, setResetToken] = useState(initialPayment.resetToken);
  const [isProfileOpen, setIsProfileOpen] = useState(false);
  const [isProjectsOpen, setIsProjectsOpen] = useState(false);
  const [isBuyCreditsOpen, setIsBuyCreditsOpen] = useState(false);
  const [policyTab, setPolicyTab] = useState('terms');
  const [isPolicyOpen, setIsPolicyOpen] = useState(false);
  const [view, setView] = useState(() => {
    if (initialPayment.view === 'studio') return 'studio';
    if (initialPayment.needsAuth || initialPayment.resetToken) return 'landing';
    return localStorage.getItem('nakshai_token') ? 'studio' : 'landing';
  });
  const [lang, setLang] = useState(localStorage.getItem('nakshai_lang') || 'en');
  const [projectName, setProjectName] = useState('MODERN HOME');
  const [prompt, setPrompt] = useState('Generate 3 Bed, 2 Bath open layout for 50x40 plot.');
  const [isGenerating, setIsGenerating] = useState(false);
  const [show3D, setShow3D] = useState(false);
  const [activeLevelId, setActiveLevelId] = useState(null);
  const [isEstimatorOpen, setIsEstimatorOpen] = useState(false);
  const [isComplianceOpen, setIsComplianceOpen] = useState(false);
  const [complianceReport, setComplianceReport] = useState(null);
  const [complianceLoading, setComplianceLoading] = useState(false);
  const editor = useCbmEditor(INITIAL_CBM);
  const {
    cbm,
    selection,
    setSelection,
    validation,
    dirty,
    commit,
    load,
    undo,
    redo,
    canUndo,
    canRedo,
    markSaved,
  } = editor;
  const legacyPlan = useMemo(() => toLegacyPlan(cbm), [cbm]);
  const plot = legacyPlan.plot;
  const rooms = legacyPlan.rooms;
  const doors = legacyPlan.doors;
  const windows = legacyPlan.windows;
  const [selectedPreset, setSelectedPreset] = useState('mockup_50x60');
  const [buildingType, setBuildingType] = useState('house');
  const [floors, setFloors] = useState(1);
  const [projectId, setProjectId] = useState(null);
  const [projectRevision, setProjectRevision] = useState(null);
  const [saveState, setSaveState] = useState('idle');
  const [bylawsPack, setBylawsPack] = useState('pakistan_generic');
  const [bylawsPacks, setBylawsPacks] = useState([]);
  const [bylawsReport, setBylawsReport] = useState(null);
  const [vastuReport, setVastuReport] = useState(null);
  const [impactSummary, setImpactSummary] = useState(null);
  const [variants, setVariants] = useState([]);
  const [variantCompare, setVariantCompare] = useState([]);
  const [statusMessage, setStatusMessage] = useState(() => {
    if (initialPayment.payment === 'cancel') return 'Payment cancelled.';
    if (initialPayment.needsAuth) return 'Sign in to confirm your payment.';
    return '';
  });
  const [materialEstimate, setMaterialEstimate] = useState({
    covered_area_sqft: 2860,
    open_area_sqft: 140,
    bricks_count: 67206,
    cement_bags: 1201,
    steel_tons: 9.15,
    sand_cft: 5148,
    crush_cft: 4004,
    estimated_cost_pkr: 9152000,
    estimated_cost_usd: 32920,
    rate_per_sqft_pkr: 3200,
  });
  const [boqEstimate, setBoqEstimate] = useState(null);
  const [rateProfileId, setRateProfileId] = useState(M7_RATE_PROFILE_IDS.pakistan);
  const [manualRateOverrides, setManualRateOverrides] = useState({});
  const [estimateVersions, setEstimateVersions] = useState([]);

  const refreshUser = async () => {
    try {
      const me = await getMe();
      if (me) { setUser(me); localStorage.setItem('nakshai_user', JSON.stringify(me)); }
      return me;
    } catch {
      clearStoredSession();
      setUser(null);
      setView('landing');
      return null;
    }
  };

  const confirmPendingPayment = async (txn) => {
    if (!txn) return;
    try {
      const res = await verifyPayment(txn);
      setStatusMessage(res?.message || 'Payment status checked.');
      await refreshUser();
    } catch (e) {
      setStatusMessage(e.message || 'Payment verification failed.');
    } finally {
      localStorage.removeItem('nakshai_pending_txn');
    }
  };

  const openStudio = () => setView('studio');
  const openLanding = () => setView('landing');
  useEffect(() => { if (view === 'landing') trackVisit(); }, [view]);
  const openAuth = () => { setResetToken(''); setIsAuthOpen(true); };

  useEffect(() => { localStorage.setItem('nakshai_lang', lang); }, [lang]);
  useEffect(() => {
    if (!localStorage.getItem('nakshai_token')) return undefined;
    let cancelled = false;
    getMe()
      .then((me) => {
        if (cancelled) return;
        if (me) {
          setUser(me);
          localStorage.setItem('nakshai_user', JSON.stringify(me));
          setView((current) => (current === 'landing' && initialPayment.view === 'studio' ? 'studio' : current));
        } else {
          clearStoredSession();
          setUser(null);
          setView('landing');
        }
      })
      .catch(() => {
        if (cancelled) return;
        clearStoredSession();
        setUser(null);
        setView('landing');
      });
    return () => { cancelled = true; };
  }, [initialPayment.view]);
  useEffect(() => {
    getBylawsPacks().then((d) => setBylawsPacks(d?.packs || [])).catch(() => {});
  }, []);

  useEffect(() => {
    const { payment, txn, needsAuth, verifyToken } = initialPayment;
    if (!payment && !txn && !verifyToken) return;
    let timer;
    if (!needsAuth && (payment === 'success' || payment === 'pending') && localStorage.getItem('nakshai_token')) {
      timer = setTimeout(() => confirmPendingPayment(txn), 0);
    }
    if (verifyToken) {
      confirmEmailVerification(verifyToken)
        .then(() => setStatusMessage('Email verified successfully.'))
        .catch((err) => setStatusMessage(err.message || 'Email verification failed.'));
    }
    window.history.replaceState({}, '', window.location.pathname);
    return () => clearTimeout(timer);
  }, [initialPayment]);

  useEffect(() => {
    let cancelled = false;
    getCbmEstimate(cbm, { rateProfileId, manualRateOverrides, projectId: projectId || cbm.project_id })
      .then((data) => {
        if (cancelled || !data?.estimate) return;
        setBoqEstimate(data.estimate);
        setMaterialEstimate((prev) => ({ ...prev, ...data.estimate.material_estimate }));
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [cbm, rateProfileId, manualRateOverrides, projectId]);

  const normalizedComplianceReport = useMemo(
    () => (complianceReport ? normalizeComplianceReport(complianceReport) : null),
    [complianceReport],
  );
  const complianceSummary = useMemo(
    () => (complianceReport ? summarizeCompliance(complianceReport) : null),
    [complianceReport],
  );

  const requireAuth = (message = 'Please sign in to continue.') => {
    if (user) return true;
    setStatusMessage(message);
    openAuth();
    return false;
  };

  const handleApiError = (err, fallback) => {
    const msg = err?.message || fallback;
    if (shouldClearStoredSession(msg)) {
      clearStoredSession();
      setUser(null);
      setView('landing');
      openAuth();
    } else if (/403|Not enough credits/i.test(msg) && !user) {
      openAuth();
    }
    setStatusMessage(msg);
  };

  const applyPlan = (data, options = {}) => {
    if (!data) return;
    const nextCbm = data.cbm || fromLegacyPlan(data);
    load(nextCbm, { markDirty: false });
    setActiveLevelId(nextCbm.levels?.[0]?.level_id || null);
    if (options.savedProjectId) setProjectId(String(options.savedProjectId));
    else setProjectId(null);
    const loadedRevision = normalizeRevision({ revision: options.revision ?? data.revision ?? data.floor_plan_data?.revision });
    setProjectRevision(loadedRevision);
    if (data.title) setProjectName(String(data.title).toUpperCase());
    if (data.floors) setFloors(Number(data.floors));
    else if (Array.isArray(nextCbm.levels) && nextCbm.levels.length) setFloors(nextCbm.levels.length);
    setSaveState('idle');
    if (nextCbm.material_estimate) setMaterialEstimate((prev) => ({ ...prev, ...nextCbm.material_estimate }));
    if (data.material_estimate) setMaterialEstimate((prev) => ({ ...prev, ...data.material_estimate }));
    if (data.boq_estimate) setBoqEstimate(data.boq_estimate);
    if (data.rate_profile_id) setRateProfileId(data.rate_profile_id);
    if (data.manual_rate_overrides) setManualRateOverrides(data.manual_rate_overrides);
    setEstimateVersions(data.boq_versions || []);
    setBylawsReport(data.bylaws_report || null);
    setComplianceReport(data.compliance_report || null);
    setVastuReport(data.vastu_report || null);
    setImpactSummary(data.impact_summary || null);
  };

  const handleGenerate = async () => {
    if (!requireAuth('Sign in to generate AI floor plans.')) return;
    setIsGenerating(true);
    setStatusMessage('');
    try {
      const data = await generateFloorPlan({
        prompt,
        plot_width: plot.width,
        plot_length: plot.length,
        plot_preset: selectedPreset,
        building_type: buildingType,
        floors,
        bedrooms: 3,
        bathrooms: 2,
        bylaws_pack: bylawsPack,
      });
      applyPlan(data);
      setVariants([]);
      setVariantCompare([]);
      trackFirstPlanGenerated();
      setStatusMessage('Floor plan generated.');
    } catch (err) {
      handleApiError(err, 'Generation failed.');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleGenerateVariants = async () => {
    if (!requireAuth('Sign in to generate variants.')) return;
    setIsGenerating(true);
    try {
      const data = await generatePlanVariants({
        prompt,
        plot_width: plot.width,
        plot_length: plot.length,
        plot_preset: selectedPreset,
        building_type: buildingType,
        floors,
        bedrooms: 3,
        bathrooms: 2,
        bylaws_pack: bylawsPack,
      }, 3);
      setVariants(data?.variants || []);
      setVariantCompare(data?.compare || []);
      if (data?.variants?.[0]) applyPlan(data.variants[0]);
      setStatusMessage('Generated 3 layout variants.');
    } catch (err) {
      handleApiError(err, 'Variant generation failed.');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleRecalculate = async () => {
    try {
      const data = await getCbmEstimate(cbm, { rateProfileId, manualRateOverrides, projectId: projectId || cbm.project_id });
      if (data?.estimate) {
        setBoqEstimate(data.estimate);
        setMaterialEstimate((prev) => ({ ...prev, ...data.estimate.material_estimate }));
      }
      setStatusMessage('Geometry-based BOQ recalculated.');
    } catch (err) {
      handleApiError(err, 'Recalculate failed.');
    }
  };

  const handleLogout = () => {
    clearStoredSession();
    setUser(null);
    setProjectId(null);
    setProjectRevision(null);
    setSaveState('idle');
    setVariants([]);
    setVariantCompare([]);
    setIsProfileOpen(false);
    setIsProjectsOpen(false);
    setIsBuyCreditsOpen(false);
    setStatusMessage('Signed out.');
    setView('landing');
  };

  const handleRunCompliance = async () => {
    if (!requireAuth('Sign in to check bylaw compliance.')) return;
    setComplianceLoading(true);
    try {
      const data = await evaluateCbmCompliance(cbm, bylawsPack);
      const report = data?.compliance_report || null;
      setComplianceReport(report);
      if (report) setIsComplianceOpen(true);
      setStatusMessage(
        report?.jurisdiction_status === 'UNSUPPORTED'
          ? 'Compliance cannot be evaluated for this jurisdiction.'
          : 'Compliance assistance evaluated. Verify with the authority and a qualified professional.'
      );
    } catch (err) {
      handleApiError(err, 'Compliance check failed.');
    } finally {
      setComplianceLoading(false);
    }
  };

  const handleCommitCbm = async (operation, options) => {
    const result = await commit(operation, options);
    if (result?.ok) {
      setComplianceReport(null);
      setIsComplianceOpen(false);
    }
    return result;
  };

  const handleDownloadEstimate = async (format) => {
    try {
      await downloadCbmEstimate(cbm, format, { rateProfileId, manualRateOverrides, projectId: projectId || cbm.project_id });
      setStatusMessage(`Estimate downloaded as ${format.toUpperCase()}.`);
    } catch (err) {
      handleApiError(err, 'Estimate download failed.');
    }
  };

  const handleSaveEstimateSnapshot = async () => {
    if (!requireAuth('Sign in to save estimate versions.')) return;
    if (!projectId) {
      setStatusMessage('Save the project before saving an estimate version.');
      return;
    }
    try {
      const data = await saveCbmEstimateSnapshot(cbm, { rateProfileId, manualRateOverrides, projectId });
      if (data?.snapshot) {
        setEstimateVersions((prev) => [data.snapshot, ...prev.filter((item) => item.snapshot_id !== data.snapshot.snapshot_id)]);
      }
      if (data?.estimate) setBoqEstimate(data.estimate);
      setStatusMessage(`Estimate version saved. Total versions: ${data?.version_count || estimateVersions.length + 1}.`);
    } catch (err) {
      handleApiError(err, 'Estimate version save failed.');
    }
  };

  const handleLoadEstimateVersions = async () => {
    if (!requireAuth('Sign in to view estimate versions.')) return;
    if (!projectId) {
      setStatusMessage('Save the project before loading estimate versions.');
      return;
    }
    try {
      const data = await listCbmEstimateVersions(projectId);
      setEstimateVersions(data?.versions || []);
    } catch (err) {
      handleApiError(err, 'Estimate version load failed.');
    }
  };

  const handleAddRoom = async (template) => {
    const result = await commit((next) => createCbmRoom(next, {
      name: template.name.toUpperCase(),
      roomType: template.type,
      width: template.width,
      length: template.length,
      color: template.color,
    }));
    if (!result.ok) {
      setStatusMessage(result.errors?.[0] || 'Room creation was rejected.');
      return;
    }
    if (result.cbm?.roomId) setSelection({ kind: 'room', id: result.cbm.roomId });
    setStatusMessage('Room added to the canonical model.');
  };

  const handleUpdatePlot = (w, l) => {
    const width = Number(w);
    const length = Number(l);
    if (!Number.isFinite(width) || !Number.isFinite(length) || width <= 0 || length <= 0) return;
    commit((next) => updateSiteDimensions(next, width, length));
  };

  const handleExportPdf = async () => {
    try { await downloadArchitecturalPdf(cbm); trackFirstExportCompleted('pdf'); } catch (err) { handleApiError(err, 'PDF export failed.'); }
  };
  const handleExportDxf = async () => {
    try { await downloadArchitecturalDxf(cbm); trackFirstExportCompleted('dxf'); } catch (err) { handleApiError(err, 'DXF export failed.'); }
  };
  const handleExportImage = async () => {
    try { await downloadArchitecturalImage(cbm); trackFirstExportCompleted('image'); } catch (err) { handleApiError(err, 'Image export failed.'); }
  };
  const handleExportProjectData = async () => {
    try { await downloadProjectData(cbm); trackFirstExportCompleted('project'); } catch (err) { handleApiError(err, 'Project data export failed.'); }
  };

  const handleSaveProject = async () => {
    if (!requireAuth('Sign in to save projects.')) return;
    setSaveState('saving');
    const floorPlanData = buildRevisionAwareSavePayload({
      projectName,
      plot,
      rooms,
      doors,
      windows,
      materialEstimate,
      boqEstimate,
      rateProfileId,
      manualRateOverrides,
      bylawsPack,
      bylawsReport,
      complianceReport,
      complianceDisclaimer: M8_COMPLIANCE_DISCLAIMER,
      vastuReport,
      impactSummary,
      warnings: bylawsReport?.checks?.filter((c) => c.status !== 'pass').map((c) => c.detail) || [],
      disclaimer: DISCLAIMER,
      buildingType,
      floors,
      prompt,
      planId: projectId || cbm.project_id,
      cbm,
      estimateVersions,
      expectedRevision: projectRevision,
    });
    try {
      let response;
      if (projectId) {
        response = await updateProject(
          projectId,
          buildProjectUpdateRequest({ title: projectName, floorPlanData, expectedRevision: projectRevision }),
        );
      } else {
        response = await saveProject({
          title: projectName,
          building_type: buildingType,
          floors,
          plot_width: plot.width,
          plot_length: plot.length,
          prompt,
          floor_plan_data: floorPlanData,
        });
      }
      const savedId = response?.project_id || response?.project?.project_id || projectId;
      const savedRevision = normalizeRevision(response);
      if (!savedId || !savedRevision) throw new Error('Save did not return a server-confirmed project revision.');
      setProjectId(String(savedId));
      setProjectRevision(savedRevision);
      markSaved();
      setSaveState('saved');
      setStatusMessage(`Project saved with canonical CBM at revision ${savedRevision}.`);
    } catch (err) {
      setSaveState('error');
      if (isRevisionConflict(err)) {
        setStatusMessage(M9_REVISION_CONFLICT_MESSAGE);
        alert(M9_REVISION_CONFLICT_MESSAGE);
      } else {
        handleApiError(err, 'Save failed.');
      }
    }
  };

  const _handleOpenProjects = async () => {
    if (!requireAuth('Sign in to view projects.')) return;
    setIsProjectsOpen(true);
  };

  const handleLoadProject = async (project) => {
    try {
      const full = project?.project_id ? await getProject(project.project_id) : project;
      const data = full?.floor_plan_data || full;
      if (data?.cbm || data?.plot || data?.rooms) {
        applyPlan(
          { ...data, title: full?.title || data?.title },
          { savedProjectId: full?.project_id || data?.project_id, revision: full?.revision ?? data?.revision },
        );
        if (full?.building_type) setBuildingType(full.building_type);
        if (full?.prompt) setPrompt(full.prompt);
      }
      setStatusMessage('Project loaded with canonical CBM.');
    } catch (err) {
      handleApiError(err, 'Load failed.');
    }
  };

  if (view === 'landing') {
    return (
      <Suspense fallback={<div className="min-h-screen flex items-center justify-center text-slate-600">Loading...</div>}>
        <LandingPage
          onStartDesigning={() => (user ? openStudio() : openAuth())}
          onOpenAuth={() => (user ? openStudio() : openAuth())}
          onOpenPolicy={(tab='privacy') => { setPolicyTab(tab); setIsPolicyOpen(true); }}

          lang={lang}
          setLang={setLang}
          user={user}
          onOpenStudio={openStudio}
        />
        <AuthModal key={isAuthOpen ? `auth-${resetToken || 'login'}` : 'auth-closed'} isOpen={isAuthOpen} onClose={() => { setIsAuthOpen(false); setResetToken(''); }} resetToken={resetToken} onSignup={() => trackSignupCompleted('password')} onLogin={(userData) => {
          setUser(userData);
          localStorage.setItem('nakshai_user', JSON.stringify(userData));
          setIsAuthOpen(false);
          setView('studio');
          if (resetToken) { setResetToken(''); window.history.replaceState({}, '', window.location.pathname); }
          const pending = localStorage.getItem('nakshai_pending_txn');
          if (pending) confirmPendingPayment(pending);
        }} lang={lang} />
        <PolicyCenterModal isOpen={isPolicyOpen} initialTab={policyTab} onClose={() => setIsPolicyOpen(false)} />
      </Suspense>
    );
  }

  return (
    <div className="flex flex-col h-screen w-screen bg-slate-50 overflow-hidden text-slate-900">
      <Header
        projectName={projectName}
        setProjectName={setProjectName}
        prompt={prompt}
        setPrompt={setPrompt}
        onGenerate={handleGenerate}
        onGenerateVariants={handleGenerateVariants}
        isGenerating={isGenerating}
        show3D={show3D}
        setShow3D={setShow3D}
        onOpenEstimator={() => setIsEstimatorOpen(true)}
        onExportPdf={handleExportPdf}
        onExportDxf={handleExportDxf}
        onExportImage={handleExportImage}
        onExportProjectData={handleExportProjectData}
        onSavePlan={handleSaveProject}
        onOpenProjects={() => requireAuth('Sign in to view projects.') && setIsProjectsOpen(true)}
        user={user}
        onOpenAuth={openAuth}
        onOpenProfile={() => setIsProfileOpen(true)}
        onOpenLanding={openLanding}
        onLogout={handleLogout}
        bylawsPack={bylawsPack}
        setBylawsPack={setBylawsPack}
        bylawsPacks={bylawsPacks}
        lang={lang}
        setLang={setLang}
      />

      <div className="flex flex-1 overflow-hidden relative flex-col lg:flex-row">
        <div className="hidden lg:block h-full">
          <Sidebar
            plot={plot}
            onUpdatePlot={handleUpdatePlot}
            onAddRoom={handleAddRoom}
            selectedPreset={selectedPreset}
            setSelectedPreset={setSelectedPreset}
            buildingType={buildingType}
            setBuildingType={setBuildingType}
            floors={floors}
            setFloors={setFloors}
            bylawsReport={bylawsReport}
            complianceSummary={complianceSummary}
            onOpenCompliance={() => setIsComplianceOpen(true)}
            onRunCompliance={handleRunCompliance}
            complianceLoading={complianceLoading}
            vastuReport={vastuReport}
            impactSummary={impactSummary}
            variants={variants}
            variantCompare={variantCompare}
            onSelectVariant={applyPlan}
            onRecalculate={handleRecalculate}
            statusMessage={statusMessage}
            disclaimer={DISCLAIMER}
            bylawsPack={bylawsPack}
            setBylawsPack={setBylawsPack}
            bylawsPacks={bylawsPacks}
            lang={lang}
          />
        </div>

        <div className="flex-1 min-h-0 min-w-0 flex flex-col">
          <div className="lg:hidden border-b border-slate-200 bg-white p-2 flex gap-2 overflow-x-auto">
            <details className="min-w-[280px] max-w-full">
              <summary className="min-h-[44px] px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-xs font-semibold cursor-pointer">Project Controls</summary>
              <div className="mt-2 border border-slate-200 rounded-xl overflow-hidden max-h-[50vh] overflow-y-auto">
                <Sidebar
                  plot={plot}
                  onUpdatePlot={handleUpdatePlot}
                  onAddRoom={handleAddRoom}
                  selectedPreset={selectedPreset}
                  setSelectedPreset={setSelectedPreset}
                  buildingType={buildingType}
                  setBuildingType={setBuildingType}
                  floors={floors}
                  setFloors={setFloors}
                  bylawsReport={bylawsReport}
                  complianceSummary={complianceSummary}
                  onOpenCompliance={() => setIsComplianceOpen(true)}
                  onRunCompliance={handleRunCompliance}
                  complianceLoading={complianceLoading}
                  vastuReport={vastuReport}
                  impactSummary={impactSummary}
                  variants={variants}
                  variantCompare={variantCompare}
                  onSelectVariant={applyPlan}
                  onRecalculate={handleRecalculate}
                  statusMessage={statusMessage}
                  disclaimer={DISCLAIMER}
                  bylawsPack={bylawsPack}
                  setBylawsPack={setBylawsPack}
                  bylawsPacks={bylawsPacks}
                  lang={lang}
                />
              </div>
            </details>
          </div>

          <FloorPlan2DCanvas
            cbm={cbm}
            selection={selection}
            setSelection={setSelection}
            validation={validation}
            dirty={dirty}
            saveState={saveState}
            onCommit={handleCommitCbm}
            onUndo={undo}
            onRedo={redo}
            canUndo={canUndo}
            canRedo={canRedo}
            onSave={handleSaveProject}
            bylawsReport={bylawsReport}
            activeLevelId={activeLevelId}
            onActiveLevelChange={setActiveLevelId}
          />
        </div>

        {show3D && (
          <Suspense fallback={<div className="absolute bottom-6 right-6 w-[320px] h-[120px] z-40 rounded-2xl bg-slate-900 text-slate-200 flex items-center justify-center text-sm">Loading 3D...</div>}>
            <Model3DView cbm={cbm} activeLevelId={activeLevelId} onClose={() => setShow3D(false)} isFloating={true} />
          </Suspense>
        )}
      </div>

      <Suspense fallback={null}>
        <MaterialCostModal
          isOpen={isEstimatorOpen}
          onClose={() => setIsEstimatorOpen(false)}
          estimate={materialEstimate}
          boq={boqEstimate}
          plot={plot}
          rateProfileId={rateProfileId}
          onRateProfileChange={setRateProfileId}
          manualRateOverrides={manualRateOverrides}
          onManualRateChange={(key, value) => setManualRateOverrides((prev) => {
            const next = { ...prev };
            const parsed = Number(value);
            if (Number.isFinite(parsed) && parsed >= 0) next[key] = parsed;
            else delete next[key];
            return next;
          })}
          onRecalculate={handleRecalculate}
          onDownload={handleDownloadEstimate}
          onSaveSnapshot={handleSaveEstimateSnapshot}
          onLoadVersions={handleLoadEstimateVersions}
          versions={estimateVersions}
          disclaimer={DISCLAIMER}
        />

        <ComplianceModal
          isOpen={isComplianceOpen}
          onClose={() => setIsComplianceOpen(false)}
          report={normalizedComplianceReport}
          summary={complianceSummary}
          onRunCompliance={handleRunCompliance}
          loading={complianceLoading}
        />

        <AuthModal key={isAuthOpen ? `auth-${resetToken || 'login'}` : 'auth-closed'} isOpen={isAuthOpen} onClose={() => { setIsAuthOpen(false); setResetToken(''); }} resetToken={resetToken} onSignup={() => trackSignupCompleted('password')} onLogin={(userData) => {
          setUser(userData);
          localStorage.setItem('nakshai_user', JSON.stringify(userData));
          setIsAuthOpen(false);
          setView('studio');
          if (resetToken) { setResetToken(''); window.history.replaceState({}, '', window.location.pathname); }
          const pending = localStorage.getItem('nakshai_pending_txn');
          if (pending) confirmPendingPayment(pending);
        }} lang={lang} />
        <ProfileModal isOpen={isProfileOpen} onClose={() => setIsProfileOpen(false)} user={user} lang={lang} onVerified={refreshUser} onBuyCredits={() => { setIsProfileOpen(false); setIsBuyCreditsOpen(true); }} onOpenPolicy={(tab='support') => { setIsProfileOpen(false); setPolicyTab(tab); setIsPolicyOpen(true); }} />
        <BuyCreditsModal isOpen={isBuyCreditsOpen} onClose={() => setIsBuyCreditsOpen(false)} lang={lang} onPurchased={(credits) => {
          setUser((prev) => { const next = { ...(prev || {}), credits }; localStorage.setItem('nakshai_user', JSON.stringify(next)); return next; });
          refreshUser();
        }} onOpenPolicy={(tab='billing') => { setIsBuyCreditsOpen(false); setPolicyTab(tab); setIsPolicyOpen(true); }} />
        <ProjectsModal isOpen={isProjectsOpen} onClose={() => setIsProjectsOpen(false)} user={user} lang={lang} onLoadProject={handleLoadProject} listProjects={listProjects} getProject={getProject} />
        <PolicyCenterModal isOpen={isPolicyOpen} initialTab={policyTab} onClose={() => setIsPolicyOpen(false)} />
      </Suspense>

      <footer className="bg-white border-t border-slate-200 py-2 px-3 sm:px-4 text-[11px] sm:text-xs text-slate-500 flex flex-col sm:flex-row gap-1 sm:gap-4 justify-between items-center z-30">
        <div className="text-center sm:text-left">Â© 2026 Naksha AI. Concept/design assistance only; verify before construction.</div>
        <div className="flex gap-3 sm:gap-4">
          <button onClick={() => setIsPrivacyOpen(true)} className="hover:text-blue-600 transition min-h-[44px] px-1">Privacy Policy</button>
          <button onClick={() => setIsTermsOpen(true)} className="hover:text-blue-600 transition min-h-[44px] px-1">Terms of Service</button>
        </div>
      </footer>
    </div>
  );
}

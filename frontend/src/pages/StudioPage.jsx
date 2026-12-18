import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  Blocks,
  Code2,
  Download,
  Eye,
  GitCompare,
  Network,
  Palette,
  Sparkles,
  Square,
} from 'lucide-react';
import {
  AnimatedModal,
  AnimatedToggle,
  GlidePillTabs,
  ProgressActionButton,
} from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import AgentWorkflowAnimation from '../features/analysis/AgentWorkflowAnimation';
import VisualComparisonPanel from '../features/comparison/VisualComparisonPanel';
import CodeEditorPanel from '../features/generation/CodeEditorPanel';
import LivePreviewPane from '../features/preview/LivePreviewPane';
import UploadDropzone from '../features/upload/UploadDropzone';
import { api, apiRequest, resolveStorageUrl } from '../services/api';

const WORKSPACE_TABS = [
  { id: 'preview', label: 'Preview', icon: Eye },
  { id: 'code', label: 'Code', icon: Code2 },
  { id: 'components', label: 'Components', icon: Blocks },
  { id: 'tokens', label: 'Design System', icon: Palette },
  { id: 'compare', label: 'Visual Comparison', icon: GitCompare },
];

export default function StudioPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { pushToast } = useToast();

  const [project, setProject] = useState(null);
  const [assets, setAssets] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [workflow, setWorkflow] = useState(null);
  const [files, setFiles] = useState([]);
  const [validations, setValidations] = useState([]);
  const [previewHtml, setPreviewHtml] = useState('');

  const [activeTab, setActiveTab] = useState('preview');
  const [activeFilePath, setActiveFilePath] = useState('src/App.jsx');
  const [viewport, setViewport] = useState({ width: 1440, height: 900 });
  const [description, setDescription] = useState('');
  const [autoRefine, setAutoRefine] = useState(user?.auto_refine_default ?? true);
  const [showGraphModal, setShowGraphModal] = useState(false);

  const [uploadStatus, setUploadStatus] = useState('idle');
  const [generateStatus, setGenerateStatus] = useState('idle');
  const [saveStatus, setSaveStatus] = useState('idle');
  const [nlStatus, setNlStatus] = useState('idle');
  const [validateStatus, setValidateStatus] = useState('idle');
  const [refineStatus, setRefineStatus] = useState('idle');
  const [exportStatus, setExportStatus] = useState('idle');

  const pollTimerRef = useRef(null);

  const fetchPreviewHtml = useCallback(async (pid) => {
    if (!pid) return;
    try {
      const resp = await apiRequest(`/api/projects/${pid}/preview`, { rawResponse: true });
      const html = await resp.text();
      setPreviewHtml(html);
    } catch {
      // ignore if no files yet
    }
  }, []);

  const loadProject = useCallback(
    async (pid) => {
      if (!pid) return;
      try {
        const detail = await api.getProject(pid);
        setProject(detail.project);
        setAssets(detail.assets || []);
        setAnalysis(detail.analysis || null);
        setWorkflow(detail.latest_workflow || null);
        setFiles(detail.files || []);
        setValidations(detail.validations || []);
        setDescription(detail.project?.description || '');
        setViewport({
          width: detail.project?.viewport_width || 1440,
          height: detail.project?.viewport_height || 900,
        });
        if (detail.files?.length) {
          const hasApp = detail.files.find((f) => f.file_path === 'src/App.jsx');
          setActiveFilePath(hasApp ? 'src/App.jsx' : detail.files[0].file_path);
          await fetchPreviewHtml(pid);
        }
      } catch (err) {
        pushToast({ type: 'error', title: 'Project load failed', message: err.message });
      }
    },
    [fetchPreviewHtml, pushToast]
  );

  useEffect(() => {
    if (projectId) {
      loadProject(projectId);
    }
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, [projectId, loadProject]);

  const startPollingWorkflow = useCallback(
    (wfId, pid) => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
      pollTimerRef.current = setInterval(async () => {
        try {
          const wf = await api.getWorkflow(wfId);
          setWorkflow(wf);
          if (wf.status === 'completed') {
            clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
            setGenerateStatus('success');
            await loadProject(pid);
            pushToast({
              title: wf.is_demo_mode ? 'Generated (Demo Mode)' : 'Generation Complete',
              message: 'React + Tailwind project and visual validation are ready.',
            });
            setTimeout(() => setGenerateStatus('idle'), 1500);
          } else if (wf.status === 'failed' || wf.status === 'cancelled') {
            clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
            setGenerateStatus(wf.status === 'failed' ? 'error' : 'idle');
            pushToast({
              type: wf.status === 'failed' ? 'error' : 'warning',
              title: wf.status === 'failed' ? 'Workflow Failed' : 'Workflow Cancelled',
              message: wf.error_message || wf.progress_message,
            });
          }
        } catch {
          clearInterval(pollTimerRef.current);
          pollTimerRef.current = null;
        }
      }, 900);
    },
    [loadProject, pushToast]
  );

  const handleUploadFile = async (file) => {
    setUploadStatus('loading');
    const fd = new FormData();
    fd.append('file', file);
    if (project?.id) fd.append('project_id', project.id);
    fd.append('description', description);
    fd.append('viewport_width', String(viewport.width));
    fd.append('viewport_height', String(viewport.height));

    try {
      const res = await api.uploadScreenshot(fd);
      setUploadStatus('success');
      pushToast({
        title: 'Screenshot analyzed',
        message: `Detected ${res.preprocess.regions_count} OpenCV regions and ${res.preprocess.ocr_count} OCR text blocks.`,
      });
      if (!project?.id) {
        navigate(`/studio/${res.project.id}`, { replace: true });
      } else {
        await loadProject(res.project.id);
      }
      setTimeout(() => setUploadStatus('idle'), 1000);
    } catch (err) {
      setUploadStatus('error');
      pushToast({ type: 'error', title: 'Upload failed', message: err.message });
    }
  };

  const handleCaptureUrl = async (url) => {
    setUploadStatus('loading');
    try {
      const res = await api.captureUrl({
        url,
        project_id: project?.id || null,
        description,
        viewport_width: viewport.width,
        viewport_height: viewport.height,
      });
      setUploadStatus('success');
      pushToast({
        title: 'Website captured',
        message: `Captured ${url} at ${viewport.width}×${viewport.height}.`,
      });
      if (!project?.id) {
        navigate(`/studio/${res.project.id}`, { replace: true });
      } else {
        await loadProject(res.project.id);
      }
      setTimeout(() => setUploadStatus('idle'), 1000);
    } catch (err) {
      setUploadStatus('error');
      pushToast({ type: 'error', title: 'Capture failed', message: err.message });
    }
  };

  const handleStartGeneration = async () => {
    if (!project?.id) {
      pushToast({ type: 'warning', title: 'Missing input', message: 'Upload a screenshot or capture a URL first.' });
      return;
    }
    setGenerateStatus('loading');
    try {
      const wf = await api.startGeneration({
        project_id: project.id,
        prompt_notes: description,
        auto_refine: autoRefine,
        max_iterations: 2,
      });
      setWorkflow(wf);
      startPollingWorkflow(wf.id, project.id);
    } catch (err) {
      setGenerateStatus('error');
      pushToast({ type: 'error', title: 'Generation failed', message: err.message });
    }
  };

  const handleCancelWorkflow = async () => {
    if (!workflow?.id) return;
    try {
      const wf = await api.cancelWorkflow(workflow.id);
      setWorkflow(wf);
      pushToast({ type: 'warning', title: 'Stopping...', message: 'Cancellation requested.' });
    } catch (err) {
      pushToast({ type: 'error', title: 'Cancel failed', message: err.message });
    }
  };

  const handleChangeFile = (filePath, newContent) => {
    setFiles((prev) =>
      prev.map((f) => (f.file_path === filePath ? { ...f, content: newContent } : f))
    );
  };

  const handleSaveFiles = async () => {
    if (!project?.id) return;
    setSaveStatus('loading');
    try {
      await api.saveFiles(project.id, { files });
      await fetchPreviewHtml(project.id);
      setSaveStatus('success');
      pushToast({ title: 'Saved', message: 'Code saved & live preview updated.' });
      setTimeout(() => setSaveStatus('idle'), 1200);
    } catch (err) {
      setSaveStatus('error');
      pushToast({ type: 'error', title: 'Save failed', message: err.message });
    }
  };

  const handleNaturalLanguageEdit = async (instruction, onDone) => {
    if (!project?.id) return;
    setNlStatus('loading');
    try {
      const res = await api.refineProject(project.id, { instruction });
      setFiles(res.files);
      await fetchPreviewHtml(project.id);
      setNlStatus('success');
      onDone?.();
      pushToast({
        title: `Applied v${res.version_number}`,
        message: res.summary,
      });
      setTimeout(() => setNlStatus('idle'), 1200);
    } catch (err) {
      setNlStatus('error');
      pushToast({ type: 'error', title: 'Edit failed', message: err.message });
    }
  };

  const handleValidateDesign = async () => {
    if (!project?.id) return;
    setValidateStatus('loading');
    try {
      const report = await api.validateProject(project.id, {
        viewport_width: viewport.width,
        viewport_height: viewport.height,
      });
      setValidations((prev) => [report, ...prev]);
      setValidateStatus('success');
      pushToast({
        title: 'Visual Comparison Ready',
        message: `SSIM Similarity: ${(report.ssim_score * 100).toFixed(1)}%`,
      });
      setTimeout(() => setValidateStatus('idle'), 1200);
    } catch (err) {
      setValidateStatus('error');
      pushToast({ type: 'error', title: 'Validation failed', message: err.message });
    }
  };

  const handleAutoRefine = async () => {
    if (!project?.id) return;
    setRefineStatus('loading');
    try {
      const res = await api.refineProject(project.id, { auto_visual_refine: true });
      setFiles(res.files);
      await fetchPreviewHtml(project.id);
      const report = await api.validateProject(project.id, {
        viewport_width: viewport.width,
        viewport_height: viewport.height,
      });
      setValidations((prev) => [report, ...prev]);
      setRefineStatus('success');
      pushToast({
        title: 'Refinement Complete',
        message: `Updated to v${res.version_number} · SSIM ${(report.ssim_score * 100).toFixed(1)}%`,
      });
      setTimeout(() => setRefineStatus('idle'), 1200);
    } catch (err) {
      setRefineStatus('error');
      pushToast({ type: 'error', title: 'Refinement failed', message: err.message });
    }
  };

  const handleExportZip = async () => {
    if (!project?.id) return;
    setExportStatus('loading');
    try {
      const resp = await api.exportProjectZip(project.id);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${project.name.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'visioncraft'}.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setExportStatus('success');
      pushToast({ title: 'ZIP Exported', message: 'Run npm install && npm run dev locally.' });
      setTimeout(() => setExportStatus('idle'), 1400);
    } catch (err) {
      setExportStatus('error');
      pushToast({ type: 'error', title: 'Export failed', message: err.message });
    }
  };

  const referenceImageUrl = assets[0]?.public_url || project?.thumbnail_url || '';
  const designTokens = analysis?.design_tokens || {};
  const componentTree = analysis?.component_tree?.components || [];
  const latestReport = validations[0] || null;
  const isRunning = workflow?.status === 'running';

  return (
    <div className="flex flex-col min-h-screen">
      {/* Studio Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-surface/90 px-5 py-3">
        <div className="flex items-center gap-3 min-w-0">
          <h1 className="truncate text-base font-bold text-white">
            {project?.name || 'New Reverse Engineering Studio'}
          </h1>
          {project?.is_demo_mode && (
            <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-medium text-amber-300">
              Demo Mode (No API Key)
            </span>
          )}
          {project?.latest_similarity_score != null && (
            <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-medium text-emerald-300">
              {(project.latest_similarity_score * 100).toFixed(1)}% SSIM
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {project?.id && (
            <>
              <Link
                to={`/compare/${project.id}`}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:text-white"
              >
                Full Diff View
              </Link>
              <Link
                to={`/history/${project.id}`}
                className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:text-white"
              >
                Versions (v{project.current_version})
              </Link>
            </>
          )}
          <ProgressActionButton
            status={exportStatus}
            onClick={handleExportZip}
            idleLabel="Export ZIP"
            loadingLabel="Preparing ZIP..."
            successLabel="Downloaded"
            icon={Download}
            disabled={!files.length}
            variant="secondary"
            className="py-1.5 px-3.5 text-xs"
          />
        </div>
      </div>

      {/* Main 3-Zone Studio Grid */}
      <div className="flex-1 grid grid-cols-1 xl:grid-cols-12">
        {/* Left Panel: Input + Pipeline Controls + Agent Workflow */}
        <aside className="xl:col-span-3 border-b xl:border-b-0 xl:border-r border-slate-800 bg-surface/60 p-4 space-y-5 overflow-y-auto">
          <UploadDropzone
            previewUrl={referenceImageUrl}
            viewport={viewport}
            onViewportChange={setViewport}
            description={description}
            onDescriptionChange={setDescription}
            onUploadFile={handleUploadFile}
            onCaptureUrl={handleCaptureUrl}
            onClearPreview={() => setAssets([])}
            uploadStatus={uploadStatus}
          />

          <div className="border-t border-slate-800 pt-4 space-y-3">
            <AnimatedToggle
              id="studio-autorefine"
              checked={autoRefine}
              onChange={setAutoRefine}
              label="Auto-Refinement Loop"
              description="Run Playwright + SSIM check after generation"
            />

            <div className="flex gap-2">
              <ProgressActionButton
                status={generateStatus}
                onClick={handleStartGeneration}
                idleLabel="Generate React Code"
                loadingLabel="Generating..."
                successLabel="Generated"
                icon={Sparkles}
                disabled={!project?.id || !referenceImageUrl}
                className="flex-1 py-2.5 text-xs"
              />
              {isRunning && (
                <button
                  type="button"
                  onClick={handleCancelWorkflow}
                  className="inline-flex items-center gap-1 rounded-xl border border-rose-500/40 bg-rose-500/15 px-3 text-xs font-medium text-rose-300 hover:bg-rose-500/25"
                >
                  <Square className="h-3.5 w-3.5" />
                  Stop
                </button>
              )}
            </div>
          </div>

          <div className="border-t border-slate-800 pt-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Multi-Agent Pipeline
              </h2>
              <button
                type="button"
                onClick={() => setShowGraphModal(true)}
                className="inline-flex items-center gap-1 text-[11px] text-indigo-400 hover:text-indigo-300"
              >
                <Network className="h-3.5 w-3.5" />
                Flow Graph
              </button>
            </div>
            {workflow?.progress_message && (
              <p className="text-[11px] text-indigo-300">{workflow.progress_message}</p>
            )}
            <AgentWorkflowAnimation agents={workflow?.agents_state || []} />
          </div>
        </aside>

        {/* Center / Right Main Workspace */}
        <section className="xl:col-span-9 p-4 sm:p-6 space-y-5 overflow-y-auto">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <GlidePillTabs
              tabs={WORKSPACE_TABS}
              activeTab={activeTab}
              onChange={setActiveTab}
              layoutGroupId="studio-workspace-tabs"
            />
          </div>

          {activeTab === 'preview' && (
            <div className="grid gap-5 lg:grid-cols-12">
              <div className="lg:col-span-4 rounded-2xl border border-slate-800 bg-surface/90 overflow-hidden flex flex-col max-h-[620px]">
                <div className="border-b border-slate-800 px-4 py-2.5 text-xs font-medium text-slate-300">
                  Original Screenshot
                </div>
                <div className="flex-1 overflow-auto bg-canvas p-3">
                  {referenceImageUrl ? (
                    <img
                      src={resolveStorageUrl(referenceImageUrl)}
                      alt="Original input"
                      className="w-full rounded-lg border border-slate-800 object-contain"
                    />
                  ) : (
                    <div className="flex h-64 items-center justify-center text-xs text-slate-500">
                      No screenshot uploaded yet.
                    </div>
                  )}
                </div>
              </div>

              <div className="lg:col-span-8">
                <LivePreviewPane
                  html={previewHtml}
                  hasFiles={files.length > 0}
                  onRefresh={() => project?.id && fetchPreviewHtml(project.id)}
                />
              </div>
            </div>
          )}

          {activeTab === 'code' && (
            <CodeEditorPanel
              files={files}
              activePath={activeFilePath}
              onSelectPath={setActiveFilePath}
              onChangeFile={handleChangeFile}
              onSaveFiles={handleSaveFiles}
              saveStatus={saveStatus}
              onResetFiles={() => project?.id && loadProject(project.id)}
              onNaturalLanguageEdit={handleNaturalLanguageEdit}
              nlStatus={nlStatus}
            />
          )}

          {activeTab === 'components' && (
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-800 bg-surface/90 p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">
                  Identified React Components ({componentTree.length})
                </h3>
                {componentTree.length ? (
                  componentTree.map((comp) => (
                    <div
                      key={comp.file_path}
                      className="rounded-xl border border-slate-800 bg-canvas p-3.5 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-indigo-300">{comp.name}</span>
                        <span className="font-mono text-[11px] text-slate-500">
                          {comp.file_path}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-400">{comp.purpose}</p>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-slate-500">Run code generation to inspect component hierarchy.</p>
                )}
              </div>

              <div className="rounded-2xl border border-slate-800 bg-surface/90 p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">
                  OpenCV Regions ({analysis?.opencv_regions?.length || 0}) & OCR ({analysis?.ocr_data?.length || 0})
                </h3>
                <div className="max-h-96 overflow-y-auto space-y-2">
                  {(analysis?.opencv_regions || []).slice(0, 15).map((reg) => (
                    <div
                      key={reg.id}
                      className="flex items-center justify-between rounded-lg border border-slate-800 bg-canvas px-3 py-2 text-xs"
                    >
                      <span className="font-medium text-slate-200">{reg.hint}</span>
                      <span className="font-mono text-[11px] text-slate-400">
                        x:{reg.x_pct}% y:{reg.y_pct}% · {reg.w_pct}%×{reg.h_pct}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'tokens' && (
            <div className="space-y-5">
              <div className="rounded-2xl border border-slate-800 bg-surface/90 p-5">
                <h3 className="text-sm font-semibold text-white mb-4">Extracted Color Tokens</h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  {Object.entries(designTokens.colors || {}).map(([name, val]) => (
                    <div
                      key={name}
                      className="rounded-xl border border-slate-800 bg-canvas p-3 flex items-center gap-3"
                    >
                      <span
                        className="h-8 w-8 shrink-0 rounded-lg border border-slate-700"
                        style={{ backgroundColor: val }}
                      />
                      <div className="min-w-0">
                        <p className="truncate text-xs font-medium text-slate-200">{name}</p>
                        <p className="truncate font-mono text-[11px] text-slate-400">{val}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-surface/90 p-5">
                <h3 className="text-sm font-semibold text-white mb-2">Design System JSON</h3>
                <pre className="max-h-80 overflow-auto rounded-xl border border-slate-800 bg-canvas p-4 font-mono text-xs text-cyan-200">
                  {JSON.stringify(designTokens, null, 2)}
                </pre>
              </div>
            </div>
          )}

          {activeTab === 'compare' && (
            <VisualComparisonPanel
              report={latestReport}
              originalUrl={referenceImageUrl}
              onValidate={handleValidateDesign}
              validateStatus={validateStatus}
              onAutoRefine={handleAutoRefine}
              refineStatus={refineStatus}
            />
          )}
        </section>
      </div>

      <AnimatedModal
        open={showGraphModal}
        onClose={() => setShowGraphModal(false)}
        title="LangGraph Multi-Agent Workflow Graph"
        maxWidth="max-w-3xl"
      >
        <AgentWorkflowAnimation agents={workflow?.agents_state || []} showGraph />
      </AnimatedModal>
    </div>
  );
}

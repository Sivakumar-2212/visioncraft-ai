import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, GitCompare } from 'lucide-react';
import { AnimatedCard } from '../animations/MotionPrimitives';
import { useToast } from '../context/ToastContext';
import VisualComparisonPanel from '../features/comparison/VisualComparisonPanel';
import { api } from '../services/api';

export default function ComparePage() {
  const { projectId } = useParams();
  const { pushToast } = useToast();

  const [projects, setProjects] = useState([]);
  const [selectedId, setSelectedId] = useState(projectId || '');
  const [detail, setDetail] = useState(null);
  const [validateStatus, setValidateStatus] = useState('idle');
  const [refineStatus, setRefineStatus] = useState('idle');

  useEffect(() => {
    api.listProjects().then((list) => {
      setProjects(list);
      if (!selectedId && list.length) {
        setSelectedId(list[0].id);
      }
    }).catch(() => {});
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) return;
    api.getProject(selectedId).then(setDetail).catch(() => {});
  }, [selectedId]);

  const handleValidate = async () => {
    if (!selectedId) return;
    setValidateStatus('loading');
    try {
      await api.validateProject(selectedId, {});
      const updated = await api.getProject(selectedId);
      setDetail(updated);
      setValidateStatus('success');
      setTimeout(() => setValidateStatus('idle'), 1000);
    } catch (err) {
      setValidateStatus('error');
      pushToast({ type: 'error', title: 'Validation failed', message: err.message });
    }
  };

  const handleRefine = async () => {
    if (!selectedId) return;
    setRefineStatus('loading');
    try {
      await api.refineProject(selectedId, { auto_visual_refine: true });
      await api.validateProject(selectedId, {});
      const updated = await api.getProject(selectedId);
      setDetail(updated);
      setRefineStatus('success');
      setTimeout(() => setRefineStatus('idle'), 1000);
    } catch (err) {
      setRefineStatus('error');
      pushToast({ type: 'error', title: 'Refinement failed', message: err.message });
    }
  };

  const latestReport = detail?.validations?.[0] || null;
  const origUrl = detail?.assets?.[0]?.public_url || detail?.project?.thumbnail_url || '';

  return (
    <div className="mx-auto max-w-7xl p-6 lg:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <GitCompare className="h-6 w-6 text-cyan-400" />
          <div>
            <h1 className="text-xl font-bold text-white">Visual Comparison & Refinement History</h1>
            <p className="text-xs text-slate-400">
              Inspect SSIM similarity, interactive overlays, difference heatmaps, and layout mismatches.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="rounded-xl border border-slate-800 bg-surface px-3 py-2 text-xs text-white"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          {selectedId && (
            <Link
              to={`/studio/${selectedId}`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-3 py-2 text-xs text-slate-200 hover:bg-slate-800"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Studio
            </Link>
          )}
        </div>
      </div>

      {detail ? (
        <>
          <VisualComparisonPanel
            report={latestReport}
            originalUrl={origUrl}
            onValidate={handleValidate}
            validateStatus={validateStatus}
            onAutoRefine={handleRefine}
            refineStatus={refineStatus}
          />

          {detail.validations?.length > 1 && (
            <AnimatedCard className="p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Refinement Iteration History</h3>
              <div className="grid gap-3 sm:grid-cols-3">
                {detail.validations.map((rep) => (
                  <div
                    key={rep.id}
                    className="rounded-xl border border-slate-800 bg-canvas p-3.5 text-xs"
                  >
                    <div className="flex justify-between font-semibold text-slate-200">
                      <span>Iteration {rep.iteration} (v{rep.version_number})</span>
                      <span className="text-emerald-400">{(rep.ssim_score * 100).toFixed(1)}%</span>
                    </div>
                    <p className="mt-1 text-slate-400">
                      Pixel diff {rep.pixel_diff_pct}% · {rep.mismatches?.length || 0} mismatches
                    </p>
                  </div>
                ))}
              </div>
            </AnimatedCard>
          )}
        </>
      ) : (
        <AnimatedCard className="p-10 text-center text-sm text-slate-400">
          Select or create a project in the Studio to inspect visual comparisons.
        </AnimatedCard>
      )}
    </div>
  );
}

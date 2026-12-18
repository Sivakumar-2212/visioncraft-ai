import React, { useState } from 'react';
import { GitCompare, Layers, Sparkles } from 'lucide-react';
import { GlidePillTabs, ProgressActionButton } from '../../animations/MotionPrimitives';
import { resolveStorageUrl } from '../../services/api';

const COMPARE_MODES = [
  { id: 'side-by-side', label: 'Side-by-Side' },
  { id: 'overlay', label: 'Overlay' },
  { id: 'heatmap', label: 'Heatmap' },
];

export default function VisualComparisonPanel({
  report,
  originalUrl,
  onValidate,
  validateStatus,
  onAutoRefine,
  refineStatus,
}) {
  const [mode, setMode] = useState('side-by-side');
  const [opacity, setOpacity] = useState(50);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-surface/80 p-4">
        <GlidePillTabs
          size="sm"
          layoutGroupId="compare-mode-tabs"
          activeTab={mode}
          onChange={setMode}
          tabs={COMPARE_MODES}
        />

        <div className="flex flex-wrap items-center gap-2.5">
          <ProgressActionButton
            status={validateStatus}
            onClick={onValidate}
            idleLabel="Validate Design"
            loadingLabel="Comparing..."
            successLabel="Validated"
            icon={GitCompare}
            variant="secondary"
            className="py-2 text-xs"
          />
          <ProgressActionButton
            status={refineStatus}
            onClick={onAutoRefine}
            idleLabel="Refine Mismatches"
            loadingLabel="Refining..."
            successLabel="Refined"
            icon={Sparkles}
            className="py-2 text-xs"
          />
        </div>
      </div>

      {report ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="rounded-xl border border-slate-800 bg-surface p-4">
              <p className="text-xs text-slate-400">SSIM Similarity</p>
              <p className="mt-1 text-2xl font-bold text-emerald-400">
                {(report.ssim_score * 100).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-surface p-4">
              <p className="text-xs text-slate-400">Layout Alignment</p>
              <p className="mt-1 text-2xl font-bold text-indigo-400">
                {(report.layout_score * 100).toFixed(1)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-surface p-4">
              <p className="text-xs text-slate-400">Pixel Variance</p>
              <p className="mt-1 text-2xl font-bold text-amber-300">
                {report.pixel_diff_pct}%
              </p>
            </div>
          </div>

          {mode === 'side-by-side' && (
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="overflow-hidden rounded-xl border border-slate-800 bg-canvas">
                <div className="border-b border-slate-800 px-3 py-2 text-xs font-medium text-slate-300">
                  Original Reference
                </div>
                <img
                  src={resolveStorageUrl(report.original_image_url || originalUrl)}
                  alt="Original screenshot"
                  className="w-full object-contain"
                />
              </div>
              <div className="overflow-hidden rounded-xl border border-slate-800 bg-canvas">
                <div className="border-b border-slate-800 px-3 py-2 text-xs font-medium text-slate-300">
                  Generated Playwright Render (Iter {report.iteration})
                </div>
                <img
                  src={resolveStorageUrl(report.rendered_image_url)}
                  alt="Generated render"
                  className="w-full object-contain"
                />
              </div>
            </div>
          )}

          {mode === 'overlay' && (
            <div className="space-y-3 rounded-xl border border-slate-800 bg-canvas p-4">
              <div className="flex items-center justify-between text-xs text-slate-300">
                <span className="flex items-center gap-1.5">
                  <Layers className="h-3.5 w-3.5 text-indigo-400" />
                  Interactive Blend ({opacity}% Generated)
                </span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={opacity}
                  onChange={(e) => setOpacity(Number(e.target.value))}
                  className="w-40 accent-indigo-500"
                />
              </div>
              <div className="relative overflow-hidden rounded-lg border border-slate-800">
                <img
                  src={resolveStorageUrl(report.original_image_url || originalUrl)}
                  alt="Reference base"
                  className="w-full object-contain"
                />
                <img
                  src={resolveStorageUrl(report.rendered_image_url)}
                  alt="Generated overlay"
                  style={{ opacity: opacity / 100 }}
                  className="absolute inset-0 h-full w-full object-contain"
                />
              </div>
            </div>
          )}

          {mode === 'heatmap' && (
            <div className="overflow-hidden rounded-xl border border-slate-800 bg-canvas">
              <div className="border-b border-slate-800 px-3 py-2 text-xs font-medium text-slate-300">
                Structural Difference Heatmap (Brighter = Larger Visual Delta)
              </div>
              <img
                src={resolveStorageUrl(report.diff_heatmap_url)}
                alt="Difference heatmap"
                className="w-full object-contain"
              />
            </div>
          )}

          <div className="rounded-xl border border-slate-800 bg-surface p-4 space-y-2.5">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Detected Visual Mismatches ({report.mismatches?.length || 0})
            </h4>
            {report.mismatches?.length ? (
              report.mismatches.map((m, idx) => (
                <div
                  key={`${m.zone}-${idx}`}
                  className="flex items-start justify-between gap-3 rounded-lg border border-slate-800 bg-canvas px-3.5 py-2.5 text-xs"
                >
                  <div>
                    <p className="font-semibold text-white">{m.region}</p>
                    <p className="mt-0.5 text-slate-400">{m.description}</p>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium uppercase ${
                      m.severity === 'high'
                        ? 'bg-rose-500/15 text-rose-300'
                        : m.severity === 'medium'
                        ? 'bg-amber-500/15 text-amber-300'
                        : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {m.severity}
                  </span>
                </div>
              ))
            ) : (
              <p className="text-xs text-emerald-400">No major structural mismatches detected.</p>
            )}
          </div>
        </>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-surface/60 p-10 text-center text-sm text-slate-400">
          No visual validation report yet. Click <strong>Validate Design</strong> to render with
          Playwright and compute SSIM + heatmap diffs.
        </div>
      )}
    </div>
  );
}

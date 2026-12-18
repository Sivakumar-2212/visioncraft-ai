import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Clock, RotateCcw, Trash2 } from 'lucide-react';
import { AnimatedCard, HoldToConfirmButton } from '../animations/MotionPrimitives';
import { useToast } from '../context/ToastContext';
import { api } from '../services/api';

export default function HistoryPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { pushToast } = useToast();

  const [projects, setProjects] = useState([]);
  const [selectedId, setSelectedId] = useState(projectId || '');
  const [versions, setVersions] = useState([]);

  useEffect(() => {
    api.listProjects().then((list) => {
      setProjects(list);
      if (!selectedId && list.length) {
        setSelectedId(list[0].id);
      }
    }).catch(() => {});
  }, [selectedId]);

  useEffect(() => {
    if (!selectedId) {
      setVersions([]);
      return;
    }
    api.listVersions(selectedId).then(setVersions).catch(() => setVersions([]));
  }, [selectedId]);

  const handleRestore = async (verNum) => {
    try {
      const res = await api.restoreVersion(selectedId, verNum);
      pushToast({
        title: 'Version Restored',
        message: `Created v${res.new_version} from snapshot v${verNum}.`,
      });
      const updated = await api.listVersions(selectedId);
      setVersions(updated);
    } catch (err) {
      pushToast({ type: 'error', title: 'Restore failed', message: err.message });
    }
  };

  const handleDeleteProject = async () => {
    if (!selectedId) return;
    try {
      await api.deleteProject(selectedId);
      pushToast({ title: 'Deleted', message: 'Project and all saved versions removed.' });
      navigate('/dashboard');
    } catch (err) {
      pushToast({ type: 'error', title: 'Delete failed', message: err.message });
    }
  };

  return (
    <div className="mx-auto max-w-5xl p-6 lg:p-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Clock className="h-6 w-6 text-indigo-400" />
          <div>
            <h1 className="text-xl font-bold text-white">Project Version History</h1>
            <p className="text-xs text-slate-400">
              Inspect saved code generations, restore previous versions, or delete projects.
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
            <HoldToConfirmButton
              label="Delete Project"
              holdingLabel="Keep holding..."
              icon={Trash2}
              onConfirm={handleDeleteProject}
            />
          )}
        </div>
      </div>

      {versions.length === 0 ? (
        <AnimatedCard className="p-10 text-center text-sm text-slate-400">
          No saved versions found for this project yet.
        </AnimatedCard>
      ) : (
        <div className="space-y-3">
          {versions.map((ver) => (
            <AnimatedCard
              key={ver.id}
              className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5"
            >
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="rounded-md bg-indigo-500/20 px-2 py-0.5 text-xs font-bold text-indigo-300">
                    v{ver.version_number}
                  </span>
                  <h3 className="text-sm font-semibold text-white">{ver.label}</h3>
                  {typeof ver.similarity_score === 'number' && (
                    <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] text-emerald-300">
                      {(ver.similarity_score * 100).toFixed(1)}% SSIM
                    </span>
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-400">{ver.change_summary}</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {new Date(ver.created_at).toLocaleString()}
                </p>
              </div>

              <div className="flex items-center gap-2.5">
                <Link
                  to={`/studio/${selectedId}`}
                  className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:text-white"
                >
                  Open Studio
                </Link>
                <button
                  type="button"
                  onClick={() => handleRestore(ver.version_number)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/40 px-3 py-1.5 text-xs font-medium text-indigo-300 hover:bg-indigo-600 hover:text-white transition-colors"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Restore
                </button>
              </div>
            </AnimatedCard>
          ))}
        </div>
      )}
    </div>
  );
}

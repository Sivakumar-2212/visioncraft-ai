import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowUpRight,
  Clock,
  FolderPlus,
  Globe,
  Image as ImageIcon,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react';
import {
  AnimatedCard,
  AnimatedModal,
  GlidePillTabs,
  HoldToConfirmButton,
  ProgressActionButton,
} from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { api, resolveStorageUrl } from '../services/api';

const STATUS_TABS = [
  { id: 'all', label: 'All' },
  { id: 'ready', label: 'Ready' },
  { id: 'analyzing', label: 'Running' },
  { id: 'draft', label: 'Drafts' },
];

export default function DashboardPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [createStatus, setCreateStatus] = useState('idle');

  const loadProjects = useCallback(async () => {
    setLoading(true);
    try {
      const list = await api.listProjects({ search, status: statusFilter });
      setProjects(list);
    } catch (err) {
      pushToast({ type: 'error', title: 'Load failed', message: err.message });
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, pushToast]);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  const handleCreate = async (e) => {
    e?.preventDefault();
    if (!newName.trim()) return;
    setCreateStatus('loading');
    try {
      const created = await api.createProject({
        name: newName.trim(),
        description: newDesc.trim(),
        source_type: 'upload',
        viewport_width: 1440,
        viewport_height: 900,
      });
      setCreateStatus('success');
      pushToast({ title: 'Project created', message: `Opened ${created.name} in Studio.` });
      setCreateOpen(false);
      setNewName('');
      setNewDesc('');
      navigate(`/studio/${created.id}`);
    } catch (err) {
      setCreateStatus('error');
      pushToast({ type: 'error', title: 'Create failed', message: err.message });
    }
  };

  const handleDelete = async (projectId) => {
    try {
      await api.deleteProject(projectId);
      setProjects((prev) => prev.filter((p) => p.id !== projectId));
      pushToast({ title: 'Deleted', message: 'Project removed permanently.' });
    } catch (err) {
      pushToast({ type: 'error', title: 'Delete failed', message: err.message });
    }
  };

  return (
    <div className="mx-auto max-w-7xl p-6 lg:p-8 space-y-7">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">
            Welcome back{user ? `, ${user.full_name.split(' ')[0]}` : ''}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Convert screenshots or live URLs into editable React + Tailwind applications.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/studio"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-surface px-4 py-2.5 text-sm font-medium text-slate-200 hover:border-indigo-500/50 transition-colors"
          >
            <Sparkles className="h-4 w-4 text-indigo-400" />
            Quick Studio
          </Link>
          <button
            type="button"
            onClick={() => {
              setCreateStatus('idle');
              setCreateOpen(true);
            }}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-500 shadow-glow transition-colors"
          >
            <FolderPlus className="h-4 w-4" />
            New Project
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-surface/70 p-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects by name or description..."
            className="w-full rounded-xl border border-slate-800 bg-canvas py-2 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <GlidePillTabs
          tabs={STATUS_TABS}
          activeTab={statusFilter}
          onChange={setStatusFilter}
          layoutGroupId="dashboard-filter-tabs"
          size="sm"
        />
      </div>

      {/* Project Grid */}
      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div
              key={n}
              className="h-64 animate-pulse rounded-2xl border border-slate-800 bg-surface/60"
            />
          ))}
        </div>
      ) : projects.length === 0 ? (
        <AnimatedCard className="p-12 text-center">
          <ImageIcon className="mx-auto h-10 w-10 text-indigo-400/70" />
          <h3 className="mt-4 text-base font-semibold text-white">No projects yet</h3>
          <p className="mt-1 text-sm text-slate-400">
            Create your first project or jump directly into Studio to upload a UI screenshot.
          </p>
          <button
            type="button"
            onClick={() => navigate('/studio')}
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-indigo-500"
          >
            Open Studio Workspace
          </button>
        </AnimatedCard>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((proj) => (
            <AnimatedCard key={proj.id} className="flex flex-col overflow-hidden">
              <div className="relative h-40 bg-canvas border-b border-slate-800 overflow-hidden">
                {proj.thumbnail_url ? (
                  <img
                    src={resolveStorageUrl(proj.thumbnail_url)}
                    alt={proj.name}
                    className="h-full w-full object-cover object-top"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center text-slate-600">
                    {proj.source_type === 'url' ? (
                      <Globe className="h-8 w-8" />
                    ) : (
                      <ImageIcon className="h-8 w-8" />
                    )}
                  </div>
                )}
                <span className="absolute right-3 top-3 rounded-full border border-slate-700 bg-slate-900/90 px-2.5 py-0.5 text-[11px] font-medium capitalize text-slate-200">
                  {proj.status}
                </span>
                {proj.is_demo_mode && (
                  <span className="absolute left-3 top-3 rounded-full border border-amber-500/40 bg-amber-950/90 px-2.5 py-0.5 text-[10px] font-medium text-amber-300">
                    Demo Mode
                  </span>
                )}
              </div>

              <div className="flex flex-1 flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="truncate text-base font-semibold text-white">{proj.name}</h3>
                    {typeof proj.latest_similarity_score === 'number' && (
                      <span className="shrink-0 rounded-md bg-emerald-500/15 px-2 py-0.5 text-xs font-medium text-emerald-300">
                        {Math.round(proj.latest_similarity_score * 100)}% SSIM
                      </span>
                    )}
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-400">
                    {proj.description || `${proj.viewport_width}×${proj.viewport_height} · v${proj.current_version}`}
                  </p>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3">
                  <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
                    <Clock className="h-3.5 w-3.5" />
                    <span>v{proj.current_version}</span>
                  </div>

                  <div className="flex items-center gap-2">
                    <HoldToConfirmButton
                      label="Delete"
                      holdingLabel="Keep holding..."
                      icon={Trash2}
                      onConfirm={() => handleDelete(proj.id)}
                    />
                    <Link
                      to={`/studio/${proj.id}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-indigo-600/20 border border-indigo-500/40 px-3 py-1.5 text-xs font-medium text-indigo-300 hover:bg-indigo-600 hover:text-white transition-colors"
                    >
                      Open
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </div>
              </div>
            </AnimatedCard>
          ))}
        </div>
      )}

      <AnimatedModal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create New Project"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">Project Name</label>
            <input
              type="text"
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="e.g. Stripe Billing Dashboard"
              className="w-full rounded-xl border border-slate-800 bg-canvas px-3.5 py-2.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300">
              Notes / Target Context (Optional)
            </label>
            <textarea
              rows={3}
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Describe interactions, responsive behavior, or component goals..."
              className="w-full rounded-xl border border-slate-800 bg-canvas px-3.5 py-2.5 text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-xl border border-slate-700 px-4 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
            <ProgressActionButton
              status={createStatus}
              onClick={handleCreate}
              idleLabel="Create & Open Studio"
              loadingLabel="Creating..."
              successLabel="Created"
            />
          </div>
        </form>
      </AnimatedModal>
    </div>
  );
}

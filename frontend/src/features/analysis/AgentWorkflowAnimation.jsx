import React, { useMemo } from 'react';
import { ReactFlow, Background } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { CheckCircle2, Circle, Loader2, SkipForward, XCircle } from 'lucide-react';

const STATUS_STYLE = {
  completed: {
    border: '1px solid rgba(16, 185, 129, 0.5)',
    background: 'rgba(6, 78, 59, 0.35)',
    color: '#D1FAE5',
  },
  running: {
    border: '1px solid rgba(99, 102, 241, 0.9)',
    background: 'rgba(49, 46, 129, 0.55)',
    color: '#FFFFFF',
    boxShadow: '0 0 18px rgba(99, 102, 241, 0.45)',
  },
  failed: {
    border: '1px solid rgba(244, 63, 94, 0.6)',
    background: 'rgba(136, 19, 55, 0.35)',
    color: '#FFE4E6',
  },
  skipped: {
    border: '1px dashed rgba(148, 163, 184, 0.4)',
    background: 'rgba(15, 23, 42, 0.6)',
    color: '#94A3B8',
  },
  pending: {
    border: '1px solid rgba(31, 42, 68, 0.9)',
    background: 'rgba(13, 19, 34, 0.9)',
    color: '#94A3B8',
  },
};

export default function AgentWorkflowAnimation({ agents = [], showGraph = false }) {
  const { nodes, edges } = useMemo(() => {
    const mappedNodes = agents.map((agent, index) => ({
      id: agent.id,
      position: { x: (index % 2) * 230, y: Math.floor(index / 2) * 95 },
      data: { label: `${index + 1}. ${agent.name.replace(' Agent', '')} (${agent.status})` },
      style: {
        ...(STATUS_STYLE[agent.status] || STATUS_STYLE.pending),
        borderRadius: 12,
        fontSize: 11,
        fontWeight: 600,
        padding: '8px 12px',
        width: 205,
      },
    }));

    const mappedEdges = agents.slice(0, -1).map((agent, idx) => {
      const next = agents[idx + 1];
      const active = agent.status === 'completed' && next.status === 'running';
      return {
        id: `e-${agent.id}-${next.id}`,
        source: agent.id,
        target: next.id,
        animated: active || agent.status === 'running',
        style: {
          stroke: active ? '#6366F1' : agent.status === 'completed' ? '#10B981' : '#334155',
          strokeWidth: 2,
        },
      };
    });

    return { nodes: mappedNodes, edges: mappedEdges };
  }, [agents]);

  if (!agents.length) {
    return (
      <div className="rounded-xl border border-slate-800 bg-canvas/70 p-4 text-xs text-slate-500">
        8 LangGraph agents ready: Vision → Layout → Styles → Components → Assets → Code → Validation → Refinement.
      </div>
    );
  }

  return (
    <div className="space-y-2.5">
      {showGraph && (
        <div className="h-72 w-full overflow-hidden rounded-xl border border-slate-800 bg-canvas">
          <ReactFlow nodes={nodes} edges={edges} fitView nodesDraggable={false}>
            <Background color="#1E293B" gap={18} />
          </ReactFlow>
        </div>
      )}

      <div className="space-y-1.5">
        {agents.map((agent, idx) => {
          const st = agent.status || 'pending';
          return (
            <div
              key={agent.id}
              className={`flex items-start gap-2.5 rounded-xl border px-3 py-2 text-xs transition-all ${
                st === 'running'
                  ? 'border-indigo-500/70 bg-indigo-500/10 shadow-glow'
                  : st === 'completed'
                  ? 'border-emerald-500/30 bg-emerald-950/20'
                  : st === 'failed'
                  ? 'border-rose-500/40 bg-rose-950/20'
                  : 'border-slate-800/80 bg-canvas/60'
              }`}
            >
              <div className="mt-0.5 shrink-0">
                {st === 'running' ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-400" />
                ) : st === 'completed' ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                ) : st === 'failed' ? (
                  <XCircle className="h-3.5 w-3.5 text-rose-400" />
                ) : st === 'skipped' ? (
                  <SkipForward className="h-3.5 w-3.5 text-slate-500" />
                ) : (
                  <Circle className="h-3.5 w-3.5 text-slate-600" />
                )}
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium text-slate-200">
                    {idx + 1}. {agent.name.replace(' Agent', '')}
                  </span>
                  {typeof agent.duration_ms === 'number' && (
                    <span className="shrink-0 text-[10px] text-slate-500">
                      {agent.duration_ms}ms
                    </span>
                  )}
                </div>
                {agent.summary && (
                  <p className="mt-0.5 truncate text-[11px] text-slate-400">{agent.summary}</p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

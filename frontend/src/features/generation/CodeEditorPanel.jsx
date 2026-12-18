import React, { useMemo, useState } from 'react';
import Editor from '@monaco-editor/react';
import { FileCode2, FolderOpen, RotateCcw, Save, Send, Sparkles } from 'lucide-react';
import { HoldToConfirmButton, ProgressActionButton } from '../../animations/MotionPrimitives';

const QUICK_PROMPTS = [
  'Make the navbar smaller',
  'Change the background to dark blue',
  'Add more spacing between the cards',
  'Change the button colour to purple',
];

export default function CodeEditorPanel({
  files,
  activePath,
  onSelectPath,
  onChangeFile,
  onSaveFiles,
  saveStatus,
  onResetFiles,
  onNaturalLanguageEdit,
  nlStatus,
}) {
  const [nlPrompt, setNlPrompt] = useState('');

  const activeFile = useMemo(
    () => files.find((f) => f.file_path === activePath) || files[0] || null,
    [files, activePath]
  );

  const monacoLang = useMemo(() => {
    const p = activeFile?.file_path || '';
    if (p.endsWith('.json')) return 'json';
    if (p.endsWith('.css')) return 'css';
    if (p.endsWith('.html')) return 'html';
    if (p.endsWith('.md')) return 'markdown';
    return 'javascript';
  }, [activeFile]);

  const handleApplyNl = (e) => {
    e?.preventDefault();
    if (!nlPrompt.trim()) return;
    onNaturalLanguageEdit?.(nlPrompt.trim(), () => setNlPrompt(''));
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-1 lg:grid-cols-12 rounded-2xl border border-slate-800 bg-surface/90 overflow-hidden h-[470px]">
        {/* File Tree */}
        <div className="lg:col-span-3 border-b lg:border-b-0 lg:border-r border-slate-800 bg-canvas/80 p-3 overflow-y-auto">
          <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <FolderOpen className="h-3.5 w-3.5 text-indigo-400" />
            <span>Project Files ({files.length})</span>
          </div>
          <div className="space-y-1">
            {files.map((f) => {
              const selected = activeFile?.file_path === f.file_path;
              return (
                <button
                  key={f.file_path}
                  type="button"
                  onClick={() => onSelectPath(f.file_path)}
                  className={`flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs transition-colors ${
                    selected
                      ? 'bg-indigo-500/20 text-indigo-200 border border-indigo-500/35'
                      : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-200 border border-transparent'
                  }`}
                >
                  <FileCode2 className="h-3.5 w-3.5 shrink-0" />
                  <span className="truncate">{f.file_path}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Monaco Editor */}
        <div className="lg:col-span-9 flex flex-col min-w-0">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-3.5 py-2 bg-surface">
            <span className="truncate font-mono text-xs text-slate-300">
              {activeFile ? activeFile.file_path : 'No file selected'}
            </span>
            <div className="flex items-center gap-2">
              {onResetFiles && (
                <HoldToConfirmButton
                  label="Reset Edits"
                  holdingLabel="Keep holding..."
                  icon={RotateCcw}
                  variant="warning"
                  onConfirm={onResetFiles}
                />
              )}
              <ProgressActionButton
                status={saveStatus}
                onClick={onSaveFiles}
                idleLabel="Save Code"
                loadingLabel="Saving..."
                successLabel="Saved"
                icon={Save}
                className="py-1.5 px-3 text-xs"
              />
            </div>
          </div>

          <div className="flex-1 min-h-0">
            {activeFile ? (
              <Editor
                height="100%"
                theme="vs-dark"
                language={monacoLang}
                value={activeFile.content}
                onChange={(val) => onChangeFile(activeFile.file_path, val ?? '')}
                options={{
                  minimap: { enabled: false },
                  fontSize: 13,
                  fontFamily: 'JetBrains Mono, monospace',
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                  tabSize: 2,
                }}
              />
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                Generate React code to edit source files in Monaco.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Natural Language Modification Dock */}
      <div className="rounded-2xl border border-slate-800 bg-surface/90 p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold text-white">
            <Sparkles className="h-4 w-4 text-cyan-400" />
            <span>Natural Language Code Editor</span>
          </div>
          <span className="text-[11px] text-slate-400">
            Modifies only targeted components & updates preview
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {QUICK_PROMPTS.map((qp) => (
            <button
              key={qp}
              type="button"
              onClick={() => setNlPrompt(qp)}
              className="rounded-full border border-slate-700 bg-canvas px-2.5 py-1 text-[11px] text-slate-300 hover:border-indigo-500/60 hover:text-white transition-colors"
            >
              {qp}
            </button>
          ))}
        </div>

        <form onSubmit={handleApplyNl} className="flex flex-col sm:flex-row gap-2.5">
          <input
            type="text"
            value={nlPrompt}
            onChange={(e) => setNlPrompt(e.target.value)}
            placeholder="Describe a UI change (e.g. 'Make the navbar smaller' or 'Move the sidebar to the right')..."
            className="flex-1 rounded-xl border border-slate-800 bg-canvas px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <ProgressActionButton
            status={nlStatus}
            onClick={handleApplyNl}
            idleLabel="Apply AI Edit"
            loadingLabel="Editing..."
            successLabel="Updated"
            icon={Send}
            disabled={!files.length}
            className="py-2 text-xs shrink-0"
          />
        </form>
      </div>
    </div>
  );
}

import React, { useRef, useState } from 'react';
import { motion } from 'framer-motion';
import { Globe, ImagePlus, Replace, Trash2, UploadCloud } from 'lucide-react';
import { GlidePillTabs, ProgressActionButton } from '../../animations/MotionPrimitives';
import { resolveStorageUrl } from '../../services/api';

const VIEWPORT_PRESETS = [
  { id: 'desktop', label: 'Desktop 1440×900', width: 1440, height: 900 },
  { id: 'laptop', label: 'Laptop 1280×800', width: 1280, height: 800 },
  { id: 'tablet', label: 'Tablet 768×1024', width: 768, height: 1024 },
  { id: 'mobile', label: 'Mobile 390×844', width: 390, height: 844 },
];

export default function UploadDropzone({
  previewUrl,
  viewport,
  onViewportChange,
  description,
  onDescriptionChange,
  onUploadFile,
  onCaptureUrl,
  onClearPreview,
  uploadStatus,
}) {
  const [inputMode, setInputMode] = useState('upload');
  const [dragging, setDragging] = useState(false);
  const [urlValue, setUrlValue] = useState('');
  const fileInputRef = useRef(null);

  const handleFiles = (files) => {
    const file = files?.[0];
    if (!file) return;
    onUploadFile?.(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleFiles(e.dataTransfer.files);
  };

  return (
    <div className="space-y-4">
      <GlidePillTabs
        size="sm"
        layoutGroupId="studio-input-mode"
        activeTab={inputMode}
        onChange={setInputMode}
        tabs={[
          { id: 'upload', label: 'Screenshot', icon: ImagePlus },
          { id: 'url', label: 'Public URL', icon: Globe },
        ]}
        className="w-full justify-between"
      />

      {inputMode === 'upload' ? (
        <div>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/jpg"
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />

          {previewUrl ? (
            <div className="overflow-hidden rounded-xl border border-slate-800 bg-canvas">
              <div className="relative h-40 overflow-hidden">
                <img
                  src={resolveStorageUrl(previewUrl)}
                  alt="Uploaded UI reference"
                  className="h-full w-full object-cover object-top"
                />
              </div>
              <div className="flex items-center justify-between border-t border-slate-800 px-3 py-2">
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex items-center gap-1.5 text-xs text-indigo-300 hover:text-indigo-200"
                >
                  <Replace className="h-3.5 w-3.5" />
                  Replace
                </button>
                <button
                  type="button"
                  onClick={onClearPreview}
                  className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-rose-300"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </button>
              </div>
            </div>
          ) : (
            <motion.div
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              animate={{
                borderColor: dragging ? '#6366F1' : '#1F2A44',
                backgroundColor: dragging ? 'rgba(99, 102, 241, 0.08)' : 'rgba(7, 11, 20, 0.7)',
              }}
              className="cursor-pointer rounded-xl border-2 border-dashed p-6 text-center transition-colors"
            >
              <UploadCloud className="mx-auto h-8 w-8 text-indigo-400" />
              <p className="mt-2 text-xs font-medium text-slate-200">
                Drag & drop PNG / JPG screenshot
              </p>
              <p className="mt-1 text-[11px] text-slate-500">or click to browse (max 10 MB)</p>
            </motion.div>
          )}
        </div>
      ) : (
        <div className="space-y-2.5">
          <input
            type="url"
            value={urlValue}
            onChange={(e) => setUrlValue(e.target.value)}
            placeholder="https://example.com"
            className="w-full rounded-xl border border-slate-800 bg-canvas px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <ProgressActionButton
            status={uploadStatus}
            onClick={() => urlValue.trim() && onCaptureUrl?.(urlValue.trim())}
            idleLabel="Capture Public URL"
            loadingLabel="Capturing..."
            successLabel="Captured"
            icon={Globe}
            className="w-full py-2 text-xs"
          />
          <p className="text-[11px] text-slate-500">
            Captures public websites via headless Chromium with SSRF protection.
          </p>
        </div>
      )}

      <div>
        <label className="mb-1.5 block text-[11px] font-medium text-slate-400">
          Target Viewport
        </label>
        <select
          value={`${viewport.width}x${viewport.height}`}
          onChange={(e) => {
            const preset = VIEWPORT_PRESETS.find(
              (p) => `${p.width}x${p.height}` === e.target.value
            );
            if (preset) onViewportChange({ width: preset.width, height: preset.height });
          }}
          className="w-full rounded-xl border border-slate-800 bg-canvas px-3 py-2 text-xs text-slate-200 focus:border-indigo-500 focus:outline-none"
        >
          {VIEWPORT_PRESETS.map((p) => (
            <option key={p.id} value={`${p.width}x${p.height}`}>
              {p.label}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="mb-1.5 block text-[11px] font-medium text-slate-400">
          Output Notes (Optional)
        </label>
        <textarea
          rows={2}
          value={description}
          onChange={(e) => onDescriptionChange(e.target.value)}
          placeholder="e.g. Keep dark SaaS theme, make cards interactive..."
          className="w-full rounded-xl border border-slate-800 bg-canvas px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
      </div>
    </div>
  );
}

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Maximize2, Minimize2, Monitor, RefreshCw, Smartphone, Tablet } from 'lucide-react';
import { GlidePillTabs } from '../../animations/MotionPrimitives';

const DEVICE_TABS = [
  { id: 'desktop', label: 'Desktop', icon: Monitor, width: '100%' },
  { id: 'tablet', label: 'Tablet', icon: Tablet, width: '768px' },
  { id: 'mobile', label: 'Mobile', icon: Smartphone, width: '390px' },
];

export default function LivePreviewPane({ html, onRefresh, hasFiles }) {
  const [device, setDevice] = useState('desktop');
  const [fullscreen, setFullscreen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  const selectedWidth = DEVICE_TABS.find((d) => d.id === device)?.width || '100%';

  const handleRefresh = () => {
    setRefreshKey((k) => k + 1);
    onRefresh?.();
  };

  return (
    <div
      className={`flex flex-col rounded-2xl border border-slate-800 bg-surface/90 overflow-hidden ${
        fullscreen ? 'fixed inset-4 z-50 shadow-2xl' : 'h-[620px]'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-2.5">
        <GlidePillTabs
          size="sm"
          layoutGroupId="preview-device-tabs"
          activeTab={device}
          onChange={setDevice}
          tabs={DEVICE_TABS}
        />

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleRefresh}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-canvas px-2.5 py-1.5 text-xs text-slate-300 hover:text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <button
            type="button"
            onClick={() => setFullscreen((f) => !f)}
            className="rounded-lg border border-slate-700 bg-canvas p-1.5 text-slate-300 hover:text-white"
            aria-label="Toggle Fullscreen Preview"
          >
            {fullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>

      <div className="flex flex-1 items-start justify-center overflow-auto bg-canvas/90 p-4">
        {hasFiles && html ? (
          <motion.div
            layout
            transition={{ duration: 0.25, ease: 'easeOut' }}
            style={{ width: selectedWidth, maxWidth: '100%' }}
            className="h-full overflow-hidden rounded-xl border border-slate-800 bg-slate-950 shadow-xl"
          >
            <iframe
              key={refreshKey}
              title="VisionCraft Isolated Preview"
              sandbox="allow-scripts"
              srcDoc={html}
              className="h-full w-full border-0"
            />
          </motion.div>
        ) : (
          <div className="flex h-full w-full items-center justify-center text-center text-sm text-slate-500">
            Upload a screenshot or URL and run the multi-agent pipeline to render a live preview.
          </div>
        )}
      </div>
    </div>
  );
}

import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Code2,
  Cpu,
  Download,
  Eye,
  GitCompare,
  Layers,
  ShieldCheck,
  Sparkles,
  Wand2,
} from 'lucide-react';
import { AnimatedCard, GlidePillTabs } from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';

const DEMO_TABS = [
  { id: 'vision', label: '1. Vision JSON', icon: Eye },
  { id: 'code', label: '2. React + Tailwind', icon: Code2 },
  { id: 'diff', label: '3. SSIM Validation', icon: GitCompare },
];

const PIPELINE_STEPS = [
  { title: 'Vision Analysis', desc: 'Multimodal LLM + OpenCV + RapidOCR extract layout regions, text, and visual hierarchy.' },
  { title: 'Design System', desc: 'Deterministic + AI token extraction maps colors, typography, radii, and spacing.' },
  { title: '8-Agent LangGraph', desc: 'Specialized agents decompose components, generate modular JSX, and verify structure.' },
  { title: 'Visual Refinement', desc: 'Playwright renders the React app and compares SSIM + pixel heatmaps to fix mismatches.' },
];

const TECH_STACK = [
  'React 18',
  'Tailwind CSS',
  'Framer Motion',
  'Monaco Editor',
  'React Flow',
  'FastAPI',
  'LangGraph',
  'Gemini / OpenAI Vision',
  'OpenCV & RapidOCR',
  'Playwright',
  'scikit-image SSIM',
  'PostgreSQL / SQLAlchemy',
];

export default function LandingPage() {
  const { user } = useAuth();
  const [demoTab, setDemoTab] = useState('vision');

  return (
    <div className="min-h-screen bg-canvas text-slate-100 bg-grid-pattern">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-canvas/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-400 text-white shadow-glow">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="text-base font-bold tracking-tight">
              VisionCraft <span className="text-indigo-400">AI</span>
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm text-slate-300">
            <a href="#pipeline" className="hover:text-white transition-colors">Pipeline</a>
            <a href="#demo" className="hover:text-white transition-colors">Interactive Demo</a>
            <a href="#stack" className="hover:text-white transition-colors">Tech Stack</a>
          </nav>

          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 transition-colors"
              >
                Open Studio
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/auth"
                  className="rounded-xl px-3.5 py-2 text-sm font-medium text-slate-300 hover:text-white transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 shadow-glow transition-colors"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pt-16 pb-20 sm:px-6 lg:pt-24">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="mx-auto max-w-3xl text-center"
        >
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3.5 py-1 text-xs font-medium text-indigo-300">
            <Cpu className="h-3.5 w-3.5" />
            <span>8-Agent LangGraph UI Reverse Engineering Studio</span>
          </div>

          <h1 className="text-4xl font-bold tracking-tight text-white sm:text-6xl leading-[1.1]">
            Turn Any UI Screenshot Into{' '}
            <span className="bg-gradient-to-r from-indigo-400 via-cyan-300 to-indigo-400 bg-clip-text text-transparent">
              Editable React Code
            </span>
          </h1>

          <p className="mt-6 text-base sm:text-lg text-slate-400 leading-relaxed">
            Upload a screenshot or capture a public URL. VisionCraft AI orchestrates computer
            vision, multimodal LLMs, design token extraction, isolated React previewing, and
            Playwright SSIM visual refinement—exportable as a clean Vite + Tailwind ZIP.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link
              to={user ? '/studio' : '/auth?mode=register'}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white hover:bg-indigo-500 shadow-glow transition-all"
            >
              Launch Studio Workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <a
              href="#demo"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-surface px-6 py-3 text-sm font-medium text-slate-200 hover:border-slate-500 transition-colors"
            >
              Inspect Pipeline Demo
            </a>
          </div>
        </motion.div>

        {/* Interactive Demo Preview */}
        <div id="demo" className="mt-16 rounded-2xl border border-slate-800 bg-surface/90 p-5 sm:p-7 shadow-2xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div>
              <h2 className="text-base font-semibold text-white">Live Pipeline Inspection</h2>
              <p className="text-xs text-slate-400">
                Inspect structured outputs generated by the VisionCraft multi-agent workflow
              </p>
            </div>
            <GlidePillTabs
              tabs={DEMO_TABS}
              activeTab={demoTab}
              onChange={setDemoTab}
              layoutGroupId="landing-demo-tabs"
            />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-2 items-stretch">
            <div className="rounded-xl border border-slate-800 bg-canvas/90 p-5 flex flex-col justify-between">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-3">
                <span>Reference Input · 1440×900</span>
                <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-emerald-300">
                  OpenCV + OCR Ready
                </span>
              </div>
              <div className="rounded-xl border border-slate-800 bg-gradient-to-br from-slate-900 to-slate-950 p-4 space-y-3">
                <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full bg-indigo-500" />
                    <span className="text-xs font-semibold text-slate-200">Acme Analytics</span>
                  </div>
                  <div className="flex gap-2">
                    <span className="h-5 w-14 rounded bg-slate-800" />
                    <span className="h-5 w-20 rounded bg-indigo-600/80 text-[10px] flex items-center justify-center text-white">
                      Get Started
                    </span>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-2.5">
                  {['MRR $48.2k', 'Active 12.4k', 'Retention 94%'].map((stat) => (
                    <div key={stat} className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
                      <p className="text-[11px] text-slate-400">Metric</p>
                      <p className="text-xs font-semibold text-white mt-1">{stat}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-canvas/90 p-5 font-mono text-xs text-slate-300 overflow-x-auto">
              {demoTab === 'vision' && (
                <pre className="leading-relaxed">{`{
  "page_type": "analytics-dashboard",
  "layout": { "type": "topbar-grid", "columns": 3 },
  "theme": { "background": "#0B1120", "primary": "#6366F1" },
  "components": [
    { "type": "Navbar", "items": ["Overview", "Metrics", "Get Started"] },
    { "type": "KpiCardGrid", "count": 3, "gap": "16px" }
  ]
}`}</pre>
              )}
              {demoTab === 'code' && (
                <pre className="leading-relaxed text-cyan-200">{`import KpiCard from './components/KpiCard';

export default function Dashboard() {
  return (
    <div className="min-h-screen bg-[#0B1120] text-white p-6">
      <header className="flex items-center justify-between pb-4 border-b border-slate-800">
        <span className="font-semibold">Acme Analytics</span>
        <button className="rounded-lg bg-indigo-600 px-3 py-1.5 text-sm">Get Started</button>
      </header>
      <section className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
        <KpiCard title="MRR" value="$48.2k" />
      </section>
    </div>
  );
}`}</pre>
              )}
              {demoTab === 'diff' && (
                <div className="space-y-3 font-sans">
                  <div className="flex items-center justify-between rounded-lg bg-slate-900 p-3 border border-slate-800">
                    <span className="text-xs text-slate-300">Structural Similarity (SSIM)</span>
                    <span className="text-sm font-bold text-emerald-400">94.6%</span>
                  </div>
                  <div className="flex items-center justify-between rounded-lg bg-slate-900 p-3 border border-slate-800">
                    <span className="text-xs text-slate-300">Layout Alignment Score</span>
                    <span className="text-sm font-bold text-indigo-400">96.2%</span>
                  </div>
                  <p className="text-xs text-slate-400">
                    Refinement Agent automatically tightened card padding (`p-4` → `p-3`) and
                    matched border contrast (`border-slate-800`) on Iteration 2.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Pipeline Highlights */}
      <section id="pipeline" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mb-10 text-center">
          <h2 className="text-2xl font-bold text-white sm:text-3xl">End-to-End Engineering Pipeline</h2>
          <p className="mt-2 text-sm text-slate-400">
            Deterministic computer vision combined with specialized LangGraph AI agents
          </p>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {PIPELINE_STEPS.map((step, i) => (
            <AnimatedCard key={step.title} className="p-6">
              <div className="mb-4 flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/15 text-sm font-bold text-indigo-300">
                0{i + 1}
              </div>
              <h3 className="text-base font-semibold text-white">{step.title}</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">{step.desc}</p>
            </AnimatedCard>
          ))}
        </div>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          <AnimatedCard className="p-6">
            <Wand2 className="h-5 w-5 text-cyan-400 mb-3" />
            <h3 className="font-semibold text-white">Natural Language Refinement</h3>
            <p className="mt-1.5 text-sm text-slate-400">
              Request targeted edits like “move the sidebar right” or “increase card spacing” without
              clobbering unrelated components.
            </p>
          </AnimatedCard>
          <AnimatedCard className="p-6">
            <ShieldCheck className="h-5 w-5 text-emerald-400 mb-3" />
            <h3 className="font-semibold text-white">SSRF & Sandbox Isolation</h3>
            <p className="mt-1.5 text-sm text-slate-400">
              Public URL capture validates DNS against private IPs and metadata endpoints; previews
              execute in sandboxed browser iframes.
            </p>
          </AnimatedCard>
          <AnimatedCard className="p-6">
            <Download className="h-5 w-5 text-indigo-400 mb-3" />
            <h3 className="font-semibold text-white">Standalone Vite ZIP Export</h3>
            <p className="mt-1.5 text-sm text-slate-400">
              Download a ready-to-run React + Tailwind project with `package.json`, modular
              components, styles, and README.
            </p>
          </AnimatedCard>
        </div>
      </section>

      {/* Tech Stack */}
      <section id="stack" className="border-t border-slate-800/80 bg-surface/40 py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 text-center">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-400">
            <Layers className="h-3.5 w-3.5" />
            <span>Production Architecture</span>
          </div>
          <div className="mt-6 flex flex-wrap justify-center gap-2.5">
            {TECH_STACK.map((item) => (
              <span
                key={item}
                className="rounded-full border border-slate-800 bg-canvas px-3.5 py-1.5 text-xs font-medium text-slate-300"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

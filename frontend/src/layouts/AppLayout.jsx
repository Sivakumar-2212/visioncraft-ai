import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ChevronLeft,
  ChevronRight,
  Clock,
  FolderKanban,
  GitCompare,
  Layers,
  LogOut,
  Settings,
  Sparkles,
} from 'lucide-react';
import { AnimatedSidebar } from '../animations/MotionPrimitives';
import { useAuth } from '../context/AuthContext';

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const navItems = [
    { to: '/dashboard', label: 'Projects', icon: FolderKanban },
    { to: '/studio', label: 'Studio Workspace', icon: Layers },
    { to: '/compare', label: 'Visual Compare', icon: GitCompare },
    { to: '/history', label: 'Version History', icon: Clock },
    { to: '/settings', label: 'Settings', icon: Settings },
  ];

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  return (
    <div className="flex min-h-screen bg-canvas text-slate-100">
      <AnimatedSidebar collapsed={collapsed} className="hidden md:flex flex-col justify-between">
        <div>
          <div className="flex h-16 items-center justify-between border-b border-slate-800/80 px-4">
            <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-400 text-white shadow-glow">
                <Sparkles className="h-4 w-4" />
              </div>
              {!collapsed && (
                <motion.span
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="whitespace-nowrap text-sm font-bold tracking-tight text-white"
                >
                  VisionCraft <span className="text-indigo-400">AI</span>
                </motion.span>
              )}
            </Link>
            <button
              type="button"
              onClick={() => setCollapsed((c) => !c)}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </button>
          </div>

          <nav className="mt-4 space-y-1 px-2.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-indigo-500/15 text-indigo-300 border border-indigo-500/30'
                        : 'text-slate-400 hover:bg-slate-800/70 hover:text-slate-100 border border-transparent'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && (
                    <span className="truncate whitespace-nowrap">{item.label}</span>
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="border-t border-slate-800/80 p-3">
          {!collapsed && user && (
            <div className="mb-3 rounded-xl bg-slate-900/70 px-3 py-2.5">
              <p className="truncate text-xs font-semibold text-slate-200">{user.full_name}</p>
              <p className="truncate text-[11px] text-slate-400">{user.email}</p>
            </div>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-slate-400 hover:bg-rose-500/10 hover:text-rose-300 transition-colors"
          >
            <LogOut className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </AnimatedSidebar>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile header */}
        <header className="flex h-14 items-center justify-between border-b border-slate-800/80 bg-surface/90 px-4 md:hidden">
          <Link to="/dashboard" className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-indigo-400" />
            <span className="text-sm font-bold">VisionCraft AI</span>
          </Link>
          <div className="flex items-center gap-2">
            <Link to="/dashboard" className="rounded-lg px-2.5 py-1 text-xs text-slate-300 bg-slate-800">
              Projects
            </Link>
            <Link to="/studio" className="rounded-lg px-2.5 py-1 text-xs text-indigo-300 bg-indigo-500/15">
              Studio
            </Link>
            <Link to="/settings" className="rounded-lg p-1.5 text-slate-400">
              <Settings className="h-4 w-4" />
            </Link>
          </div>
        </header>

        <main className="flex-1 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

import json
import re
from typing import Any, Dict, List, Optional


DEFAULT_ICON_NAMES = [
    "Menu", "X", "Search", "Bell", "User", "Settings", "Home", "BarChart3", "TrendingUp",
    "ArrowRight", "ArrowLeft", "Check", "Plus", "Star", "Sparkles", "Layers", "Shield",
    "Zap", "Globe", "Mail", "ChevronRight", "ChevronLeft", "ChevronDown", "ChevronUp",
    "Folder", "FileText", "CreditCard", "Activity", "Users", "Calendar", "Clock",
    "ArrowUpRight", "CheckCircle", "CheckCircle2", "Code", "Cpu", "Database", "Download",
    "ExternalLink", "Eye", "Filter", "Grid", "Heart", "HelpCircle", "Image", "Info",
    "Layout", "LayoutDashboard", "Lock", "LogOut", "MessageSquare", "Moon", "PieChart",
    "Play", "RefreshCw", "Send", "Server", "Share2", "ShoppingBag", "ShoppingCart",
    "Sliders", "SlidersHorizontal", "Sun", "Terminal", "Trash2", "Upload", "Wallet",
    "Bookmark", "MoreHorizontal", "MoreVertical", "Compass", "Briefcase", "Tag",
]


def _extract_lucide_icons(files: List[Dict[str, Any]]) -> List[str]:
    names = set(DEFAULT_ICON_NAMES)
    pattern = re.compile(
        r"import\s*\{([^}]+)\}\s*from\s*['\"]lucide-react['\"]",
        re.MULTILINE,
    )
    for f in files:
        content = f.get("content", "")
        for match in pattern.findall(content):
            for raw_item in match.split(","):
                item = raw_item.strip()
                if not item:
                    continue
                if " as " in item:
                    item = item.split(" as ", 1)[1].strip()
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", item):
                    names.add(item)
    return sorted(names)


def _strip_imports_exports(code: str) -> str:
    # Strip `import ... from '...'` and `import '...'` even when minified onto one line
    cleaned = re.sub(
        r"(?m)(?:^|(?<=;))\s*import\s+(?:[A-Za-z0-9_*{},\s]+\s+from\s+)?['\"][^'\"]+['\"]\s*;?",
        "",
        code,
    )
    # Strip `export default function` / `export default class` (including mid-line after `;`)
    cleaned = re.sub(
        r"(?m)(?:^|(?<=;))\s*export\s+default\s+(function|class)\b",
        r" \1",
        cleaned,
    )
    # Strip `export function|const|let|var|class`
    cleaned = re.sub(
        r"(?m)(?:^|(?<=;))\s*export\s+(function|const|let|var|class)\b",
        r" \1",
        cleaned,
    )
    # Strip trailing `export default App;` or `export { Foo, Bar };`
    cleaned = re.sub(
        r"(?m)(?:^|(?<=;))\s*export\s+default\s+[A-Za-z0-9_$]+\s*;?",
        "",
        cleaned,
    )
    cleaned = re.sub(
        r"(?m)(?:^|(?<=;))\s*export\s*\{[^}]*\}\s*;?",
        "",
        cleaned,
    )
    return cleaned.strip()


def build_sandbox_preview_html(
    files: List[Dict[str, Any]],
    design_tokens: Optional[Dict[str, Any]] = None,
    title: str = "VisionCraft Live Preview",
) -> str:
    """
    Build a self-contained HTML document that renders the generated React + Tailwind
    project inside a sandboxed iframe or headless Playwright browser.
    """
    tokens = design_tokens or {}
    colors = tokens.get("colors", {})
    bg = colors.get("background", "#0F172A")
    surface = colors.get("surface", "#1E293B")
    primary = colors.get("primary", "#6366F1")
    text_color = colors.get("text", "#F8FAFC")

    jsx_files = [
        f
        for f in files
        if f.get("file_path", "").endswith((".jsx", ".js"))
        and not f.get("file_path", "").endswith("main.jsx")
        and not f.get("file_path", "").endswith("config.js")
    ]
    icon_names_json = json.dumps(_extract_lucide_icons(jsx_files))

    # Put components before App.jsx so symbols are defined before App renders
    components = [f for f in jsx_files if "components/" in f.get("file_path", "")]
    app_files = [f for f in jsx_files if f.get("file_path", "") in ("src/App.jsx", "App.jsx")]
    others = [f for f in jsx_files if f not in components and f not in app_files]

    ordered = components + others + app_files
    combined_jsx = "\n\n".join(
        f"// --- {f.get('file_path')} ---\n{_strip_imports_exports(f.get('content', ''))}"
        for f in ordered
    )

    mount_snippet = """
const __rootEl = document.getElementById('root');
if (typeof App !== 'undefined' && typeof ReactDOM !== 'undefined') {
  ReactDOM.createRoot(__rootEl).render(
    React.createElement(window.ErrorBoundary, null, React.createElement(App))
  );
}
"""
    full_jsx = f"{combined_jsx}\n{mount_snippet}"

    css_files = [f.get("content", "") for f in files if f.get("file_path", "").endswith(".css")]
    extra_css = "\n".join(
        re.sub(r"@tailwind\s+\w+;", "", css) for css in css_files
    )

    safe_jsx_json = json.dumps(full_jsx)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <script defer src="https://cdn.tailwindcss.com"></script>
  <script defer crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
  <script defer crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
  <script defer src="https://unpkg.com/@babel/standalone@7.26.5/babel.min.js"></script>
  <style>
    :root {{
      --vc-bg: {bg};
      --vc-surface: {surface};
      --vc-primary: {primary};
      --vc-text: {text_color};
    }}
    * {{ box-sizing: border-box; }}
    html, body, #root {{ margin: 0; padding: 0; min-height: 100vh; background: var(--vc-bg); color: var(--vc-text); font-family: Inter, system-ui, -apple-system, sans-serif; }}
    {extra_css}
  </style>
</head>
<body>
  <div id="root"></div>
  <script>
    window.addEventListener('DOMContentLoaded', function () {{
      const {{ useState, useEffect, useMemo, useCallback, useRef }} = window.React || {{}};

      // Minimal inline icon fallback proxy so generated Lucide icon components never crash offline/sandboxed
      const __IconFallback = (name) => function IconComp(props) {{
        const cls = (props && props.className) || 'w-4 h-4';
        return React.createElement('svg', {{
          className: cls,
          viewBox: '0 0 24 24',
          fill: 'none',
          stroke: 'currentColor',
          strokeWidth: 2,
          strokeLinecap: 'round',
          strokeLinejoin: 'round',
          'data-icon': name,
        }}, React.createElement('rect', {{ x: 3, y: 3, width: 18, height: 18, rx: 4 }}));
      }};

      const __iconNames = {icon_names_json};
      for (const __n of __iconNames) {{
        if (typeof window[__n] === 'undefined') {{
          window[__n] = __IconFallback(__n);
        }}
      }}

      if (typeof React !== 'undefined') {{
        class ErrorBoundary extends React.Component {{
          constructor(props) {{
            super(props);
            this.state = {{ error: null }};
          }}
          static getDerivedStateFromError(error) {{
            return {{ error }};
          }}
          render() {{
            if (this.state.error) {{
              return React.createElement('div', {{
                style: {{ padding: '24px', background: '#1e1b4b', color: '#fecdd3', fontFamily: 'monospace', fontSize: '13px' }}
              }}, 'Preview Render Error: ' + this.state.error.message);
            }}
            return this.props.children;
          }}
        }}
        window.ErrorBoundary = ErrorBoundary;
      }}

      (function boot() {{
        const source = {safe_jsx_json};
        if (typeof Babel !== 'undefined' && typeof React !== 'undefined') {{
          try {{
            const compiled = Babel.transform(source, {{
              presets: [['react', {{ runtime: 'classic' }}]],
            }}).code;
            const fn = new Function(
              'React',
              'ReactDOM',
              'ErrorBoundary',
              'useState',
              'useEffect',
              'useMemo',
              'useCallback',
              'useRef',
              compiled
            );
            fn(React, ReactDOM, window.ErrorBoundary, useState, useEffect, useMemo, useCallback, useRef);
          }} catch (err) {{
            document.getElementById('root').innerHTML =
              '<div style="padding:24px;color:#fda4af;font-family:monospace;">Compile Error: ' + String(err.message || err) + '</div>';
          }}
        }} else {{
          // Offline / CDN-unavailable fallback preview shell
          document.getElementById('root').innerHTML =
            '<div style="padding:32px;background:{bg};color:{text_color};min-height:100vh;">' +
            '<div style="max-width:960px;margin:0 auto;padding:24px;border-radius:16px;background:{surface};border:1px solid rgba(148,163,184,0.2);">' +
            '<h2 style="margin:0 0 8px 0;font-size:18px;">Generated React Project Ready</h2>' +
            '<p style="margin:0;opacity:0.75;font-size:13px;">External browser CDN scripts could not be loaded in this isolated environment. Export ZIP and run npm install && npm run dev for full Vite bundling.</p>' +
            '</div></div>';
        }}
      }})();
    }});
  </script>
</body>
</html>
"""
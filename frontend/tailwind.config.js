/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        canvas: '#070B14',
        surface: '#0D1322',
        elevated: '#131B2E',
        border: '#1F2A44',
        accent: {
          DEFAULT: '#6366F1',
          hover: '#5558E6',
          glow: 'rgba(99, 102, 241, 0.25)',
        },
        cyan: {
          accent: '#22D3EE',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        soft: '0 8px 30px rgba(0, 0, 0, 0.35)',
        glow: '0 0 24px rgba(99, 102, 241, 0.22)',
      },
    },
  },
  plugins: [],
}

/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./app/**/*.{js,ts,jsx,tsx}', './components/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#090e1a',
        surface: '#0f1829',
        border: '#1e2d45',
        accent: '#00d4ff',
        warn: '#f59e0b',
        danger: '#ef4444',
        success: '#10b981',
        muted: '#4a6080',
        text: '#e2eaf5',
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}

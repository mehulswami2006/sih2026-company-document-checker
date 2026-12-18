/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Light sage/canvas background matching the reference
        canvas: '#EBF1EB',
        'canvas-100': '#E2EAE3',
        'canvas-200': '#D4DFD6',

        // Deep rich green from the reference hero header
        forest: {
          50:  '#F0F7F2',
          100: '#D8ECDC',
          200: '#B4DAB9',
          400: '#48A85F',
          500: '#25873E',
          600: '#1A6B2A',   // Hero background from screenshot
          700: '#145521',   // Top notice bar
          800: '#0E3E17',
          900: '#08280D',
        },

        // Warm orange accent from the reference badge & action buttons
        ember: {
          50:  '#FDF4EC',
          100: '#FAE5D3',
          200: '#F5CAA7',
          400: '#E8964F',
          500: '#E07A2E',   // Tag & CTA orange from screenshot
          600: '#C76319',
          700: '#A34B0B',
          800: '#7F3604',
        },

        // Violation red — strictly for failures
        violation: {
          50:  '#FEF2F2',
          100: '#FEE2E2',
          200: '#FECACA',
          500: '#EF4444',
          600: '#DC2626',
          700: '#B91C1C',
        },

        // Clean ink neutrals
        ink: {
          50:  '#F8FAF8',
          100: '#EDF2EE',
          200: '#D5E0D7',
          300: '#B4C3B7',
          400: '#8A9D8E',
          500: '#647568',
          600: '#4A584E',
          700: '#343E37',
          800: '#222A24',
          900: '#141A15',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      boxShadow: {
        'xs': '0 1px 2px 0 rgba(20,26,21,0.05)',
        'sm': '0 1px 4px 0 rgba(20,26,21,0.07)',
        'md': '0 2px 8px 0 rgba(20,26,21,0.09)',
      },
    },
  },
  plugins: [],
}

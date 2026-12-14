/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Harbor Heritage Palette
        harbor: {
          50: '#F4F6F8',
          100: '#E5EAEF',
          200: '#C6D2DC',
          300: '#9EB3C3',
          400: '#6E8CA2',
          500: '#4A6B82',
          600: '#365165',
          700: '#2A4050',
          800: '#243746', // Primary Harbor Slate
          900: '#1A2833',
          950: '#111A22',
          DEFAULT: '#243746',
        },
        paper: {
          50: '#FCFBF9',
          100: '#F9F8F5',
          200: '#F4F2EC', // Warm Paper Canvas
          300: '#E8E5DC',
          400: '#DDD8CB',
          500: '#CDC6B5',
          DEFAULT: '#F4F2EC',
        },
        seagreen: {
          50: '#F2F6F5',
          100: '#E0ECEB',
          200: '#C1DBD9',
          300: '#9EBFBD',
          400: '#759E9B',
          500: '#527C78', // Muted Sea Green
          600: '#436662',
          700: '#35504D',
          800: '#283B39',
          DEFAULT: '#527C78',
        },
        brass: {
          50: '#FAF7F2',
          100: '#F2EBE0',
          200: '#E4D5BE',
          300: '#D3BB98',
          400: '#C2A374',
          500: '#B18A58', // Brass
          600: '#997343',
          700: '#7B5B33',
          800: '#5E4426',
          DEFAULT: '#B18A58',
        },
        stonegrey: {
          50: '#FBFAF9',
          100: '#F5F4F1',
          200: '#EAE8E3',
          300: '#D9D7D0', // Stone Grey
          400: '#C2BFB6',
          500: '#A4A096',
          600: '#837F75',
          DEFAULT: '#D9D7D0',
        },
      },
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
        display: ['Cinzel', 'Plus Jakarta Sans', 'serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.35s ease-out forwards',
        'slide-up': 'slideUp 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'subtle-pulse': 'subtlePulse 3s infinite ease-in-out',
        'route-dash': 'routeDash 20s linear infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        subtlePulse: {
          '0%, 100%': { opacity: '1', transform: 'scale(1)' },
          '50%': { opacity: '0.85', transform: 'scale(1.03)' },
        },
        routeDash: {
          to: { strokeDashoffset: '-100' },
        },
      },
    },
  },
  plugins: [],
}

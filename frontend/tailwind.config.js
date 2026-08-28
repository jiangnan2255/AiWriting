export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // 主色调 - 深海军蓝系列
        navy: {
          50: '#f0f4f8',
          100: '#e0e9f5',
          200: '#c9ddf0',
          300: '#a8c8e6',
          400: '#7cafd6',
          500: '#548fc5',
          600: '#2f6ea8',
          700: '#1a4a82',
          800: '#0a2d5c',
          900: '#0a1628',  // 主背景色
          950: '#051a35',
        },

        // 文本色调 - 米色/奶油色系列
        cream: {
          50: '#fafaf9',
          100: '#f5f0e6',  // 主文本色
          200: '#e8e0d0',
          300: '#d4c9b8',
          400: '#bfae96',
          500: '#a89372',
          600: '#8f7652',
          700: '#755a34',
          800: '#5c4420',
          900: '#4a3614',
        },

        // 点缀色调 - 金色系列
        gold: {
          50: '#fdf6e3',
          100: '#fce8c5',
          200: '#f8d39c',
          300: '#f0b86a',
          400: '#e8a048',
          500: '#c9a959',  // 主金色
          600: '#aa8a47',
          700: '#8a6b37',
          800: '#6b4c27',
          900: '#4c3019',
        },

        // 辅助色调
        sage: {
          100: '#f0f5f0',
          200: '#e0ebe0',
          300: '#c7ddd4',
          400: '#9fc9bc',
          500: '#72b49d',
          600: '#4c9279',
          700: '#307058',
          800: '#1f513e',
          900: '#16342a',
        }
      },

      fontFamily: {
        display: ['"Playfair Display"', 'serif'],
        body: ['"DM Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },

      fontSize: {
        'hero': 'clamp(3rem, 8vw, 6rem)',
        'heading-lg': 'clamp(2rem, 5vw, 4rem)',
        'heading-md': 'clamp(1.5rem, 4vw, 2.5rem)',
        'heading-sm': 'clamp(1.25rem, 3vw, 1.75rem)',
      },

      spacing: {
        '128': '32rem',
        '144': '36rem',
        '160': '40rem',
      },

      animation: {
        'fade-in': 'fadeIn 0.8s ease-out',
        'slide-up': 'slideUp 0.6s ease-out',
        'slide-in-right': 'slideInRight 0.6s ease-out',
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'float': 'float 6s ease-in-out infinite',
      },

      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(30px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideInRight: {
          '0%': { opacity: '0', transform: 'translateX(-30px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-20px)' },
        },
      },

      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
        'hero-gradient': 'radial-gradient(ellipse at top right, #1a4a82 0%, transparent 50%), radial-gradient(ellipse at bottom left, #8f7652 0%, transparent 50%), #0a1628',
        'gold-gradient': 'linear-gradient(135deg, #c9a959 0%, #f8d39c 50%, #c9a959 100%)',
        'subtle-gradient': 'linear-gradient(180deg, rgba(10, 22, 40, 0.8) 0%, rgba(10, 22, 40, 1) 100%)',
      },
    },
  },
  plugins: [],
}
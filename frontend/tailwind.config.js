/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          50: "#F5F6F7",
          100: "#E7E9EC",
          200: "#C9CED6",
          300: "#9AA3B0",
          400: "#66707F",
          500: "#444E5C",
          600: "#2C3541",
          700: "#1D2530",
          800: "#141A22",
          900: "#0D1218",
        },
        paper: {
          50: "#FCFBF8",
          100: "#F7F4EE",
          200: "#F0EBE1",
          300: "#E5DDCF",
          400: "#D3C7B4",
        },
        clay: {
          50: "#FDF5F1",
          100: "#FAE7DE",
          200: "#F3C9B7",
          300: "#E9A184",
          400: "#DC7452",
          500: "#C9502C",
          600: "#A93C20",
          700: "#882F1B",
        },
        moss: {
          400: "#4F8A72",
          500: "#3B735C",
          600: "#2E5C49",
        },
        gold: {
          400: "#D9A441",
          500: "#BF8A28",
        },
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "PingFang SC",
          "Hiragino Sans GB",
          "Microsoft YaHei",
          "Noto Sans SC",
          "sans-serif",
        ],
        display: ["Georgia", "Songti SC", "Noto Serif SC", "serif"],
        mono: ["JetBrains Mono", "SFMono-Regular", "Consolas", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(20, 26, 34, 0.04), 0 12px 32px -20px rgba(20, 26, 34, 0.25)",
        lift: "0 18px 48px -24px rgba(20, 26, 34, 0.42)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.45" },
        },
      },
      animation: {
        "fade-up": "fade-up .35s ease-out both",
        "pulse-soft": "pulseSoft 1.6s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

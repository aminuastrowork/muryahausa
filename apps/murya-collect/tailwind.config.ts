import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        cosmo: {
          950: "#050712",
          900: "#0b1024",
          800: "#121a38",
          700: "#1b2752",
        },
        aurora: {
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
        },
        nebula: {
          400: "#a78bfa",
          500: "#8b5cf6",
          600: "#7c3aed",
        },
      },
      boxShadow: {
        cosmo: "0 0 32px -8px rgba(34, 211, 238, 0.25)",
        orb: "0 0 40px 2px rgba(16, 185, 129, 0.38)",
      },
    },
  },
  plugins: [],
};

export default config;

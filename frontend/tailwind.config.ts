import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        support: "#22c55e",
        resistance: "#ef4444",
        trendline: "#3b82f6",
        fibonacci: "#eab308",
        pattern: "#a855f7",
      },
    },
  },
  plugins: [],
};

export default config;

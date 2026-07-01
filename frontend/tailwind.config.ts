import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // AA-contrast palette against white/slate surfaces.
        brand: {
          50: "#eef6ff",
          500: "#1e6fd9",
          600: "#155cb5",
          700: "#114a93",
        },
      },
    },
  },
  plugins: [],
};

export default config;

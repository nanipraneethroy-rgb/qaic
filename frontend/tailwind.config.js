/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: "#0f2a4a", // navigation bar
        route: "#2563eb", // routes
        ok: "#16a34a", // battery / healthy
        warn: "#f97316", // warnings
        crit: "#dc2626", // critical
      },
    },
  },
  plugins: [],
};

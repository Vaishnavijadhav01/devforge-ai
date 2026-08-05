/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        base: {
          bg: "#0b0d12",
          panel: "#12151c",
          card: "#171a22",
          border: "#232733",
        },
        accent: {
          DEFAULT: "#6366f1",
          light: "#818cf8",
        },
      },
    },
  },
  plugins: [],
}

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: { 50: '#eef6ff', 100: '#d9eaff', 600: '#1d5fd1', 700: '#164aa6', 900: '#0f2a5c' },
      },
    },
  },
  plugins: [],
}

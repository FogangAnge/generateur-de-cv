/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Poppins', 'system-ui', 'sans-serif']
      },
      colors: {
        profolio: {
          // Dégradé principal inspiré du logo (bleu / turquoise)
          tealLight: '#51E3E0',
          teal: '#07B1CC',
          tealDark: '#007C9E',
          navy: '#032437',
          navyLight: '#0A3149',
          // Accents pour CTA / états
          green: '#3DD68C',
          greenDark: '#13A66B',
          orange: '#FF8A4C',
          purple: '#7C3AED'
        }
      },
      boxShadow: {
        soft: '0 18px 45px rgba(15, 23, 42, 0.25)'
      }
    }
  },
  plugins: []
};

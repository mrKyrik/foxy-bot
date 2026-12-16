import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import './bklit.css'
import App from './App.jsx'
import { LocaleProvider, useLocale } from './i18n/LocaleContext.jsx'

// Path dil oneki BrowserRouter basename'i olarak verilir: gecerli onekte
// (`/tr`, `/en/logs/settings`) router oneki ayirir, tum mevcut route'lar
// (lazy'ler ve nested /logs/* dahil) degismeden eslesir; Link/navigate
// hedefleri otomatik onekli uretilir. Oneksiz/gecersiz URL'de basename
// undefined -> bare davranis birebir korunur.
// useTransitions={false}: dil degisiminde pushState+popstate ile ayni batch'te
// gelen yeni location + yeni basename tutarli tek render'da islenir
// (aksi halde aradaki render onek uyumsuzlugundan fallback'e dusebilir).
// eslint-disable-next-line react-refresh/only-export-components -- entry noktasi; export yok, bilesen bilerek burada
function LocalizedRouter() {
  const { basename } = useLocale()
  return (
    <BrowserRouter basename={basename} useTransitions={false}>
      <App />
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <LocaleProvider>
      <LocalizedRouter />
    </LocaleProvider>
  </StrictMode>,
)

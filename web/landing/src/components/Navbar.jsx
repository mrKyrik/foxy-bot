import React from 'react'
import { motion } from 'framer-motion'
import { ArrowUpRight } from 'lucide-react'
import { useLocale } from '../i18n/LocaleContext.jsx'
import { SUPPORTED_LOCALES } from '../i18n/i18n.js'

const Navbar = ({ activeSection }) => {
  const { locale, t, setLocale } = useLocale()
  return (
    <nav className="navbar">
      <a href="#hero" className="nav-brand">Kumiho<small>{t('nav.brandSub')}</small></a>
      <div className="nav-links">
        <a href="#hero" className={`nav-item ${activeSection === 'hero' ? 'active-text' : ''}`}>
          {t('nav.home')}
          {activeSection === 'hero' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#features" className={`nav-item ${activeSection === 'features' ? 'active-text' : ''}`}>
          {t('nav.features')}
          {activeSection === 'features' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#commands" className={`nav-item ${activeSection === 'commands' ? 'active-text' : ''}`}>
          {t('nav.commands')}
          {activeSection === 'commands' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#faq" className={`nav-item ${activeSection === 'faq' ? 'active-text' : ''}`}>
          {t('nav.faq')}
          {activeSection === 'faq' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <div className="nav-divider"></div>
        <div className="lang-switch" role="group" aria-label={t('nav.language')}>
          {SUPPORTED_LOCALES.map((code) => (
            <button
              key={code}
              type="button"
              className={`lang-btn ${locale === code ? 'active' : ''}`}
              aria-pressed={locale === code}
              onClick={() => setLocale(code)}
            >
              {code.toUpperCase()}
            </button>
          ))}
        </div>
        <a href="https://docs-foxy.duckdns.org" className="nav-item">{t('nav.docs')}</a>
        <a href="https://admin-foxy.duckdns.org" className="nav-item login-btn">
          {t('nav.adminPanel')} <ArrowUpRight size={16} />
        </a>
      </div>
    </nav>
  )
}

export default Navbar

import React from 'react'
import { ArrowUpRight } from 'lucide-react'
import { useLocale } from '../i18n/LocaleContext.jsx'

const Footer = () => {
  const { t } = useLocale()
  return (
    <section id="footer" className="panel panel-light footer-panel">
      <div className="container footer-content">
        
        {/* CTA Area */}
        <div className="cta-area">
          <h2 className="section-title">{t('footer.title')}</h2>
          <p className="hero-desc" style={{ marginBottom: '2rem' }}>{t('footer.desc')}</p>
          <a href="https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands" className="btn btn-primary cta-btn" target="_blank" rel="noreferrer">
            {t('footer.addToServer')} <ArrowUpRight size={16} />
          </a>
          <p className="cta-note">{t('hero.ctaNote')}</p>
          <a href="https://admin-foxy.duckdns.org" className="link-action">{t('footer.loginPanel')} <ArrowUpRight size={16} /></a>
        </div>

        {/* Actual Footer Area */}
        <footer className="footer-bottom">
          <div className="footer-grid">
            <div className="footer-brand">
              <h3 className="footer-brand-name">Kumiho</h3>
              <p style={{ color: 'var(--ink-60)', fontSize: '0.92rem' }}>{t('footer.brandDesc')}</p>
            </div>
            
            <div className="footer-links">
              <h4>{t('footer.links')}</h4>
              <a href="#hero">{t('nav.home')}</a>
              <a href="#features">{t('nav.features')}</a>
              <a href="#commands">{t('nav.commands')}</a>
              <a href="https://admin-foxy.duckdns.org">{t('footer.loginPanel')}</a>
            </div>

            <div className="footer-links">
              <h4>{t('footer.support')}</h4>
              <a href="https://docs-foxy.duckdns.org">{t('footer.documentation')}</a>
            </div>
          </div>
          
          <div className="footer-copyright">
            {t('footer.copyright', { year: new Date().getFullYear() })}
          </div>
        </footer>
      </div>
    </section>
  )
}

export default Footer

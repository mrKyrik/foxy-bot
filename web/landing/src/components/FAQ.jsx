import React from 'react'
import { useLocale } from '../i18n/LocaleContext.jsx'

const FAQ = () => {
  const { t } = useLocale()
  const items = [1, 2, 3, 4].map((n) => ({ q: t(`faq.q${n}`), a: t(`faq.a${n}`) }))
  return (
    <section id="faq" className="panel panel-dark" style={{ minHeight: '100vh', paddingTop: '6rem' }}>
      <div className="container">
        <div style={{ marginBottom: '2.5rem' }}>
          <h2 className="section-title">{t('faq.title')}</h2>
          <p className="hero-desc">{t('faq.desc')}</p>
        </div>
        <div className="faq-list" style={{ maxWidth: '840px' }}>
          {items.map((item, i) => (
            <div key={i} className="faq-card">
              <span className="faq-index">0{i + 1}</span>
              <div>
                <h4 style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 500, letterSpacing: '0.02em', textTransform: 'uppercase', marginBottom: '0.4rem' }}>{item.q}</h4>
                <p style={{ color: 'var(--on-dark-72)' }}>{item.a}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default FAQ

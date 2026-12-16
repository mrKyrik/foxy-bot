import React, { useEffect, useRef } from 'react'
import { motion, useInView, animate } from 'framer-motion'
import { Trophy, ShieldCheck, Headphones, Activity, Ticket, Zap, Languages, Compass, KeyRound, Workflow } from 'lucide-react'
import { useLocale } from '../i18n/LocaleContext.jsx'

const EASE = [0.2, 0.8, 0.2, 1]

/* Counter — the Kumiho take on Watermelon's stats pattern: when scrolled into view,
   count from 0 to the target with a single easing; reduced-motion shows the final value instantly. */
const CountingNumber = ({ value, suffix = '' }) => {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true, amount: 0.6 })

  useEffect(() => {
    if (!inView || !ref.current) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      ref.current.textContent = value
      return
    }
    const controls = animate(0, value, {
      duration: 1,
      ease: EASE,
      onUpdate: (latest) => { if (ref.current) ref.current.textContent = Math.floor(latest) },
    })
    return () => controls.stop()
  }, [inView, value])

  return (
    <span className="stat-value">
      <span ref={ref}>0</span>{suffix}
    </span>
  )
}

const ICONS = [Trophy, ShieldCheck, Headphones, Activity, Ticket, Zap, Languages, Compass, KeyRound, Workflow]

const Features = () => {
  const { t } = useLocale()
  const STATS = [
    { value: 100, suffix: '+', label: t('stats.commands') },
    { value: 18, suffix: '', label: t('stats.panelPages') },
    { value: 5, suffix: '', label: t('stats.languages') },
  ]
  const features = ICONS.map((Icon, i) => ({
    icon: <Icon key={i} />,
    title: t(`features.item${i + 1}.title`),
    desc: t(`features.item${i + 1}.desc`),
  }))
  return (
    <section id="features" className="panel panel-dark">
      <div className="container features-content">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.2, 0.8, 0.2, 1] }}
          viewport={{ once: true, amount: 0.3 }}
        >
          <div className="hero-subtitle">{t('features.eyebrow')}</div>
          <h2 className="section-title">{t('features.title')}</h2>
          <p className="hero-desc">{t('features.desc')}</p>
        </motion.div>

        <div className="features-grid">
          {features.map((feature, idx) => (
            <motion.div 
              className="feature-card" 
              key={idx}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: Math.abs(idx - 2.5) * 0.07, ease: [0.2, 0.8, 0.2, 1] }}
              viewport={{ once: true, amount: 0.4 }}
            >
              <div className="feature-index">#{idx + 1}</div>
              <div className="feature-icon">{feature.icon}</div>
              <div>
                <h3 className="feature-title">{feature.title}</h3>
                <p className="feature-desc">{feature.desc}</p>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Stats strip — numbers from the codebase: 100+ command registrations, 18 dashboard pages, 5 supported languages */}
        <div className="features-stats">
          {STATS.map((stat) => (
            <div className="stat-cell" key={stat.label}>
              <CountingNumber value={stat.value} suffix={stat.suffix} />
              <span className="stat-label">{stat.label}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default Features

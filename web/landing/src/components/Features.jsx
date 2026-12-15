import React, { useEffect, useRef } from 'react'
import { motion, useInView, animate } from 'framer-motion'
import { Trophy, ShieldCheck, Headphones, Activity, Ticket, Zap, Languages, Compass, KeyRound, Workflow } from 'lucide-react'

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

const STATS = [
  { value: 100, suffix: '+', label: 'Commands' },
  { value: 18, suffix: '', label: 'Panel pages' },
  { value: 5, suffix: '', label: 'Languages' },
]

const Features = () => {
  return (
    <section id="features" className="panel panel-dark">
      <div className="container features-content">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.2, 0.8, 0.2, 1] }}
          viewport={{ once: true, amount: 0.3 }}
        >
          <div className="hero-subtitle">The real Kumiho difference</div>
          <h2 className="section-title">Smart, all in one place</h2>
          <p className="hero-desc">
            A single foundation that turns even the basic features into superpowers.
          </p>
        </motion.div>

        <div className="features-grid">
          {[
            { icon: <Trophy />, title: "Leveling & Economy", desc: "A detailed leveling system that motivates your members — rank cards also show voice time — and a fully customizable, wide-ranging economy foundation." },
            { icon: <ShieldCheck />, title: "Moderation & Forums", desc: "Rock-solid moderation tools and advanced forum systems tailored to your server and fully customizable." },
            { icon: <Headphones />, title: "Dynamic voice rooms", desc: "An automatic, seamless private voice room network where members create their own channels and manage them as the room owner." },
            { icon: <Activity />, title: "Timeline-based logs", desc: "A highly readable, detailed timeline-based log system you can follow live from the web panel." },
            { icon: <Ticket />, title: "Ticket & form system", desc: "Advanced application and request management with dynamic buttons and forum integration, so users can get support." },
            { icon: <Zap />, title: "Advanced entertainment", desc: "Keep your server always active with advanced entertainment systems, mini-games and reaction-based interactions." },
            { icon: <Languages />, title: "Five languages", desc: "English, Turkish, German, French and Spanish. Set a default language for the whole server, or let each member pick their own with /language." },
            { icon: <Compass />, title: "Interactive tour & help", desc: "New members get a button-driven tour (/tur) that walks through the commands category by category, with a try-it example on every stop — and /help is always one tap away." },
            { icon: <KeyRound />, title: "Security & admin tools", desc: "Granular per-command permissions, AutoMod rules, guided server setup and a full audit log — your admins control who can do what, from Discord or the web panel." },
            { icon: <Workflow />, title: "Automation flows with presets", desc: "Opt-in automation built from presets (burst alerts, welcome voice, level swaps and more), with AND/OR/NOT conditions, burst and content triggers, and bounded invoke steps. Off by default behind kill-switches: dry-run a rule first, then enable it from the panel." }
          ].map((feature, idx) => (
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

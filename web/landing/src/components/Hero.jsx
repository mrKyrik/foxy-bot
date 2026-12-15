import React, { useRef } from 'react'
import { motion, useScroll, useTransform } from 'framer-motion'
import { ArrowUpRight } from 'lucide-react'

const Hero = () => {
  const ease = [0.2, 0.8, 0.2, 1]
  const sectionRef = useRef(null)
  const { scrollYProgress } = useScroll({ target: sectionRef, offset: ['start start', 'end start'] })
  const logoY = useTransform(scrollYProgress, [0, 1], [0, 48])
  const textY = useTransform(scrollYProgress, [0, 1], [0, -24])
  return (
    <section id="hero" className="panel panel-light" ref={sectionRef}>
      <div className="container hero-content">

        {/* Left: editorial text */}
        <motion.div
          className="hero-right"
          style={{ y: textY }}
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease }}
          viewport={{ once: true, amount: 0.5 }}
        >
          <div className="hero-subtitle">Discord server bot</div>
          <h1 className="hero-title">
            {['The bot that', null, 'with your server'].map((line, i) => (
              <span className="hero-line" key={i}>
                <motion.span
                  className={line === null ? 'serif-accent' : undefined}
                  initial={{ y: '110%' }}
                  animate={{ y: '0%' }}
                  transition={{ duration: 0.65, delay: 0.15 + i * 0.12, ease }}
                >
                  {line === null ? 'grows' : line}
                </motion.span>
              </span>
            ))}
          </h1>
          <p className="hero-desc">
            Moderation, leveling, economy and tickets — every layer of server management in one bot, with a web panel you manage from your browser.
          </p>
          <div className="hero-actions">
            <a href="https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands" className="btn btn-primary" target="_blank" rel="noreferrer">
              Add to your server <ArrowUpRight size={16} />
            </a>
            <a href="#features" className="link-action">
              Explore features
            </a>
            <a href="https://admin-foxy.duckdns.org" className="link-action">
              Log in to panel <ArrowUpRight size={16} />
            </a>
          </div>
          <p className="cta-note">
            The invite asks Discord for Administrator permission (permissions=8), shown on Discord's consent screen — needed for setup, moderation and channel/role management.
          </p>
        </motion.div>

        {/* Right: square-framed logo */}
        <motion.div
          className="hero-left"
          style={{ y: logoY }}
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.12, ease }}
          viewport={{ once: true, amount: 0.5 }}
        >
          <div className="hero-frame"><img src="/foxy-bot-pp.webp" alt="Kumiho Logo" className="hero-image" /></div>
        </motion.div>

        {/* Scroll cue: promises the rest of the page below */}
        <a href="#features" className="scroll-cue" aria-label="Scroll to features">
          <span>Scroll to explore</span>
          <span className="scroll-cue-line" />
        </a>
      </div>
    </section>
  )
}

export default Hero

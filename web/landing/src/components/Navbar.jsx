import React from 'react'
import { motion } from 'framer-motion'
import { ArrowUpRight } from 'lucide-react'

const Navbar = ({ activeSection }) => {
  return (
    <nav className="navbar">
      <a href="#hero" className="nav-brand">Kumiho<small>Discord Bot</small></a>
      <div className="nav-links">
        <a href="#hero" className={`nav-item ${activeSection === 'hero' ? 'active-text' : ''}`}>
          Ana Sayfa
          {activeSection === 'hero' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#features" className={`nav-item ${activeSection === 'features' ? 'active-text' : ''}`}>
          Özellikler
          {activeSection === 'features' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#commands" className={`nav-item ${activeSection === 'commands' ? 'active-text' : ''}`}>
          Komutlar
          {activeSection === 'commands' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <a href="#faq" className={`nav-item ${activeSection === 'faq' ? 'active-text' : ''}`}>
          SSS
          {activeSection === 'faq' && <motion.div layoutId="underline" className="nav-underline" />}
        </a>
        <div className="nav-divider"></div>
        <a href="https://docs-foxy.duckdns.org" className="nav-item">Dokümanlar</a>
        <a href="https://admin-foxy.duckdns.org" className="nav-item login-btn">
          Admin Panel <ArrowUpRight size={16} />
        </a>
      </div>
    </nav>
  )
}

export default Navbar

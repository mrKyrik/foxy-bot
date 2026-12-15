import React from 'react'
import { ArrowUpRight } from 'lucide-react'

const Footer = () => {
  return (
    <section id="footer" className="panel panel-light footer-panel">
      <div className="container footer-content">
        
        {/* CTA Area */}
        <div className="cta-area">
          <h2 className="section-title">Get started now</h2>
          <p className="hero-desc" style={{ marginBottom: '2rem' }}>
            Everything you need to take your server to the next level is in Kumiho.
          </p>
          <a href="https://discord.com/oauth2/authorize?client_id=1514724443824328744&permissions=8&scope=bot%20applications.commands" className="btn btn-primary cta-btn" target="_blank" rel="noreferrer">
            Add Kumiho to your server <ArrowUpRight size={16} />
          </a>
          <p className="cta-note">
            The invite asks Discord for Administrator permission (permissions=8), shown on Discord's consent screen — needed for setup, moderation and channel/role management.
          </p>
          <a href="https://admin-foxy.duckdns.org" className="link-action">
            Log in to panel <ArrowUpRight size={16} />
          </a>
        </div>

        {/* Actual Footer Area */}
        <footer className="footer-bottom">
          <div className="footer-grid">
            <div className="footer-brand">
              <h3 className="footer-brand-name">Kumiho</h3>
              <p style={{ color: 'var(--ink-60)', fontSize: '0.92rem' }}>
                Advanced server management and entertainment bot for Discord servers.
              </p>
            </div>
            
            <div className="footer-links">
              <h4>Links</h4>
              <a href="#hero">Home</a>
              <a href="#features">Features</a>
              <a href="#commands">Commands</a>
              <a href="https://admin-foxy.duckdns.org">Log in to panel</a>
            </div>

            <div className="footer-links">
              <h4>Support</h4>
              <a href="https://docs-foxy.duckdns.org">Documentation</a>
            </div>
          </div>
          
          <div className="footer-copyright">
            &copy; {new Date().getFullYear()} Kumiho. All rights reserved.
          </div>
        </footer>
      </div>
    </section>
  )
}

export default Footer

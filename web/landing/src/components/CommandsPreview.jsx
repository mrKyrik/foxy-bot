import React from 'react'
import { motion } from 'framer-motion'
import { Settings, BarChart3, Terminal, Wallet, Gift } from 'lucide-react'
import TypedCommand from './TypedCommand'

const CommandsPreview = () => {
  return (
    <section id="commands" className="panel panel-light">
      <div className="container">
        <div className="commands-section-inner">
        <div style={{ marginBottom: '2rem' }}>
          <div className="hero-subtitle">Easy and powerful</div>
          <h2 className="section-title">Core commands</h2>
          <p className="hero-desc">Using Kumiho in your server is only a few clicks away.</p>
        </div>
        
        <div className="commands-showcase">
          {/* f.setup Command */}
          <motion.div 
            className="command-box"
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
            viewport={{ once: true, amount: 0.4 }}
          >
            <div className="command-header">
              <Settings size={24} className="command-icon" />
              <div className="command-title-area">
                <h3>Server setup</h3>
                <p>Get everything ready in seconds.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Connected</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="setup">
                  <BotIcon /> <span>Kumiho setup wizard started. Please mention your log channel...</span>
                </TypedCommand>
              </div>
            </div>
          </motion.div>

          {/* f.rank Command */}
          <motion.div 
            className="command-box"
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.08, ease: [0.2, 0.8, 0.2, 1] }}
            viewport={{ once: true, amount: 0.4 }}
          >
            <div className="command-header">
              <BarChart3 size={24} className="command-icon" style={{ color: 'var(--color-cyan)' }} />
              <div className="command-title-area">
                <h3>Leveling system</h3>
                <p>See where your members stand, instantly.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Connected</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="rank" responseClass="rank-response">
                  <div className="rank-card-mockup">
                    <div className="rank-avatar"></div>
                    <div className="rank-info">
                      <div className="rank-name">user_42</div>
                      <div className="rank-bar"><div className="rank-fill" style={{width: '75%'}}></div></div>
                      <div className="rank-level">Level 12 • Rank #3</div>
                    </div>
                  </div>
                </TypedCommand>
              </div>
            </div>
          </motion.div>
          {/* f.bal Command */}
          <motion.div 
            className="command-box"
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.16, ease: [0.2, 0.8, 0.2, 1] }}
            viewport={{ once: true, amount: 0.4 }}
          >
            <div className="command-header">
              <Wallet size={24} className="command-icon" style={{ color: 'var(--color-primary)' }} />
              <div className="command-title-area">
                <h3>Economy system</h3>
                <p>Balances, inventory and shop to bring your server to life.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Connected</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="bal">
                  <BotIcon /> <span><b>User#1234</b>'s wallet holds <b>1,500</b> coins.</span>
                </TypedCommand>
              </div>
            </div>
          </motion.div>

          {/* f.daily Command — fourth cell of the 2x2 grid */}
          <motion.div 
            className="command-box"
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.24, ease: [0.2, 0.8, 0.2, 1] }}
            viewport={{ once: true, amount: 0.4 }}
          >
            <div className="command-header">
              <Gift size={24} className="command-icon" style={{ color: 'var(--lime-ink)' }} />
              <div className="command-title-area">
                <h3>Daily reward</h3>
                <p>Come back every day, claim your reward and keep your streak.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Connected</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="daily">
                  <BotIcon /> <span>Daily reward added to your account: <b>2,500</b> coins. Streak: <b>4 days</b></span>
                </TypedCommand>
              </div>
            </div>
          </motion.div>
        </div>
        </div>
      </div>
    </section>
  )
}

const BotIcon = () => (
  <Terminal size={16} style={{ color: 'var(--color-cyan)', display: 'inline-block', marginRight: '8px' }} />
)

export default CommandsPreview

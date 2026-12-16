import React from 'react'
import { motion } from 'framer-motion'
import { Settings, BarChart3, Terminal, Wallet, Gift } from 'lucide-react'
import TypedCommand from './TypedCommand'
import { useLocale } from '../i18n/LocaleContext.jsx'

/* Locale strings may carry <b>...</b> around interpolated mock values; render those as bold nodes (no dangerouslySetInnerHTML). */
const BoldText = ({ text }) => (
  <>{text.split(/<b>(.*?)<\/b>/g).map((part, i) => (i % 2 ? <b key={i}>{part}</b> : part))}</>
)

const CommandsPreview = () => {
  const { t } = useLocale()
  return (
    <section id="commands" className="panel panel-light">
      <div className="container">
        <div className="commands-section-inner">
        <div style={{ marginBottom: '2rem' }}>
          <div className="hero-subtitle">{t('commands.eyebrow')}</div>
          <h2 className="section-title">{t('commands.title')}</h2>
          <p className="hero-desc">{t('commands.desc')}</p>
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
                <h3>{t('commands.setup.title')}</h3>
                                <p>{t('commands.setup.desc')}</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">{t('commands.connected')}</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="setup">
                  <BotIcon /> <span>{t('commands.setup.response')}</span>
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
                <h3>{t('commands.rank.title')}</h3>
                                <p>{t('commands.rank.desc')}</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">{t('commands.connected')}</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="rank" responseClass="rank-response">
                  <div className="rank-card-mockup">
                    <div className="rank-avatar"></div>
                    <div className="rank-info">
                      <div className="rank-name">user_42</div>
                      <div className="rank-bar"><div className="rank-fill" style={{width: '75%'}}></div></div>
                      <div className="rank-level">{t('commands.rank.level', { level: 12, rank: 3 })}</div>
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
                <h3>{t('commands.bal.title')}</h3>
                                <p>{t('commands.bal.desc')}</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">{t('commands.connected')}</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="bal">
                  <BotIcon /> <span><BoldText text={t('commands.bal.wallet', { amount: '1,500' })} /></span>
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
                <h3>{t('commands.daily.title')}</h3>
                                <p>{t('commands.daily.desc')}</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">{t('commands.connected')}</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="daily">
                  <BotIcon /> <span><BoldText text={t('commands.daily.reward', { amount: '2,500', days: 4 })} /></span>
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

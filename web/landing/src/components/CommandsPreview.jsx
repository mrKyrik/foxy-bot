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
          <div className="hero-subtitle">Kolay ve Güçlü</div>
          <h2 className="section-title">Temel Komutlarımız</h2>
          <p className="hero-desc">Kumiho'yu sunucunuzda kullanmak sadece birkaç tuş uzaklıkta.</p>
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
                <h3>Sunucu Kurulumu</h3>
                <p>Her şeyi saniyeler içinde hazırlayın.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Bağlı</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="setup">
                  <BotIcon /> <span>Kumiho kurulum sihirbazı başlatıldı. Lütfen log kanalını etiketleyin...</span>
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
                <h3>Seviye Sistemi</h3>
                <p>Üyelerinizin durumunu anında görüntüleyin.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Bağlı</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="rank" responseClass="rank-response">
                  <div className="rank-card-mockup">
                    <div className="rank-avatar"></div>
                    <div className="rank-info">
                      <div className="rank-name">kullanici_42</div>
                      <div className="rank-bar"><div className="rank-fill" style={{width: '75%'}}></div></div>
                      <div className="rank-level">Seviye 12 • Sıra #3</div>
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
                <h3>Ekonomi Sistemi</h3>
                <p>Bakiye, envanter ve mağaza ile sunucunuza can katın.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Bağlı</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="bal">
                  <BotIcon /> <span><b>User#1234</b> kullanıcısının cüzdanında <b>1.500</b> coin bulunuyor.</span>
                </TypedCommand>
              </div>
            </div>
          </motion.div>

          {/* f.daily Command — 2x2 ızgaranın dördüncü hücresi */}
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
                <h3>Günlük Ödül</h3>
                <p>Her gün gel, ödülünü al ve serini bozma.</p>
              </div>
            </div>
            <div className="terminal-window">
              <div className="terminal-header">
                <span className="dot dot-red"></span>
                <span className="dot dot-yellow"></span>
                <span className="dot dot-green"></span>
                <span>Discord</span><span className="term-status">Bağlı</span>
              </div>
              <div className="terminal-body">
                <TypedCommand command="daily">
                  <BotIcon /> <span>Günlük ödülün hesabına eklendi: <b>2.500</b> coin. Seri: <b>4 gün</b></span>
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

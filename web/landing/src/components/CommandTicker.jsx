import React from 'react'
import { useLocale } from '../i18n/LocaleContext.jsx'

/* Command strip — the Kumiho take on the Watermelon marquee pattern:
   navy background, mono commands, lime square separators. Pauses on hover,
   animation turns off under reduced-motion (CSS). */
const COMMANDS = ['f.setup', 'f.rank', 'f.bal', 'f.daily', 'f.work', 'f.shop', 'f.softban', 'f.slowmode', 'f.leaderboard', 'f.flow']

const CommandTicker = () => {
  const { t } = useLocale()
  const strip = [...COMMANDS, ...COMMANDS]
  return (
    <div className="ticker" aria-label={t('ticker.aria')}>
      <div className="ticker-track">
        {strip.map((cmd, i) => (
          <span className="ticker-item" key={i} aria-hidden={i >= COMMANDS.length}>
            <span className="ticker-prefix">f.</span>{cmd.slice(2)}
            <span className="ticker-square" />
          </span>
        ))}
      </div>
    </div>
  )
}

export default CommandTicker

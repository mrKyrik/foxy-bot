import React from 'react'

/* Komut şeridi — Watermelon marquee deseninin Kumiho hali:
   navy zemin, mono komutlar, lime kare ayraçlar. Hover'da durur,
   reduced-motion altında animasyon kapanır (CSS). */
const COMMANDS = ['f.setup', 'f.rank', 'f.bal', 'f.daily', 'f.work', 'f.shop', 'f.softban', 'f.slowmode', 'f.leaderboard', 'f.moderation']

const CommandTicker = () => {
  const strip = [...COMMANDS, ...COMMANDS]
  return (
    <div className="ticker" aria-label="Kumiho komutlarından bazıları">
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

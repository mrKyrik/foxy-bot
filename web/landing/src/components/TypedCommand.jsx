import React, { useEffect, useRef, useState } from 'react'
import { motion, useInView } from 'framer-motion'

/* Typed command — a light take on the Anime.js timeline principle (type the
   command first, then the reply arrives). Types once when scrolled into view;
   under reduced-motion the full text appears instantly. */
const TypedCommand = ({ command, responseClass, children }) => {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true, amount: 0.6 })
  const [count, setCount] = useState(0)
  const full = `f.${command}`
  const complete = count >= full.length

  useEffect(() => {
    if (!inView) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setCount(full.length)
      return
    }
    let i = 0
    const id = setInterval(() => {
      i += 1
      setCount(i)
      if (i >= full.length) clearInterval(id)
    }, 55)
    return () => clearInterval(id)
  }, [inView, full.length])

  return (
    <>
      <p className="typing-text" ref={ref}>
        <span className="prefix">{full.slice(0, Math.min(count, 2))}</span>
        {full.slice(2, count)}
        <span className="caret" aria-hidden="true" />
      </p>
      {complete && children && (
        <motion.div
          className={`terminal-response${responseClass ? ` ${responseClass}` : ''}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}
        >
          {children}
        </motion.div>
      )}
    </>
  )
}

export default TypedCommand

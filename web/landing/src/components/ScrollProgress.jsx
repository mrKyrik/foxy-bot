import { motion, useScroll, useSpring } from 'framer-motion'

/* Sayfa kaydırma ilerlemesi — Watermelon'un scroll-linked deseninin
   Hermes yorumudur: 2px lime çizgi, transform-only, overshoot yok. */
const ScrollProgress = () => {
  const { scrollYProgress } = useScroll()
  const scaleX = useSpring(scrollYProgress, { stiffness: 120, damping: 30, mass: 0.4 })

  return <motion.div className="scroll-progress" style={{ scaleX }} aria-hidden="true" />
}

export default ScrollProgress

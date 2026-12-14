import { motion, useScroll, useSpring } from 'framer-motion'

/* Page scroll progress — the Hermes take on Watermelon's scroll-linked pattern:
   a 2px lime line, transform-only, no overshoot. */
const ScrollProgress = () => {
  const { scrollYProgress } = useScroll()
  const scaleX = useSpring(scrollYProgress, { stiffness: 120, damping: 30, mass: 0.4 })

  return <motion.div className="scroll-progress" style={{ scaleX }} aria-hidden="true" />
}

export default ScrollProgress

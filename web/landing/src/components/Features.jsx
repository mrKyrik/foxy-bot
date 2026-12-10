import React, { useEffect, useRef } from 'react'
import { motion, useInView, animate } from 'framer-motion'
import { Trophy, ShieldCheck, Headphones, Activity, Ticket, Zap } from 'lucide-react'

const EASE = [0.2, 0.8, 0.2, 1]

/* Sayaç — Watermelon'un stats deseninin Kumiho hali: görünüme girince
   0'dan hedefe, tek easing; reduced-motion'da anında son değer. */
const CountingNumber = ({ value, suffix = '' }) => {
  const ref = useRef(null)
  const inView = useInView(ref, { once: true, amount: 0.6 })

  useEffect(() => {
    if (!inView || !ref.current) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      ref.current.textContent = value
      return
    }
    const controls = animate(0, value, {
      duration: 1,
      ease: EASE,
      onUpdate: (latest) => { if (ref.current) ref.current.textContent = Math.floor(latest) },
    })
    return () => controls.stop()
  }, [inView, value])

  return (
    <span className="stat-value">
      <span ref={ref}>0</span>{suffix}
    </span>
  )
}

const STATS = [
  { value: 100, suffix: '+', label: 'Komut' },
  { value: 18, suffix: '', label: 'Panel Sayfası' },
  { value: 6, suffix: '', label: 'Öne Çıkan Sistem' },
]

const Features = () => {
  return (
    <section id="features" className="panel panel-dark">
      <div className="container features-content">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.2, 0.8, 0.2, 1] }}
          viewport={{ once: true, amount: 0.3 }}
        >
          <div className="hero-subtitle">Gerçek Kumiho Farkı</div>
          <h2 className="section-title">Akıllıca, hepsi bir arada</h2>
          <p className="hero-desc">
            Temel özellikleri bile süper güçlere kavuşturan eşsiz bir altyapı.
          </p>
        </motion.div>

        <div className="features-grid">
          {[
            { icon: <Trophy />, title: "Seviye & Ekonomi", desc: "Üyelerinizi motive eden detaylı seviye sistemi ve tamamen özelleştirilebilir geniş kapsamlı ekonomi altyapısı." },
            { icon: <ShieldCheck />, title: "Moderasyon & Forum", desc: "Sarsılmaz moderasyon araçları ve sunucunuza özel, tamamen kişiselleştirilebilen gelişmiş forum sistemleri." },
            { icon: <Headphones />, title: "Dinamik Ses Odaları", desc: "Kullanıcıların kendi ses kanallarını oluşturup tam yetkiyle yönetebildiği otomatik ve sorunsuz ses odası ağı." },
            { icon: <Activity />, title: "Timeline Tabanlı Loglar", desc: "Web panel üzerinden anlık izlenebilen, dünyanın en okunaklı ve detaylı 'zaman çizelgesi' (Timeline) tabanlı log sistemi." },
            { icon: <Ticket />, title: "Ticket & Form Sistemi", desc: "Kullanıcıların destek alabileceği, dinamik butonlu ve forum entegreli gelişmiş başvuru ve talep yönetimi." },
            { icon: <Zap />, title: "Gelişmiş Eğlence", desc: "Gelişmiş eğlence sistemleri, mini oyunlar ve reaksiyon tabanlı etkileşimlerle sunucunuzu daima aktif tutun." }
          ].map((feature, idx) => (
            <motion.div 
              className="feature-card" 
              key={idx}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: Math.abs(idx - 2.5) * 0.07, ease: [0.2, 0.8, 0.2, 1] }}
              viewport={{ once: true, amount: 0.4 }}
            >
              <div className="feature-index">#{idx + 1}</div>
              <div className="feature-icon">{feature.icon}</div>
              <div>
                <h3 className="feature-title">{feature.title}</h3>
                <p className="feature-desc">{feature.desc}</p>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Sayaç şeridi — sayılar kod tabanından: 116 komut dekoratörü, 18 panel sayfası, 6 öne çıkan sistem */}
        <div className="features-stats">
          {STATS.map((stat) => (
            <div className="stat-cell" key={stat.label}>
              <CountingNumber value={stat.value} suffix={stat.suffix} />
              <span className="stat-label">{stat.label}</span>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default Features

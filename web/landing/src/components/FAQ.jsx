import React from 'react'

const FAQ = () => {
  return (
    <section id="faq" className="panel panel-dark" style={{ minHeight: '100vh', paddingTop: '6rem' }}>
      <div className="container">
        <div style={{ marginBottom: '2.5rem' }}>
          <h2 className="section-title">Sıkça Sorulan Sorular</h2>
          <p className="hero-desc">Aklınıza takılan soruların yanıtları</p>
        </div>
        <div className="faq-list" style={{ maxWidth: '840px' }}>
          {[
            { q: "Kumiho tamamen ücretsiz mi?", a: "Temel sunucu yönetim özelliklerinin tamamı ücretsizdir. Özel AI limitleri ve ileri düzey log tutma süreleri için premium seçeneklerimiz bulunmaktadır." },
            { q: "Verilerim güvende mi?", a: "Tüm loglarınız ve sunucu ayarlarınız uçtan uca şifrelenmiş veritabanlarımızda güvenle saklanır ve kimseyle paylaşılmaz." },
            { q: "Kurulumu ne kadar sürüyor?", a: "Sadece tek bir tıklamayla sunucunuza ekleyip saniyeler içinde web panelinden yönetmeye başlayabilirsiniz." },
          ].map((item, i) => (
            <div key={i} className="faq-card">
              <span className="faq-index">0{i + 1}</span>
              <div>
                <h4 style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 500, letterSpacing: '0.02em', textTransform: 'uppercase', marginBottom: '0.4rem' }}>{item.q}</h4>
                <p style={{ color: 'var(--on-dark-72)' }}>{item.a}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

export default FAQ

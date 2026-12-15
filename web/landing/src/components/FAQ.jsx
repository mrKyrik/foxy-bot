import React from 'react'

const FAQ = () => {
  return (
    <section id="faq" className="panel panel-dark" style={{ minHeight: '100vh', paddingTop: '6rem' }}>
      <div className="container">
        <div style={{ marginBottom: '2.5rem' }}>
          <h2 className="section-title">Frequently asked questions</h2>
          <p className="hero-desc">Answers to the questions we hear most</p>
        </div>
        <div className="faq-list" style={{ maxWidth: '840px' }}>
          {[
            { q: "Is Kumiho free to use?", a: "Adding Kumiho to a server is free: the invite button opens Discord's own add-to-server flow, and there is no paywall in the bot or the web panel." },
            { q: "Which languages does Kumiho speak?", a: "English, Turkish, German, French and Spanish. You can set a default language for the whole server, and each member can also pick their own language for the answers they see." },
            { q: "Is my data safe?", a: "Your server settings and server logs are kept in the bot's database so features keep working between restarts, and web-panel session tokens are encrypted at rest." },
            { q: "How long does setup take?", a: "Add Kumiho with the invite button, then run the guided server setup and pick your log channels. Everything else can be tuned afterwards from the web panel." },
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

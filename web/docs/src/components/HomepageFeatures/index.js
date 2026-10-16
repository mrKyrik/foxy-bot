import clsx from 'clsx';
import Heading from '@theme/Heading';
import styles from './styles.module.css';

const FeatureList = [
  {
    title: 'Oracle Autonomous Cloud DB',
    icon: '🗄️',
    description: (
      <>
        C-kütüphanesine bağımlı olmayan Python <code>oracledb Thin Mode</code> ve
        asenkron bağlantı havuzu (connection pool) ile mikro-saniyelik yanıt performansı.
      </>
    ),
  },
  {
    title: 'Gelişmiş Web Dashboard',
    icon: '🌐',
    description: (
      <>
        Discord OAuth2 entegrasyonu, 10 farklı denetim ve log sayfası,
        canlı istatistik grafikleri ve tarayıcı üzerinden rol/kanal izin matrisi.
      </>
    ),
  },
  {
    title: 'Zengin Ekonomi & Seviye Sistemi',
    icon: '🪙',
    description: (
      <>
        Çiftçilik (tarım), balıkçılık, madencilik, kumarhane mini oyunları,
        evlilik sistemi, sesli ve yazılı XP sıralamaları ve dinamik rank kartları.
      </>
    ),
  },
  {
    title: 'Oto-Moderasyon & Gelişmiş Yönetim',
    icon: '🛡️',
    description: (
      <>
        Kayar zaman pencereli antispam, antilink, antizalgo, küfür filtresi,
        özel geçici ses odaları, modal destek biletleri ve dinamik form motoru.
      </>
    ),
  },
];

function Feature({icon, title, description}) {
  return (
    <div className={clsx('col col--3')}>
      <div className="text--center" style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>
        <span>{icon}</span>
      </div>
      <div className="text--center padding-horiz--md">
        <Heading as="h3">{title}</Heading>
        <p>{description}</p>
      </div>
    </div>
  );
}

export default function HomepageFeatures() {
  return (
    <section className={styles.features}>
      <div className="container">
        <div className="row">
          {FeatureList.map((props, idx) => (
            <Feature key={idx} {...props} />
          ))}
        </div>
      </div>
    </section>
  );
}

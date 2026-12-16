import React, { useState, useEffect, lazy, Suspense } from 'react'
import Navbar from './components/Navbar'
import ScrollProgress from './components/ScrollProgress'
import CommandTicker from './components/CommandTicker'
import Hero from './components/Hero'
import { LocaleProvider } from './i18n/LocaleContext.jsx'
import './App.css'

// Below-fold panels: route/code-split with React.lazy (same pattern as
// web/dashboard/src/App.jsx) so they stay out of the initial chunk.
// Hero + nav + ticker stay eager — they are the first paint.
const Features = lazy(() => import('./components/Features'))
const CommandsPreview = lazy(() => import('./components/CommandsPreview'))
const FAQ = lazy(() => import('./components/FAQ'))
const Footer = lazy(() => import('./components/Footer'))

const suspended = (element) => (
  <Suspense fallback={null}>{element}</Suspense>
)

function App() {
  const [activeSection, setActiveSection] = useState('hero');

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setActiveSection(entry.target.id);
          }
        });
      },
      { threshold: 0.5 }
    );

    const sections = document.querySelectorAll('section');
    sections.forEach((section) => observer.observe(section));

    // Lazy panels mount after this effect runs; observe sections as
    // they are added so nav highlighting still tracks them.
    const mutationObserver = new MutationObserver((mutations) => {
      mutations.forEach((mutation) => {
        mutation.addedNodes.forEach((node) => {
          if (node.nodeType !== 1) return;
          if (node.tagName === 'SECTION') {
            observer.observe(node);
          } else if (node.querySelectorAll) {
            node.querySelectorAll('section').forEach((s) => observer.observe(s));
          }
        });
      });
    });
    mutationObserver.observe(document.body, { childList: true, subtree: true });

    return () => {
      observer.disconnect();
      mutationObserver.disconnect();
    };
  }, []);

  return (
    <LocaleProvider>
    <div className="app-container">
      <ScrollProgress />
      <Navbar activeSection={activeSection} />
      
      {/* PANEL 1: Hero */}
      <Hero />

      {/* Command strip — the scrolling discovery cue */}
      <CommandTicker />

      {/* PANEL 2: Features */}
      {suspended(<Features />)}

      {/* PANEL 3: Commands */}
      {suspended(<CommandsPreview />)}

      {/* PANEL 4: FAQ */}
      {suspended(<FAQ />)}

      {/* PANEL 5: Footer & CTA */}
      {suspended(<Footer />)}

    </div>
    </LocaleProvider>
  )
}

export default App

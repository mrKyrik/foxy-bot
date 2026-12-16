import { createContext, useContext, useEffect, useMemo, useSyncExternalStore } from 'react';
import { getLocale, getLocaleSnapshot, setLocale, setLocaleFromPath, subscribe, t } from './i18n.js';

// Mirrors web/dashboard/src/i18n/LocaleContext.jsx (context + hook in one file).
// eslint-disable-next-line react-refresh/only-export-components -- context + hook intentionally in one file (dashboard pattern)
export const LocaleContext = createContext(null);

export function LocaleProvider({ children }) {
  useSyncExternalStore(subscribe, getLocaleSnapshot, getLocaleSnapshot);
  const locale = getLocale();

  // Back/forward across locale paths must re-render in the URL's language.
  useEffect(() => {
    const onPopState = () => setLocaleFromPath(window.location.pathname);
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const value = useMemo(
    () => ({ locale, t, setLocale: (code) => setLocale(code, { pushHistory: true }) }),
    [locale],
  );
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components -- context + hook intentionally in one file (dashboard pattern)
export function useLocale() {
  const ctx = useContext(LocaleContext);
  if (!ctx) throw new Error('useLocale must be used within LocaleProvider');
  return ctx;
}

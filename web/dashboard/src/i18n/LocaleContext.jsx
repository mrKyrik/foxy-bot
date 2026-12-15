import { createContext, useContext, useMemo, useSyncExternalStore } from 'react';
import { getLocale, getLocaleSnapshot, setLocale, resetLocale, subscribe, t } from './i18n.js';

// eslint-disable-next-line react-refresh/only-export-components -- context + hook bilerek ayni dosyada (GuildContext deseni)
export const LocaleContext = createContext(null);

/**
 * Dil provider'i main.jsx seviyesinde, BrowserRouter icinde ve HER IKI auth dalinin
 * ustunde durmali (plan §3.4 tuzagi): GuildProvider'in icine konursa Login/Banner/
 * Callback dilsiz kalir.
 */
export function LocaleProvider({ children }) {
  // Snapshot locale + dict surumudur: async locale yuklemesi bitince locale
  // string'i ayni kalsa da surum degisir ve mevcut mekanizmayla rerender olur.
  const snapshot = useSyncExternalStore(subscribe, getLocaleSnapshot, getLocaleSnapshot);
  const locale = getLocale();
  const value = useMemo(
    () => ({ locale, setLocale, resetLocale, t }),
    [locale, snapshot],
  );
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components -- hook context ile ayni dosyada (GuildContext deseni)
export function useLocale() {
  const ctx = useContext(LocaleContext);
  if (!ctx) throw new Error('useLocale must be used within LocaleProvider');
  return ctx;
}

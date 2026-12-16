import { createContext, useContext, useEffect, useMemo, useState, useSyncExternalStore } from 'react';
import { getLocale, getLocaleFromPath, getLocaleSnapshot, setLocale, resetLocale, subscribe, t } from './i18n.js';

// eslint-disable-next-line react-refresh/only-export-components -- context + hook bilerek ayni dosyada (GuildContext deseni)
export const LocaleContext = createContext(null);

/**
 * Dil provider'i HER IKI auth dalinin ustunde durmali (plan §3.4 tuzagi):
 * GuildProvider'in icine konursa Login/Banner/Callback dilsiz kalir.
 * Path-oneki basename'i de buradan beslenir: provider artik BrowserRouter'in
 * DISINDA durur (main.jsx), cunku basename router'a prop olarak verilir.
 * Provider router hook'u kullanmaz; bu yuzden yer degisimi davranisi bozmaz.
 */
export function LocaleProvider({ children }) {
  // Snapshot locale + dict surumudur: async locale yuklemesi bitince locale
  // string'i ayni kalsa da surum degisir ve mevcut mekanizmayla rerender olur.
  const snapshot = useSyncExternalStore(subscribe, getLocaleSnapshot, getLocaleSnapshot);
  const locale = getLocale();

  // URL'deki dil oneki (varsa). Bare/gecersiz onekte null -> basename undefined,
  // router bugun oldugu gibi calisir. In-app setLocale() i18n.js'de pushState +
  // popstate dispatch ettigi icin bu state asagidaki listener ile senkron olur;
  // geri/ileri (back/forward) girislerinde de ayni listener dili+basename'i cevirir.
  const [pathLocale, setPathLocale] = useState(() => getLocaleFromPath(globalThis.location?.pathname));

  useEffect(() => {
    const onPopState = () => {
      const fromPath = getLocaleFromPath(globalThis.location?.pathname);
      setPathLocale(fromPath);
      if (fromPath && fromPath !== getLocale()) setLocale(fromPath);
    };
    globalThis.addEventListener?.('popstate', onPopState);
    return () => globalThis.removeEventListener?.('popstate', onPopState);
  }, []);

  // <html lang> senkronu (P26): hicbir sey document dilini guncellemiyordu;
  // yardimci teknolojiler + arama motorlari her path-locale render'inda
  // statik sablon dilini (index.html lang="tr") goruyordu. Aktif dil mount'ta
  // ve her degisimde tek effect ile yazilir; path-oneki boot'u index.html'deki
  // inline script ilk boyamadan once kapsar, stored/navigator zinciri buradan.
  useEffect(() => {
    if (globalThis.document?.documentElement) {
      globalThis.document.documentElement.lang = locale;
    }
  }, [locale]);

  const basename = pathLocale ? `/${pathLocale}` : undefined;
  const value = useMemo(
    () => ({ locale, setLocale, resetLocale, t, pathLocale, basename }),
    [locale, snapshot, pathLocale, basename],
  );
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components -- hook context ile ayni dosyada (GuildContext deseni)
export function useLocale() {
  const ctx = useContext(LocaleContext);
  if (!ctx) throw new Error('useLocale must be used within LocaleProvider');
  return ctx;
}

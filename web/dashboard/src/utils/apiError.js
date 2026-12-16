// Paylaşılan API hata mesajı deseni.
//
// FastAPI endpoint'leri genelde {error} döner; HTTPException (401/403/404/422)
// ise {detail} döner. İkisini de oku — ANCAK yalnızca string mesajı göster:
// non-string detail (422 validasyon listesi, nesne vb.) ham haliyle render
// edilirse "[object Object]" görünür ve iç detay sızar; o yüzden fallback'e
// (jenerik mesaj) düşülür. Axios hata mesajı (err.message: "Network Error",
// "Request failed with status code 401") da ham gösterilmez.

import { t } from '../i18n/i18n.js';

export const getGenericApiError = () => t('common.generic_error');

// data: API yanıt gövdesi ({error} | {detail} | ...). fallback verilmezse
// jenerik mesaj; açıkça null verilirse mesaj yoksa null döner.
export const getApiError = (data, fallback) => {
  const msg = data?.error ?? data?.detail;
  if (typeof msg === 'string' && msg.trim()) return msg;
  return fallback !== undefined ? fallback : getGenericApiError();
};

// err: yakalanan axios hatası. Yanıttaki string mesajı kullanır; yoksa
// (ağ hatası, non-string detail vb.) fallback'i döner — err.message ham
// olarak asla kullanıcıya gösterilmez.
export const getRequestError = (err, fallback) => {
  if (err?.response?.status === 403) return t('common.error_forbidden');
  const msg = getApiError(err?.response?.data, null);
  return msg ?? (fallback !== undefined ? fallback : getGenericApiError());
};

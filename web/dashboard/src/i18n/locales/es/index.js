// Lazy locale giris noktasi: i18n.js bu modulu yalniz dynamic import eder;
// initial chunk'a girmez, dil secilince ayri chunk olarak yuklenir.
export { default as common } from './common.js';
export { default as settings } from './settings.js';
export { default as flows } from './flows.js';
export { default as overview } from './overview.js';
export { default as logs } from './logs.js';
export { default as pages } from './pages.js';

export const THEME_KEY = "pf-theme";

/** Inline script for <head>: resolves the saved theme (or the OS setting) before first paint, and skips the intro preloader if it already played this session. */
export const THEME_SCRIPT = `(function(){try{var p=localStorage.getItem('${THEME_KEY}')||'light';var d=p==='dark'||(p==='system'&&matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.setAttribute('data-theme',d?'dark':'light');if(sessionStorage.getItem('pf-preloaded'))document.documentElement.setAttribute('data-preloaded','');}catch(e){document.documentElement.setAttribute('data-theme','light');}})();`;


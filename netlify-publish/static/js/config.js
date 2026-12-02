/*
 * Central frontend configuration.
 *
 * The public site can be served from Netlify (static files) while Django runs
 * on Render (CMS, JSON API, contact processing, CV download, media). Every
 * backend URL the frontend calls is built from apiBase below. Change it here
 * only. It is a public URL, never put secrets or database details in this file.
 */
window.PORTFOLIO_CONFIG = Object.freeze({
  apiBase: 'https://faith-akiror-portfolio.onrender.com',
});

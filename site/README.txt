The Sunday Ledger site. Plain files, no build step.

Put it online: drag this whole folder onto app.netlify.com/drop, or onto your site's Deploys page.

Weekly update (in the model folder, the one with export_site.py):
  python build_features.py --refresh
  python build_extras.py --refresh
  python export_site.py
That rewrites site/data/. Then drag the site folder onto Netlify again.

Pages: index.html (rankings), customize.html, gut.html, blind.html.
Shared code: common.js, rankgame.js, style.css.

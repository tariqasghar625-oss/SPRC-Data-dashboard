# SPRC Data — Social Policy Resource Centre

Pakistan macroeconomic, trade, banking, and fiscal time-series data portal with automated daily updates via GitHub Actions.

## Automated Daily Updates
`.github/workflows/update-and-deploy.yml` runs `auto_update_all.py` automatically every day at **6:30 PM PKT (13:30 UTC)** and deploys the updated site to GitHub Pages. You can also trigger a manual refresh anytime under **Actions → Update SPRC Data & Deploy to GitHub Pages → Run workflow**.

## Adding New Official Data Points
Edit `sprc_manual_updates.csv` (even directly in GitHub's web editor) and commit the change. The workflow will automatically rebuild the portal and republish within ~1 minute.

## Connecting Custom Subdomain (`data.sprc.org.pk`)
1. In your domain DNS (where `sprc.org.pk` is hosted), add a **CNAME** record:
   - Host: `data`
   - Points to: `<your-github-username>.github.io`
2. In GitHub: **Settings → Pages → Custom domain** → enter `data.sprc.org.pk` and enable **Enforce HTTPS**.

## Embedding Inside WordPress (`sprc.org.pk`)
Paste into an Elementor **HTML** widget on any page:
```html
<iframe src="https://data.sprc.org.pk/" style="width:100%;height:1100px;border:0;" loading="lazy"></iframe>
```

# Putting The Sunday Ledger online with automatic updates

About 15 minutes, once. After that the site updates itself every Tuesday and Thursday morning.

## 1. Make the GitHub repository
1. Sign up at github.com (free).
2. Click **+** in the top right, then **New repository**. Name it `sunday-ledger`. Public or private both work. Click **Create repository**.
3. On the new repository's page, click **uploading an existing file**. Unzip `sunday-ledger.zip` on a computer and drag everything inside it onto that page. Click **Commit changes**.
4. Check that the `.github` folder made it. Macs hide folders that start with a dot, so it often gets left out. If you don't see `.github` in the file list:
   - Click **Add file**, then **Create new file**.
   - In the name box, type `.github/workflows/update.yml` (the slashes make the folders).
   - Open `update.yml` from the zip in a text editor, copy all of it, paste it in, and click **Commit changes**.
   - Do the same for `.gitignore` if it's missing.

## 2. Run the first update
1. Click the **Actions** tab. If GitHub asks, click the green button to turn workflows on.
2. Click **Weekly update** on the left, then **Run workflow**.
3. The first run takes about 5 minutes because it downloads every season since 2006. Later runs reuse that download and take about 2.
4. A green check means it worked. A red X: click it, then the step that failed, and send me a screenshot.
   - If it fails at "Save and publish" with a permission error: **Settings**, then **Actions**, then **General**, scroll to **Workflow permissions**, pick **Read and write permissions**, save, and run it again.

## 3. Connect Netlify
1. In Netlify, open your site, then **Site configuration**, then **Build & deploy**, then **Link repository** (or **Add new site**, then **Import an existing project**, for a fresh one).
2. Pick GitHub, allow access, and choose `sunday-ledger`.
3. Leave the build command empty. The publish directory is `site` (the `netlify.toml` file sets this, so it should fill in by itself).
4. Deploy. From now on, every time the update pushes new data, Netlify republishes the site within a minute or two.

## 4. Optional: count visitors
1. Make a free account at goatcounter.com. Pick a code, like `sundayledger`.
2. In the repository, open `site/common.js`, click the pencil icon, and put your code between the quotes on the line `const GOATCOUNTER = "";`. Commit.

## When things change
- **Schedule:** Tuesdays at 7 a.m. and Thursdays at 8 a.m. Arizona time. Change the times in `.github/workflows/update.yml` (they're written in UTC, 7 hours ahead of Arizona).
- **Run it now:** Actions tab, **Weekly update**, **Run workflow**.
- **New season:** nothing to do. The scripts pick up a new season once its first games are played.
- **Changing the model:** run `python export_site.py --all` on your computer afterward to rebuild every past season, then upload `site/data`.

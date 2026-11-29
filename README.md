# Hormuz Daily Brief — GitHub Pages edition

This package contains the published site's visual design and a GitHub Actions updater that refreshes the brief every day at 4:00 a.m. America/Detroit time. It researches current information with the OpenAI Responses API web search tool, writes a dated `site-data.json`, and commits it to the default branch so GitHub Pages republishes the page.

## One-time setup

1. Create a GitHub repository and upload the contents of this folder to the repository root. Keep the `.github/workflows/update-hormuz.yml` path intact.
2. In **Settings → Pages**, set **Deploy from a branch**, choose your default branch and `/(root)`, then save.
3. Create an API key in the OpenAI API platform. API usage is billed separately from a ChatGPT subscription.
4. In **Settings → Secrets and variables → Actions**, create a repository secret named `OPENAI_API_KEY` and paste the API key as its value. Do not put the key in a file or commit it.
5. Open the repository's **Actions** tab and run **Update Hormuz Daily Brief** once with **Run workflow**. This confirms the secret and lets the first refreshed edition publish. Future runs are scheduled automatically.

The schedule uses GitHub Actions' `America/Detroit` time-zone support, so it follows Eastern daylight-saving changes. Scheduled jobs can start a little later during GitHub load.

## What's included

- `index.html`, `app.js`, `style.css`, and `gulf.svg`: the site and its original visual treatment.
- `site-data.json`: the November 29, 2026 edition shown until the first successful update.
- `.github/workflows/update-hormuz.yml`: the daily and manual workflow.
- `update_hormuz.py`: the research, structured-output, and safe file-update script. It uses only Python's standard library.

The updater instructs the model to prefer primary sources, cite links, distinguish confirmed facts from unknowns, and never infer a DEFCON level. Review published information as you would any automatically generated news summary; model research can still be incomplete or wrong. If the API request fails, the workflow stops and leaves the existing edition in place.

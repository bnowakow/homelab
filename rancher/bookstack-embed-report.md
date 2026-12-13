# Codex on Rancher — embed the server guide in BookStack

Run from the homelab checkout on the Rancher server. Execute the following task and verify the result. The goal is to insert the Polish server resale guide as editable content under **Serwerownia** on the existing **30 dzień** page. Preserve the existing NAS notes, lists and all other sections. Keep the report private.

## Check the inputs

1. Read the applicable repository instructions and inspect `rancher/fleet/apps/bookstack/fleet.yaml` and `values.yaml`. The expected namespace is `apps-bookstack`. Confirm the configured HTTPS origin against `APP_URL` before using credentials. The Helm chart version differs from the application version. Use the running instance's `/api/docs` for its API contract.
2. Run `umask 077`. Use `nas/invoices/serwerownia-bookstack.txt` as UTF-8 HTML. It contains an HTML fragment despite its extension. If only `nas/invoices/sprzedaz-serwerow.html` exists, extract its body and nest the headings under Serwerownia. Both files are private and Git-ignored. If missing, ask for a secure copy from the Mac. Never fetch the invoice PDFs as a substitute.
3. Use an existing authorized BookStack API token from the environment or a private `nas/invoices/bookstack.env` with keys `BOOKSTACK_TOKEN_ID` and `BOOKSTACK_TOKEN_SECRET`. Parse the file as data. Keep credentials out of prompts, command arguments, output, logs, Git and backups. If absent, ask the owner to provision a token under My Account → API Tokens for an account with API access and permission to view and edit this page. Hosting the app does not grant API access.
4. Use a local HTTP client with TLS verification, no cross-origin redirects, and the header `Authorization: Token <id>:<secret>` constructed in memory. Confirm authentication with a read-only request. A previous unauthenticated request returned HTTP 401. Diagnose access errors without changing permissions, Fleet configuration, application secrets or the database.

## Locate the correct saved page

- Search via `GET /api/search` with a URL-encoded query for the title and type page, or paginate `GET /api/pages`. Read candidates with `GET /api/pages/{id}`. Match the exact Polish title and a heading whose visible text is Serwerownia. Confirm the parent book and intended private audience. If ambiguous, ask for the page URL.
- The Mac screenshot showed **Editing Draft**. Confirm that the current draft has been saved and editing has stopped before writing. If the API cannot see the draft or the saved page lacks the user's latest notes, ask the owner to save it first. Never create a duplicate page.
- Check the page uses the HTML editor. Use the stored source HTML exposed by this version, preserving BookStack include tags and existing IDs. Stop if only expanded content is available and writing it back would flatten existing includes, or if the page uses Markdown.

## Merge and verify

1. Save a timestamped, mode 0600 backup of the original page response under `nas/invoices/bookstack-backups/`. Keep working files in this ignored directory. Record the page ID and revision or update time.
2. Use an HTML parser. Locate the section ending before the next heading at the same or higher level, or at the end of the page. Insert the guide there as sibling blocks outside lists and tables. Preserve all prior content. Keep Polish text, prices, tables, links and heading hierarchy. Reject unexpected scripts, event handlers and external embeds.
3. Give the report heading the stable ID `bkmrk-sprzedaz-serwerow`. Track the inserted block boundaries and a hash of the saved block in a private local state file keyed by page ID. On reruns, skip identical content. Replace only a previously verified, unmodified report block. If an existing report has unclear boundaries or manual edits, stop and show a concise description of the conflict.
4. Check the proposed merge preserves all original content outside that block. Re-read the page immediately before writing. If it changed, recompute the merge from the latest saved version. Use conditional updates if supported. Send `PUT /api/pages/{id}` with only the merged `html` and a brief Polish `changelog`. Preserve the title, parent, tags, permissions and attachments. Do not publish elsewhere.
5. Read the page again, including after any timeout before retrying. Verify exactly one report, the original NAS notes and surrounding content, and matching report table and link counts. The initial fragment has 12 tables and 82 links. Derive counts from the actual input for later revisions. Check the rendered result if available. If validation fails, preserve the backup and avoid overwriting concurrent edits.
6. Report the page URL, verification outcome and backup location. If blocked, identify the exact missing input or failed step. Omit private report content and credentials.

---
name: find-hardware-invoices
description: Match physical hardware across all homelab servers to missing purchase invoices in Apple Mail, research used prices online and create a private Polish resale guide and refresh its existing BookStack section.
---

# Find hardware invoices

Read `nas/invoices/README.md`, `nas/invoices/AGENTS.md` and `nas/invoices/CONTEXT.md` when present. Read `nas/server-hardware-inventory-for-selling.md` and `nas/nas-hardware-purchase-notes.md` in the homelab repository. Build a checklist of identifiable physical parts, including systems, motherboards, CPUs, RAM part numbers, PCI cards, drives, chassis and power supplies. Treat virtual devices as descriptions of guests, not purchased hardware. Read the notes for already searched parts and existing evidence.

## Server coverage

By default, search every physical server. Read `nas/invoices/hardware-invoice-checklist.json` if present. Combine `source_inventory.physical_machines`, `inventory_checklist[].machine` and `hardware_parts[].machine` with physical hosts in the current inventory. Resolve aliases before grouping. On a first run build the list from the inventory. Only an explicit filter in the current request narrows the search. Historical `target`, NAS purchase notes and previous results never limit scope.

Start with servers lacking verified PDFs. For each server, search every identifiable part still missing a verified invoice, including parts with only purchase confirmations. Follow up on those confirmations by seller and order number. A shared model alone cannot establish which server received a part. Record search terms and outcomes by server and part, saving progress after each server. Continue through the entire list even when a server yields no matches.

Before finishing, compare the processed hosts against the requested scope. Report one row per server with parts checked, verified invoices, confirmations only, unresolved items and any pending searches. List unavailable inventories and excluded virtual guests separately. If interrupted, mark remaining work pending and report partial coverage.

## Invoice storage and verification

Check `git ls-files` and recursively inspect existing files under `nas/invoices/` before searching, so invoices already saved in the repository or private directory are not downloaded again. The repository ignores `nas/invoices/`; keep PDFs, screenshots, full email exports, order numbers, addresses and other personal data there. Create the directory with private permissions. Never force-add it to Git or put invoice contents in a tracked Markdown file.

Save invoices under `nas/invoices/<server>/` using the short hostname of the physical server the hardware came from (for example, `proxmox3`). Never use the search computer's hostname or `localhost`. Resolve inventory aliases from the collection records and hardware notes. The current `localhost` section matches `nas` by motherboard, CPU and four Micron DIMMs, so use `nas/invoices/nas/`. If the source server cannot be verified, record the unresolved match and defer filing. If short names collide, use the full inventory hostnames for those machines. Create each directory with mode 0700 when needed.

Maintain the shared `nas/invoices/hardware-invoice-checklist.json` across runs. Record the machine and relative invoice path for each match. For an invoice covering several machines, save one copy and reference it from each matching machine's entry. Reuse existing files, including older invoices at the root. If the machine is uncertain, mark the match unresolved until verified.

Use the available computer-use capability to search **Apple Mail** across all mailboxes. Search exact model and part numbers first, then product families and seller/order phrases. Open likely messages and attachments, and verify that each invoice actually names or clearly identifies the matching hardware. A purchase confirmation without an invoice should be recorded as such. Save each verified missing invoice in the matching machine directory. Also preserve the strongest available alternative proof for purchases without invoices. Revisit receipt_evidence and purchase_confirmations from prior runs even if their searches were marked complete. Inspect seller receipt links and original attachments. Save original receipts with prefix paragon- and export purchase or payment emails as PDF with prefix potwierdzenie- in the server directory. Use model and date in filenames. Verify saved documents against the order before recording their relative paths in the corresponding evidence entries. Never count these as invoices. If blocked, record the reason and message locator. Report actual files saved per server, distinguishing invoices, receipts, confirmations and missing documents. Include in the shared private checklist the evidence link or mailbox/message locator, match confidence, and any unresolved candidates. Do not copy personal details into chat or Git.

If computer use or Apple Mail access is unavailable, pause only invoice retrieval, continue valuation and generation of both formats, and state that limitation; do not infer that no invoice exists. If an action would send, delete or alter mail, ask before doing it. Report which hardware has a verified invoice and which remains unresolved, without exposing personal invoice data.

## Used prices and Polish resale guide

Run this stage for every physical server on each invocation, even when the invoice search is filtered or all invoices are already filed. Only narrow the guide when explicitly requested. Use the complete inventory regardless of invoice status. Reconcile quantities against the checklist. Count physical modules and cards once across SPD, DMI and PCI views. Distinguish built-in devices from separately saleable parts. Flag unknown items and unavailable hosts.

### Polish prices and worldwide eBay fallback

1. Search the live web for each distinct used component and complete system configuration, reusing evidence across identical parts. Search only public product specifications. Start with recent Polish sales, then used offers on Allegro, OLX and specialist marketplaces. Check capacity, variant, bundle size, condition, disk health and warranty. Count independent comparable listings after removing duplicates, relists and mismatched items.
2. **Search eBay worldwide** whenever fewer than two reliable Polish comparables remain, or the Polish evidence is stale, inconsistent or otherwise insufficient. Set item location to Worldwide and include sellers outside Europe and listings without shipping to Poland. Prefer recent sold items with known sale prices, then active used offers. Exclude unsold ended listings and treat undisclosed accepted offers as unknown sale prices. Search exact part numbers first, then manufacturer aliases and equivalent specifications. Deduplicate across regional eBay sites by item ID and seller. Seek at least two independent matches.
3. For the NAS RAM, search Micron `18ASF4G72AZ-3G2F1` with and without the `MTA` prefix, then the `18ASF4G72AZ` family. Label the invoice variant `MTA18ASF4G72AZ-3G2R` as a related model. Require 32 GB DDR4-3200 ECC UDIMM (unbuffered). Exclude RDIMM, LRDIMM and non-ECC modules. Divide kit prices by module count before valuing the four installed modules.
4. Record each URL, seller country, observation and sale dates when available, condition, quantity, original currency and sold or asking price. Convert item prices to PLN using the latest available NBP average rate on the valuation date, citing the rate, date and source. Keep shipping and import costs separate. Use foreign prices as reference points for Polish resale, explain any local adjustment and distinguish sold prices from asking prices.
5. In the private log record the Polish match count, fallback reason, worldwide match count and any access limits per model. Identify eBay-based estimates in the Polish report and cite the listings. Label substitutes and sparse evidence. If access fails, record the limitation. Mark unsupported values as „brak danych” and exclude them from arithmetic. Never invent prices or use historical invoice amounts as current values.

### Server valuation and report

For each server calculate a parts subtotal from quantities and representative used unit prices. Compare against similar complete used systems. Explain adjustments for condition, missing components and selling as a bundle. Avoid double counting complete systems and components. Recommend one rounded listing price in PLN per complete server with a realistic range and short rationale. Label incomplete estimates and identify exclusions. When evidence cannot support a price, explain the gap.

Create one private A4 guide in clear Polish for a nontechnical spouse. Deliver both `nas/invoices/sprzedaz-serwerow.docx` and `nas/invoices/sprzedaz-serwerow.pdf` on every report run. Use native editable Word headings, paragraphs, tables and hyperlinks in the DOCX. Export the PDF from that DOCX or generate both from the same data. Keep dates, quantities, prices, listing text and source links identical. Begin with a dated summary of servers, recommended prices and ranges. Start each server on a new page with:

- Source server name for identification and a table of component, exact model, quantity, unit price and line total.
- A ready-to-copy Polish listing title and description covering configuration, intended use, verified condition, included items and known defects. Omit internal hostnames from public copy. Avoid unsupported promises about testing, warranty or disk erasure.
- Recommended price, calculation, uncertainties and references to a dated source appendix with clickable links.

Keep invoice data, personal details, serial numbers and network identifiers out of both documents and their metadata. Store drafts and pricing evidence only inside the ignored directory. Confirm both paths are Git-ignored and untracked. Use private permissions (0700 directories, 0600 files). Use a font supporting Polish glyphs and embed it in the PDF. Wrap long models and repeat table headers.

Stage and render both files. Inspect the pages, check DOCX editability and links, verify totals and compare server coverage against the inventory in both versions. Replace the previous pair only after both pass. Restore the prior pair if either replacement fails. Report any missing or failed format explicitly and return both local paths and coverage on success. The private BookStack update and NAS copy below are authorized. Do not publish listings or distribute the report elsewhere.

## BookStack editor copies

On every report run, also generate `nas/invoices/sprzedaz-serwerow.html` for rich-text copy and paste. Use self-contained UTF-8 HTML with native headings, paragraphs, tables and clickable source links. Include no scripts or remote assets. Compare text, table counts and links with the DOCX.

Render each final PDF page at 144 dpi as a separate RGB PNG in `nas/invoices/bookstack-png/`, numbered `serwery-01.png` onwards for dragging into the page body. Check that each image opens and the count matches the PDF. Stage these copies privately and refresh them with the matching report, avoiding stale pages. Report the HTML path and image directory. Keep these copies local and Git-ignored.

After validating the matching HTML, DOCX and PDF, run `python3 nas/ansible/skills/find-hardware-invoices/bookstack_export.py` from the repository root. Use a literal `<body>` wrapper. Keep plain h1 for the title, h2 for “hostname — model” and h3 for “Tytuł do skopiowania” and “Opis do skopiowania”, each followed by a paragraph. Start prices with “Wystaw za” and totals with “Łącznie:”. Use plain table/tr/th/td tags, a header row and “Serwer i model” with `hostname<br>model` in the overview. The shared exporter applies PDF-style formatting and navigation for BookStack. Verify the resulting private `nas/invoices/sprzedaz-serwerow-bookstack.zip` contains the editable page and both attachments. Keep the archive as a local export. Never import it to update the existing page.

## Refresh the existing BookStack page

After successful validation of the full report and fresh BookStack fragment, read and execute [update-bookstack-report](../update-bookstack-report/SKILL.md) in this session. Pass the current log path, validated fragment and run mode. Skip this step for incomplete, explicitly partial or local-only runs. A dry run may only preview the update. Include the returned status in the summary and continue to the NAS step independently.

## Upload the private invoice directory to the NAS

At the end of each run, after saving evidence, checklist, reports and context, execute `bash nas/ansible/skills/find-hardware-invoices/upload-invoices.sh` from the repository root. This is a separate step even if BookStack is unavailable. Skip network writes for local-only or dry runs. The target is `sup@nas.localdomain.bnowakowski.pl:code/homelab/nas/invoices/` relative to the remote home. When already running from that same directory on the NAS, skip the self-copy.

The helper performs a one-way SSH transfer with checksum verification. Preserve destination-only files and the script's credential and backup exclusions. Do not copy the directory with a fallback that bypasses these exclusions. Log start and outcome, with a specific failure reason and no credentials. Report NAS status separately from the page update. Retry the helper alone after a connection problem.

## Diagnostic log

When the launcher supplies a log path, append timestamped progress there at the start and end of each server search, document verification, export and generation of each report format. Include the server, stage, counts, outcome and specific blocker or reason for skipping a document. Exclude message contents, personal information, order identifiers, links and credentials. Preserve earlier entries. The launcher independently audits the checklist and files before and after the session.

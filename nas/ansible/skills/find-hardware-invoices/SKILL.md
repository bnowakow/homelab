---
name: find-hardware-invoices
description: Match physical hardware in the NAS server inventory to missing purchase invoices in Apple Mail, saving private copies outside Git.
---

# Find hardware invoices

Read `nas/server-hardware-inventory-for-selling.md` and `nas/nas-hardware-purchase-notes.md` in the homelab repository. Build a checklist of identifiable physical parts, including systems, motherboards, CPUs, RAM part numbers, PCI cards, drives, chassis and power supplies. Treat virtual devices as descriptions of guests, not purchased hardware. Read the notes for already searched parts and existing evidence.

Check `git ls-files` and recursively inspect existing files under `nas/invoices/` before searching, so invoices already saved in the repository or private directory are not downloaded again. The repository ignores `nas/invoices/`; keep PDFs, screenshots, full email exports, order numbers, addresses and other personal data there. Create the directory with private permissions. Never force-add it to Git or put invoice contents in a tracked Markdown file.

Save invoices under `nas/invoices/<server>/` using the short hostname of the physical server the hardware came from (for example, `proxmox3`). Never use the search computer's hostname or `localhost`. Resolve inventory aliases from the collection records and hardware notes. The current `localhost` section matches `nas` by motherboard, CPU and four Micron DIMMs, so use `nas/invoices/nas/`. If the source server cannot be verified, record the unresolved match and defer filing. If short names collide, use the full inventory hostnames for those machines. Create each directory with mode 0700 when needed.

Maintain the shared `nas/invoices/hardware-invoice-checklist.json` across runs. Record the machine and relative invoice path for each match. For an invoice covering several machines, save one copy and reference it from each matching machine's entry. Reuse existing files, including older invoices at the root. If the machine is uncertain, mark the match unresolved until verified.

Use the available computer-use capability to search **Apple Mail** across all mailboxes. Search exact model and part numbers first, then product families and seller/order phrases. Open likely messages and attachments, and verify that each invoice actually names or clearly identifies the matching hardware. A purchase confirmation without an invoice should be recorded as such. Download or export only verified missing invoices to the matching machine directory, using a neutral filename based on the hardware model and date. Include in the shared private checklist the evidence link or mailbox/message locator, match confidence, and any unresolved candidates. Do not copy personal details into chat or Git.

If computer use or Apple Mail access is unavailable, stop the search and state that limitation; do not infer that no invoice exists. If an action would send, delete or alter mail, ask before doing it. Report which hardware has a verified invoice and which remains unresolved, without exposing personal invoice data.

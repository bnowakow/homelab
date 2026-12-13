# Faktury i sprzedaż serwerów

Z głównego katalogu repozytorium uruchom:

```sh
make codex-repo-find-hardware-invoices
```

Codex przeszukuje Apple Mail, sprawdza dowody zakupu i ceny używanych części, przygotowuje polski poradnik, aktualizuje istniejącą sekcję w BookStack i kopiuje pliki na NAS. Aby przygotować wyłącznie lokalne pliki, dodaj `ARGS='local-only'`. Przed aktualizacją zapisz stronę w BookStack i zamknij edytor.

## Pliki w tym katalogu

- `<serwer>/` zawiera faktury, paragony, potwierdzenia i zestawienie `stan-dokumentow.md`. Nazwa katalogu pochodzi z inwentarza sprzętu.
- `hardware-invoice-checklist.json` przechowuje stan wyszukiwania. Pliki `logs/hardware-*.log` opisują przebieg kolejnych uruchomień.
- `sprzedaz-serwerow.pdf` służy do wydruku, a `sprzedaz-serwerow.docx` do edycji. Plik HTML jest źródłem treści osadzanej w BookStack. Obrazy PNG i archiwum ZIP są dodatkowymi kopiami.
- `CONTEXT.md` zawiera prywatne informacje potrzebne przy następnym uruchomieniu. Tylko ten README jest przeznaczony do Git.

## BookStack

Aby odświeżyć tylko sekcję „Serwerownia” na podstawie gotowego raportu, uruchom z katalogu głównego repozytorium:

```sh
make codex-repo-update-bookstack-report
```

Dopisz `ARGS=dry-run`, aby porównać raport z zapisaną stroną bez wprowadzania zmian. Pełna procedura faktur korzysta z tej samej instrukcji `nas/ansible/skills/update-bookstack-report/SKILL.md`. Samodzielna aktualizacja korzysta z gotowego fragmentu lub odtwarza go z pełnego raportu HTML.

Utwórz token konta z dostępem do API oraz odczytu i edycji strony. Na komputerze wykonującym aktualizację zapisz go w `nas/invoices/bookstack.env` z uprawnieniami `0600`. Plik zawiera dwa wiersze:

```dotenv
BOOKSTACK_TOKEN_ID=
BOOKSTACK_TOKEN_SECRET=
```

Procedura w `rancher/bookstack-embed-report.md` opisuje aktualizację istniejącego fragmentu z zachowaniem ręcznych notatek. Przed zapisem powstaje kopia strony w `bookstack-backups/`. Przy konflikcie sprawdź różnice przed dalszą edycją. Samą aktualizację można zlecić Codexowi, podając ścieżkę do tej procedury i aktualnego raportu.

## Kopia na NAS

Aby ponowić sam transfer, uruchom z katalogu głównego:

```sh
bash nas/ansible/skills/find-hardware-invoices/upload-invoices.sh
```

Wymagane są rsync po obu stronach, działające logowanie kluczem SSH, zweryfikowany klucz hosta i kopia repozytorium w `~/code/homelab` na NAS. Pliki trafiają do `~/code/homelab/nas/invoices/` konta `sup` na `nas.localdomain.bnowakowski.pl`. Transfer aktualizuje zgodne ścieżki i zachowuje pliki występujące wyłącznie na serwerze. Pomija pliki środowiskowe, kopie strony i stan API, README oraz pliki tymczasowe. Drugi przebieg sprawdza sumy kontrolne. W razie błędu sprawdź log i dostęp SSH.

## Otwieranie dokumentów z BookStack

W sekcji „Serwerownia” pod tytułem raportu znajduje się adres dokumentów zakupu. Na Macu połącz się z Tailscale, otwórz Finder, naciśnij ⌘K i wklej adres widoczny na stronie. Jeśli przeglądarka blokuje link SMB, użyj jego tekstu.

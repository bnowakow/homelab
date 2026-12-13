# GCK · Opacka

Lokalna aplikacja dla jednego użytkownika macOS. Odczytuje album **gck-do-zgłoszenia**, zapisuje zdjęcia i propozycje danych auta w PostgreSQL, powiadamia przez Pushover i otwiera w Chrome jeden sprawdzony szkic. **Ostatni przycisk „Zgłoś” naciskasz sam.** Załączniki mogą trafić na serwer GCK już podczas wypełniania.

## Pierwsze uruchomienie

Pracuj z katalogu `/Users/sup/code/homelab/taerar/gck`. Potrzebne są JDK 17, Docker Desktop z Compose, Xcode z kompilatorem Swift, Python 3, Google Chrome i do testów Node.js. Obok homelab musi być checkout `cozadzban_non-public` z działającym `.venv/bin/python3` i Playwright. Ten sam interpreter służy do archiwizacji GCK.

1. Na tym Macu plik `.env` został przygotowany. Na nowym komputerze wykonaj `umask 077 && cp -n .env.sample .env`. Uzupełnij LOGIN, PASSWORD, ADDRESS i losowe POSTGRES_PASSWORD. Wpisuj wartości w jednej linii bez cudzysłowów. Plik nie jest skryptem powłoki.
2. Ustaw PUSHOVER_TOKEN i PUSHOVER_USER dla aplikacji i odbiorcy. Bez nich import działa, a powiadomienia dla spraw oczekujących zostają w kolejce. Do Pushover trafia tylko lokalny numer sprawy i prośba o przypisanie zatoki.
3. Dla analizy obrazu uruchom Ollama i pobierz model przez `ollama pull gemma3:4b` lub ustaw OLLAMA_MODEL na inny lokalny model wizyjny. Bez niego pozostaje OCR Apple Vision i ręczna korekta. OCR rozpoznaje wybrane nazwy marek i typowe formaty polskich tablic.
4. Sprawdź album w Zdjęciach. Pierwszy cykl zaimportuje wszystkie znajdujące się w nim zdjęcia. Przy pierwszym odczycie macOS może zapytać o zgodę na sterowanie Zdjęciami. Sprawdź Ustawienia systemowe → Prywatność i ochrona → Automatyzacja.
5. Uruchom poniższe polecenia w sesji graficznej Maca.

```sh
cd /Users/sup/code/homelab/taerar/gck
make test
make login-gck
make start
make panel
```

`make login-gck` sprawdza konto w osobnym oknie Chrome i je zamyka. `make start` uruchamia PostgreSQL, buduje aplikację i ładuje ją do launchd bieżącej sesji użytkownika. Po wylogowaniu uruchom ponownie. Pierwszy cykl rusza po 5 sekundach, następne co godzinę, gdy Mac jest aktywny. Import odbywa się w tle. Chrome potrzebuje widocznego okna do końcowej kontroli.

## Obsługa

1. W [panelu na Macu](http://127.0.0.1:8876/) otwórz zdjęcia w pełnym rozmiarze. Sprawdź grupowanie. Aby połączyć sprawy, wybierz zdjęcia i numer sprawy docelowej. Aby je rozdzielić, wybierz część zdjęć i „Nowa sprawa”. Kliknij „Przenieś zaznaczone” przed edycją pól.
2. Wybierz 1–5 zdjęć z jednego dnia do 200 MB każde. Sprawdź markę, numer, godzinę lub zakres, zatokę i treść oświadczeń. Godziny wynikają z czasu pierwszego i ostatniego zaznaczonego zdjęcia. Czas obserwacji 2 min pochodzi z opisu użytkownika. Jeśli opis lub odpowiedzi nie pasują, nie potwierdzaj sprawy. Zmień ustawienia i uruchom aplikację ponownie przed weryfikacją.
3. „Potwierdź i przygotuj szkic” zezwala na wprowadzenie danych i dodanie zdjęć w GCK w następnym cyklu. Najpierw otworzy się najstarsza gotowa sprawa. Nie zamykaj okna podczas wypełniania.
4. Sprawdź wszystkie pola i podglądy załączników w Chrome. Po ręcznym wysłaniu poczekaj na potwierdzenie portalu, zamknij okno i w odświeżonym panelu kliknij „Oznacz jako zgłoszone”. Przy niepewnym wyniku najpierw sprawdź „Moje zgłoszenia”. Aby ponowić niewysłany szkic, zamknij okno, wróć do weryfikacji i zatwierdź ponownie.

## Utrzymanie

| Polecenie | Efekt |
| --- | --- |
| `make status`, `make logs` | Stan procesu i log w run/gck.log |
| `make stop` | Wyłączenie aplikacji w bieżącej sesji |
| `make run-local` | Uruchomienie na pierwszym planie po zatrzymaniu usługi |
| `make docker-up`, `make docker-down` | Start i zatrzymanie PostgreSQL z zachowaniem wolumenu |
| `make docker-pg-backup` | Prywatny zrzut bazy ze zdjęciami w run/ |
| `make docker-pg-shell`, `make docker-logs` | Konsola i logi bazy |
| `make check-mac` | Kompilacja OCR, testy adaptera, składnia JXA, JS i Compose |
| `make test` | Dodatkowo Kotlin i migracje na tymczasowym PostgreSQL w Dockerze |

Panel nasłuchuje tylko na 127.0.0.1:8876, baza na 127.0.0.1:55432. Panel nie ma logowania. Nie wystawiaj go do sieci ani przez tunel. Zdjęcia i dane pozostają w bazie także po pominięciu lub zgłoszeniu. Zadbaj o ochronę wolumenu i kopii. Zmiana hasła w .env nie zmienia hasła już utworzonej roli PostgreSQL.

Szczegóły techniczne i reguły rozwoju znajdują się w [CONTEXT.md](CONTEXT.md) i [AGENTS.md](AGENTS.md).

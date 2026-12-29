# GCK · Opacka

Lokalna aplikacja dla jednego użytkownika macOS. Odczytuje album **gck-do-zgłoszenia**, zapisuje zdjęcia i propozycje danych auta w PostgreSQL, powiadamia przez Pushover i otwiera w Chrome jeden sprawdzony szkic i przenosi zdjęcia wysłanych spraw do albumu archiwalnego. Aplikacja sama klika „Zgłoś” po wypełnieniu formularza, a przy wątpliwościach zatrzymuje się i pokazuje komunikat. Załączniki mogą trafić na serwer GCK już podczas wypełniania.

## Pierwsze uruchomienie

Pracuj z katalogu `/Users/sup/code/homelab/taerar/gck`. Potrzebne są JDK 17, Docker Desktop z Compose, Xcode z kompilatorem Swift, Python 3.13, Google Chrome i do testów Node.js. Make tworzy lokalne `.venv` i instaluje Playwright z `mac/requirements.txt` przy pierwszym uruchomieniu.

1. Na tym Macu plik `.env` został przygotowany. Na nowym komputerze wykonaj `umask 077 && cp -n .env.sample .env`. Uzupełnij LOGIN, PASSWORD, ADDRESS i losowe POSTGRES_PASSWORD. Wpisuj wartości w jednej linii bez cudzysłowów. Plik nie jest skryptem powłoki.
2. Ustaw `APP_NOTIFICATIONS_PUSHOVER_APP_TOKEN` i `PUSHOVER_USER` w lokalnym `.env`. Klucz odbiorcy znajdziesz w swoim koncie Pushover. Bez kluczy import działa, a powiadomienia czekają.
3. Marka i rejestracja: najpierw OCR Apple Vision czyta napisy z auta, a gdy czegoś brakuje, zdjęcie ogląda najpierw Claude Code, potem Codex, a na końcu lokalna Ollama. Claude i Codex muszą być zalogowane (`claude auth login`, `codex login`). Gdy nie ma ich w PATH usługi, ustaw CLAUDE_BIN lub CODEX_BIN. Ollama używa modelu wizyjnego z OLLAMA_MODEL (domyślnie `gemma3:4b`). Jeśli go brakuje, aplikacja pobiera go sama przy pierwszym użyciu. Gdy wszystkie zawiodą, panel pokazuje błąd i pola zostają do ręcznego wpisania.
4. Sprawdź album w Zdjęciach. Pierwszy cykl zaimportuje wszystkie znajdujące się w nim zdjęcia. Przy pierwszym odczycie macOS może zapytać o zgodę na sterowanie Zdjęciami. Sprawdź Ustawienia systemowe → Prywatność i ochrona → Automatyzacja.
5. Uruchom poniższe polecenia w sesji graficznej Maca.

```sh
cd /Users/sup/code/homelab/taerar/gck
make test
make login-gck
make start
make panel
```

`make login-gck` sprawdza konto w osobnym oknie Chrome i je zamyka. `make start` uruchamia PostgreSQL, buduje aplikację i ładuje ją do launchd bieżącej sesji użytkownika. Po wylogowaniu uruchom ponownie. Pierwszy cykl rusza po 5 sekundach, następne co godzinę, gdy Mac jest aktywny. Import odbywa się w tle. Przygotowanie formularza, wysyłka i sprawdzanie historii działają w Chrome bez widocznego okna.

## Ustawienia w `.env`

| Zmienna | Znaczenie |
| --- | --- |
| LOGIN, PASSWORD | Konto GCK. Nie trafiają do Git ani logów |
| ADDRESS | Pole „Adres korespondencyjny” w formularzu. Nie trafia do Git ani logów |
| ALBUM | Album źródłowy w Zdjęciach (domyślnie `gck-do-zgłoszenia`) |
| CATEGORY, SUBCATEGORY, STREET | Kategoria, podkategoria i ulica wybierane w formularzu GCK |
| DESCRIPTION, OFFENCE | Opis i rodzaj wykroczenia w formularzu |
| POLICE, PERSONAL | Odpowiedzi w formularzu na pytania „Czy o zdarzeniu…” (zawiadomienie Policji) i „Załączone zdjęcie” (zdjęcia własne), np. `nie` i `tak` |
| POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_PORT | Baza w Dockerze (port lokalny 55432) |
| `APP_NOTIFICATIONS_ENABLED` | Włącza powiadomienia Pushover |
| `APP_NOTIFICATIONS_PUSHOVER_APP_TOKEN`, `PUSHOVER_USER` | Token aplikacji i klucz odbiorcy |
| `PUSHOVER_DEVICE` | Opcjonalna nazwa urządzenia odbiorcy |
| `APP_NOTIFICATIONS_PUSHOVER_BASE_URL`, `APP_NOTIFICATIONS_PUSHOVER_CONNECT_TIMEOUT`, `APP_NOTIFICATIONS_PUSHOVER_READ_TIMEOUT` | Oficjalny adres API oraz limity połączenia i odczytu |
| CLAUDE_BIN, CODEX_BIN, OLLAMA_MODEL | Rozpoznawanie marki i rejestracji oraz archiwizacja zdjęć (ścieżki programów i model wizyjny) |
| CODEX_EFFORT | Wysiłek rozumowania Codexa: low (domyślnie), medium albo high; nigdy xhigh |
| GCK_MIN_INTERVAL_MINUTES | Minimalna przerwa między zgłoszeniami (domyślnie 65) |

Zmiany ustawień wymagają restartu aplikacji. Prywatny plik `run/brand-corrections.json` opisuje CONTEXT.md.

## Obsługa

1. W [panelu na Macu](http://127.0.0.1:8876/) sprawdź grupowanie zdjęć w sprawy. Aplikacja łączy sama zdjęcia tego samego auta: te zrobione w serii, z tą samą tablicą w ciągu 10 minut oraz auto, które stoi w tym samym miejscu (do 25 m) do godziny, jeśli ma tę samą znaną markę i tablice się nie wykluczają.
   - **Podgląd zdjęcia:** kliknij zdjęcie, aby zobaczyć je w oknie z mapą zatok obok. Kliknięcie zatoki na mapie wybiera ją w sprawie i zamyka podgląd, tak samo jak kliknięcie poza oknem, Esc lub ×. Ikona obok „Sprawa #N” kopiuje ten napis do schowka.
   - **Przenoszenie zdjęć:** wybierz zdjęcia i numer sprawy docelowej (albo „Nowa sprawa”), potem kliknij „Przenieś zaznaczone” przed edycją pól.
   - **Rozdzielanie:** gdy automat połączył dwa różne auta, użyj „Rozdziel na dwie sprawy”. Okno zajmuje całą szerokość ekranu i pokazuje wszystkie zdjęcia, a przy każdym wybierasz „Zostaje” albo „Nowa sprawa”. Kliknięcie zdjęcia powiększa je nad oknem, z tym samym wyborem pod spodem. Rozdzielone zdjęcia nie zostaną automatycznie połączone ponownie.
   - **Po rozdzieleniu:** marka i rejestracja obu spraw są rozpoznawane ponownie w tle, każda z własnych zdjęć (kilka minut, odśwież panel). W sprawie, która została, znika rejestracja i marka z automatu, a marka poprawiona ręcznie zostaje. Błąd rozpoznawania pojawia się jako czerwony komunikat u góry. Wtedy użyj „Rozpoznaj automatycznie” albo wpisz dane ręcznie.
   - **Filtry:** „Filtruj po statusie” i „Filtruj po marce” działają razem. Kafle nad listą też filtrują po statusie.
2. Wybierz 1–5 zdjęć z jednego dnia do 200 MB każde. Sprawdź markę, numer, godzinę lub zakres i treść oświadczeń. Kliknij zatokę na mapie albo wybierz ją z listy. Zatoka 1 to zawsze Opacka 33, bez wyboru numeru. Przy Opackiej 19 wybierz 5 od wschodu lub 6 od południa. Godziny wynikają z czasu pierwszego i ostatniego zaznaczonego zdjęcia. Pole „Opis zgłoszenia” zaczyna od domyślnego tekstu. Zmień je dla konkretnej sprawy, np. wpisz faktyczny czas obserwacji. Zmiana zapisuje się przy potwierdzaniu sprawy i trafia do formularza GCK.
3. „Potwierdź i przygotuj szkic” zezwala na wprowadzenie danych i dodanie zdjęć w GCK w następnym cyklu. Aplikacja najpierw przygotuje w tle najstarszą gotową sprawę.
4. Aplikacja klika „Zgłoś” raz, po uzupełnieniu formularza i potwierdzeniu załączników. Jeśli panel zgłosi problem, sprawdź „Moje zgłoszenia” przed ponowieniem.

## GPS i podpowiedzi zatok

Pod listą zatok rozwiń „GPS”, żeby porównać współrzędne wybranych zdjęć. Wiersz podsumowania pokazuje pierwsze zaznaczone ujęcie z lokalizacją. Zmiana zaznaczenia zdjęć przelicza podpowiedź. GPS opisuje pozycję aparatu, która może różnić się od położenia samochodu.

Przy każdej synchronizacji aplikacja uzupełnia brakujące współrzędne zdjęć nadal dostępnych w albumie. Do podpowiedzi potrzeba przynajmniej trzech potwierdzonych parkowań w promieniu 25 m. Kilka zdjęć jednego parkowania to jeden przykład. Przy niejednoznacznych wynikach, braku GPS lub zbyt małej liczbie przykładów wybierz zatokę ręcznie. Jednoznaczna podpowiedź wstępnie wybiera zatokę w panelu. Możesz ją zmienić na mapie lub liście. Wybór zapisuje się dopiero przy potwierdzeniu sprawy.

„Potwierdź i przygotuj szkic” najpierw sprawdza pola. Błędne pola mają czerwone tło, obramowanie i komunikat. Panel przewija się do pierwszego błędu i ustawia tam fokus. Po poprawieniu danych i potwierdzeniu status zmienia się na READY. Sprawa czeka wtedy na przygotowanie formularza w Chrome. „Oznacz jako zgłoszone” jest przeznaczone wyłącznie dla spraw przyjętych przez GCK.

## Ukrywanie tymczasowe i dziennik zdarzeń

Obok „Pomiń” jest „Ukryj tymczasowo”. Panel prosi o powód (do 200 znaków), a sprawa znika z domyślnych widoków i z liczników kafli. Pokazuje ją filtr „Ukryte tymczasowo”, razem z powodem. Taka sprawa ma przycisk „Cofnij ukrycie tymczasowe”, a „Potwierdź i przygotuj szkic” również kończy ukrycie i wraca do zwykłego przebiegu. Ukrycie nie zmienia statusu REVIEW, więc nowe zdjęcia tego samego auta nadal dołączają się do ukrytej sprawy.

Każda akcja użytkownika (zapis marki, przeniesienie zdjęć, potwierdzenie, ukrycie i cofnięcie, rozdzielenie sprawy, oznaczenie jako zgłoszone, ponowienie, powrót do weryfikacji, pominięcie, rozpoznawanie, zamknięcie komunikatu, „Wyślij do GCK teraz”) trafia do tabeli `audit_log` w bazie z czasem i numerem sprawy. Dziennik nie zawiera numerów rejestracyjnych ani zdjęć. Na razie nie ma jego widoku. Zajrzyj do niego przez `make docker-pg-shell`, np. `select at, action, incident_id, details from audit_log order by id desc limit 20;`. Kopie bazy zawierają dziennik.

## Zbliżenie tablicy i wygląd panelu

Nad polem rejestracji panel pokazuje wycinek oryginalnego zdjęcia. Porównaj znaki z wpisanym numerem. „Inne ujęcie” przełącza między znalezionymi fragmentami. Jeśli automat ominął tablicę lub pokazał sąsiedni pojazd, kliknij „Zaznacz tablicę”, wybierz zdjęcie i przeciągnij po tablicy od rogu do rogu. Po zaznaczeniu kliknij „Rozpoznaj zaznaczoną tablicę”. OCR odczyta ten fragment i wpisze proponowaną rejestrację do pola. Sprawdź ją przed potwierdzeniem sprawy. Podgląd nie zmienia zdjęcia ani załączników. Ręczne kadrowanie działa do odświeżenia widoku.

W nagłówku wybierz motyw systemowy, jasny albo ciemny. Przeglądarka zapamiętuje motyw. Kolory zdjęć i zbliżeń pozostają takie same.

## Statusy po wysyłce i przerwane szkice

Sprawa przyjęta przez GCK ma status **Wysłane do GCK · zdjęcia czekają** (PHOTOS), a po przeniesieniu i ukryciu zdjęć w Zdjęciach **Zakończone** (DONE). Oba mają własne kafle i pozycje filtra. Jeśli usługa zostanie zrestartowana w trakcie przygotowania formularza, sprawa wraca do kolejki (READY) sama. Przerwany szkic aplikacja rozstrzyga sama po historii GCK: przyjęte zgłoszenie oznacza SENT, brak oznacza ponowną próbę. Gdy sprawdzenie zawiedzie, czerwony komunikat prosi o decyzję.

Numer rejestracyjny jest wyświetlany ze spacją po prefiksie powiatu („GTC 50180”), ale zapisany bez niej. Zbliżenie tablicy ma stałą wysokość, więc karta sprawy nie skacze po jego załadowaniu.

## Marka i odstęp między zgłoszeniami

Pole „Marka samochodu” przyjmuje producenta. „Rozpoznaj automatycznie” ponawia rozpoznanie marki i rejestracji dla istniejącej sprawy (nie nadpisuje wpisanych pól), a import łączy w jedną sprawę ujęcia tego samego auta, które dotarły później (np. po GPS). „Zapisz markę” zapisuje tylko to pole bez wyboru zatoki, zmiany statusu ani otwierania GCK. Model wizyjny dostaje instrukcję sprawdzenia emblematu. OCR odczytuje napisy i może skojarzyć wybrane oznaczenia modelu z producentem. Sprawdź propozycję przed zatwierdzeniem.

`GCK_MIN_INTERVAL_MINUTES=65` w `.env` określa minimalną przerwę. Zrestartuj aplikację po zmianie. Odstęp liczy się dla całego konta, niezależnie od zatoki i auta. Aplikacja zapisuje czas kliknięcia „Oznacz jako zgłoszone” w bazie. Przed otwarciem nowego formularza sprawdza też najnowszy wpis na pierwszej stronie „Moich zgłoszeń”. Czas bez sekund zaokrągla w górę do końca minuty. Nieczytelna historia lub nieoczekiwana kolejność dat zatrzymuje przygotowanie szkicu.

Jeśli potwierdzisz zgłoszenie o 12.10, kolejny szkic jest przygotowywany o 13.15, bez czekania na godzinny cykl: osobny zegar sprawdza co minutę, czy minął limit, nie ma otwartego szkicu i czeka sprawa READY. Zdjęcia są importowane nadal co godzinę. Przycisk „Wyślij do GCK teraz” podaje powód, gdy nic nie może ruszyć. Harmonogram pokazuje też, za ile (np. „za 2 dni i 3 godziny”) wyślą się wszystkie gotowe sprawy przy zachowaniu limitu odstępu. Lista spraw startuje z filtrem „Do weryfikacji”, dopóki nie wybierzesz własnych filtrów. Przeglądarka zapamiętuje wybrane filtry statusu i marki (także wybór „Wszystkie statusy”). Przycisk „Pokaż wszystkie sprawy” obok filtrów czyści oba filtry. Osobny filtr marki w panelu i w kolejce pokazuje sprawy bez marki („Do uzupełnienia”), z marką poprawioną ręcznie oraz z automatyczną propozycją (kolumna `brand_source`; sprawy sprzed migracji V9 liczą się jako automatyczne). Wiersz „Następna automatyczna wysyłka do GCK” pokazuje odliczanie albo powód oczekiwania.

## Restart usługi na Macu

`make start` buduje JAR, przygotowuje nową kopię i czeka na zakończenie poprzedniego procesu przez `launchctl bootout --wait`. Usługa używa `run/gck.jar`, aby kolejna kompilacja nie zmieniła pliku uruchomionej JVM. Start kończy się sprawdzeniem odpowiedzi panelu na `/queue`.

Jeśli budowanie i uruchomienie PostgreSQL zakończyło się pomyślnie, ale rejestracja usługi zwróciła `Bootstrap failed: 5`, sprawdź `make status`. W terminalu zalogowanego użytkownika macOS, bez sudo, można ponowić sam start przez `bash mac/agent.sh start && make panel`. W razie powtórzenia błędu sprawdź komunikaty systemu:

```sh
/usr/bin/log show --last 5m --style compact --predicate 'process == "launchd" AND eventMessage CONTAINS[c] "pl.bnowakowski.gck"'
```

## Utrzymanie

| Polecenie | Efekt |
| --- | --- |
| `make restart` | `make test`, potem `make start` i `make panel` |
| `make panel` | Otwiera panel w przeglądarce |
| `make photos-access` | Jednorazowa zgoda macOS na pełny dostęp do Zdjęć dla aplikacji archiwizującej |
| `make status`, `make logs` | Stan procesu i log w run/gck.log |
| `make stop` | Wyłączenie aplikacji w bieżącej sesji |
| `make run-local` | Uruchomienie na pierwszym planie po zatrzymaniu usługi |
| `make docker-up`, `make docker-down` | Start i zatrzymanie PostgreSQL z zachowaniem wolumenu |
| `make docker-pg-backup` | Prywatny zrzut bazy ze zdjęciami w run/backup/gck.dump, sprawdzany przed podmianą poprzedniego |
| `make docker-pg-backup-rotate` | Backup i historia przez logrotate: 31 kopii dziennych (`gck.dump-RRRRMMDD`) i 12 miesięcznych (`gck-monthly.dump-RRRRMM`) |
| `make install-pg-backup-logrotate` | Zapisuje i sprawdza konfigurację logrotate w run/backup (wymaga `brew install logrotate`) |
| `make install-pg-backup-cron` | Instaluje w crontabie użytkownika codzienny backup o 02:30 (`CRON_SCHEDULE='...'` zmienia czas, `DRY_RUN=1` tylko pokazuje wpis) |
| `make docker-pg-shell`, `make docker-logs` | Konsola i logi bazy |
| `make check-mac` | Kompilacja OCR, testy adaptera, składnia JXA, JS i Compose |
| `make test` | Dodatkowo Kotlin i migracje na tymczasowym PostgreSQL w Dockerze |

Panel nasłuchuje tylko na 127.0.0.1:8876, baza na 127.0.0.1:55432. Panel nie ma logowania. Nie wystawiaj go do sieci ani przez tunel. Zdjęcia i dane pozostają w bazie także po pominięciu lub zgłoszeniu. Zadbaj o ochronę wolumenu i kopii. Kopie w run/backup zawierają zdjęcia i mają 31 + 12 plików, więc zajmują wiele gigabajtów. Cron wymaga uruchomionego Docker Desktop, a log jest w run/backup/cron.log. Zmiana hasła w .env nie zmienia hasła już utworzonej roli PostgreSQL.

Szczegóły techniczne i reguły rozwoju znajdują się w [CONTEXT.md](CONTEXT.md) i [AGENTS.md](AGENTS.md).

Po próbie wysłania aplikacja sprawdza w tle listę zgłoszeń GCK co 30 sekund. Po trzech sprawdzeniach bez potwierdzenia dalszą weryfikację przejmuje harmonogram. Wymaga nowego numeru zgłoszenia, a zgodność ustala po
zdjęciach (SHA-256 załączników; podgląd zgłoszenia w GCK nie ma pola tablicy). Po potwierdzeniu przenosi wszystkie
zdjęcia tej sprawy z albumu źródłowego do albumu
„Parkownie Harmonia ORO AWF” i je ukrywa. macOS wymaga pełnego dostępu do
Zdjęć. Ukryte zdjęcia można znaleźć w albumie „Ukryte”. Przeniesienie wykonuje `build/archive` (podpisana aplikacja `build/GckArchive.app`; jednorazowo uruchom `make photos-access` i zezwól na pełny dostęp do Zdjęć). Gdy to zawiedzie, próbują Claude Code i Codex. Jeśli wszystkie zawiodą, panel pokazuje czerwony komunikat z przyciskiem „Ponów”. Do czasu jego kliknięcia aplikacja nie ponawia próby. Ręczne oznaczenie
sprawy jako zgłoszonej samo nie uruchamia przenoszenia.

### Jenkins po pushu

Jenkins działa w k3s. Konfiguracja serwera jest w `rancher/fleet/apps/jenkins`,
a zadania są przechowywane przez Jenkinsa. Skrypt pobiera ustawienia zadania
`cozadzban.pl`, zachowuje mechanizm skanowania gałęzi i ustawia osobne
zadanie `gck` dla repozytorium homelab z plikiem `taerar/gck/Jenkinsfile`.

Z hosta z dostępem do Jenkinsa przez Tailscale uruchom w katalogu GCK:

```sh
export JENKINS_API_TOKEN_FILE=/ścieżka/do/pliku-z-tokenem
python3 ci/configure-jenkins.py
python3 ci/configure-jenkins.py --apply
```

Domyślne konto to `sup`. Można je zmienić przez `JENKINS_API_USER`.
Jeśli klonowanie homelab wymaga autoryzacji, podaj identyfikator istniejącego
poświadczenia odczytu przez `GCK_GIT_CREDENTIALS_ID`. Testy używają
`.env.sample`, więc poświadczenia GCK i Docker Hub nie są potrzebne.
Po pushu sprawdź skan i pierwszy build pod adresem
https://jenkins.rancher.tailscale.bnowakowski.pl/job/gck/.

### Commit z Codexem lub Claude

`make codex-commit` i `make claude-commit` uruchamiają skrypty z
`utilities/` w tym katalogu. Gdy wybrany agent zawiedzie (np. limit Codexa),
skrypt przełącza się na drugi. Wygasłą sesję Claude naprawia `claude auth login`,
które skrypt proponuje sam. Dodaj wcześniej wybrane pliki przez `git add`. Codex albo Claude Code
przygotowuje komunikat dla wszystkich zmian w indeksie repozytorium, tworzy
commit i pyta o push. Przy konflikcie podczas pobierania zmian ten sam agent
próbuje go rozwiązać.


### Powiadomienia o sprawach wymagających reakcji

Aplikacja co minutę sprawdza oczekujące powiadomienia. Wysyła je, gdy nowe
auto wymaga weryfikacji, przygotowanie zgłoszenia się nie powiodło lub
panel pokazuje alert wymagający reakcji. Po potwierdzeniu przez Pushover
aplikacja zapisuje informację o dostarczeniu. Do wiadomości nie trafiają
zdjęcia, rejestracje ani adresy. Starsze konfiguracje mogą nadal używać
`PUSHOVER_TOKEN`.

### Potwierdzenie przez Apple Mail

Ustaw `GCK_APPLE_MAIL_CONFIRMATION=true` w lokalnym `.env` i zrestartuj
GCK. macOS może wymagać zezwolenia aplikacji na odczyt Apple Mail przez
Automatyzację. Adapter czyta odebrane wiadomości z folderu Przychodzące.
Potwierdzenie wymaga tematu „Nowe zgłoszenie #…”, zgodnego nadawcy, czasu
odbioru po rozpoczęciu próby oraz zgodnej rejestracji i daty zdarzenia w
treści. Wiadomość musi pasować do jednej sprawy. Sam numer GCK i godzina
odbioru nie wystarczą. Jeśli wiadomość nie zawiera tych danych, aplikacja sprawdza wskazany numer w portalu i wymaga osobnego odpowiednika dla każdego wybranego zdjęcia w tym samym zgłoszeniu. Najpierw porównuje SHA-256, a dla pozostałych załączników porównuje obraz w mniejszej rozdzielczości, aby uwzględnić zmianę rozmiaru i kompresję. Bez dopasowania nadal sprawdza historię GCK.

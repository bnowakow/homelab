# Kontekst aplikacji GCK

Projekt w repozytorium homelab, uruchamiany lokalnie na taerar. Kotlin 2.3.21, Spring Boot 4.1.3, Spring Batch 6, Spring JDBC, Flyway, PostgreSQL 18. Z projektu cozadzban pochodzą Gradle Wrapper (dystrybucja 9.9.3 dostępna lokalnie), migracja tabel Batch V19 przenumerowana na V1, konwencje Make, parametryzacji SQL, czasu, testów i konfiguracji bazy. JDK 17 wybrano spośród zainstalowanych JDK. Pominięto wdrożenie OVH, Vaadin, RSS, integracje społecznościowe i publikację obrazów.

## Integracje

- Spring Batch uruchamia kolejno odczyt, powiadomienia i przygotowanie jednego szkicu. Błąd jednego etapu nie zatrzymuje pozostałych. Transakcje importu obejmują pojedyncze zdjęcie. Zewnętrzne programy działają poza transakcją bazy.
- mac/photos.js korzysta ze słownika automatyzacji Zdjęć przez JXA. Nie usuwa ani nie przenosi oryginałów. Pobiera identyfikatory i daty, eksportuje nowe zdjęcia jako renderowany JPEG. Ponowne dodanie tego samego zasobu nie powiela rekordu. Duplikat o nowym ID jest nowym zdjęciem. Zmiana daty w Zdjęciach po imporcie nie aktualizuje rekordu.
- Worker najpierw uruchamia mac/ocr.swift (napisy i modele z tablicy bagażnika oraz tablica rejestracyjna; oba czytane z pewnością co najmniej 0,5, a tablica musi pasować do wzorca 2–3 litery i 4–5 znaków i być jedyna na zdjęciu). Gdy brakuje marki lub tablicy, zdjęcie ogląda Claude Code, potem Codex, a na końcu lokalna Ollama z OLLAMA_MODEL (domyślnie gemma3:4b, brakujący model jest pobierany przy pierwszym użyciu; Agents.kt, odpowiedź JSON). Błędy wszystkich zapisują komunikat w tabeli notice, widoczny jako czerwony pasek w panelu (notices.js). Błędy rozpoznawania mają klucz recognition, przerwanego szkicu reconcile-<id>, a archiwizacji archive-<id> (ta ostatnia czeka na „Ponów”; pętla pomija sprawy z takim komunikatem). Grupowanie zdjęć w sprawy, ręczne przenoszenie i rozdzielanie opisuje sekcja „Łączenie i rozdzielanie spraw”. Przycisk „Rozpoznaj automatycznie” (POST /queue/{id}/recognize, Recognition.kt) ponawia rozpoznanie marki i rejestracji dla do trzech zdjęć istniejącej sprawy i uzupełnia tylko puste pola.
- Archiwizacja po SENT: Portal.archivePhotos najpierw uruchamia `build/archive` (opakowanie mac/archive.sh wokół podpisanej aplikacji `build/GckArchive.app`, bo PhotoKit nadaje dostęp pakietowi aplikacji, a nie samemu programowi; jednorazowa zgoda przez `make photos-access`). Aplikacja dodaje zdjęcia do albumu „Parkownie Harmonia ORO AWF”, usuwa je z albumu źródłowego i ustawia isHidden. Kod wyjścia wraca przez plik `--result`. Ukryte zasoby są niewidoczne dla PhotoKit, więc `--verify` zwraca 5; sukces to kod 0 albo kod 5, gdy żaden identyfikator nie występuje już w albumie źródłowym (JXA, movedOut()). Dopiero gdy to zawiedzie, łańcuch agentów (Claude, potem Codex) próbuje ponownie z poleceniem `build/archive`.
- Panel wyświetla czas Europe/Warsaw. Baza używa timestamptz. Data formularza pochodzi z najwcześniejszego wybranego zdjęcia. Ręczna zmiana godziny nie modyfikuje metadanych. Numer rewizji chroni przed zatwierdzeniem nieaktualnego widoku.
- mac/draft.py importuje bezpośrednio `wspolne/skills/archiwizuj-zgloszenia-gck/scripts/refresh_gck.py` z sąsiedniego checkoutu. Używa open_portal, read_credentials, navigate, submit_login, open_report_list i check_page. W tym procesie SECRETS wskazuje lokalny .env. Sesja archiwum pozostaje bez zmian. Zmianę współdzielonego modułu sprawdź przed uruchomieniem. Ekran podglądu zgłoszenia w GCK nie ma pola numeru rejestracyjnego, więc potwierdzenie i rozstrzyganie przerwanych szkiców opiera się na zgodności SHA-256 załączników (portal zwraca wgrane bajty bez zmian), a nie na tablicy. `draft.py --reconcile` czyta historię GCK od draft_at (migracja V8).
- Formularz sprawdzony 13.12.2026 w zalogowanym Chrome. Ścieżka kategorii /mcity/incidents/category, formularz /mcity/incidents/add-problem/category.107. Przy zmianie adresu formularza adapter przerywa pracę. Pełny przebieg z rzeczywistymi załącznikami wymaga weryfikacji. Nie ma połączenia z interaktywną sesją ChatGPT. Automatyzacja pulpitu działa lokalnie przez JXA i Playwright.

## Łączenie i rozdzielanie spraw

- Import (`Worker.save`) dołącza zdjęcie do sprawy REVIEW, gdy: (1) zgodna niepusta tablica, zgodne lub brakujące marki i odstęp do 10 minut od początku sprawy; (2) brakuje co najmniej jednej tablicy, a sprawa ma zdjęcie z tego samego dnia oddalone o najwyżej 30 sekund i 25 m GPS i jest najwyżej 90 sekund od początku sprawy (sprzeczne marki wykluczają); (3) reguła „auto stoi w miejscu” (`nearbyParking`): to samo miejsce w promieniu 25 m, ten sam dzień, do 60 minut między zdjęciami, ta sama znana marka, a tablice zgodne lub jedna pusta. Kandydatów szuka się w oknie 60 minut od początku sprawy.
- Po każdym imporcie `mergeReview()` łączy sprawy REVIEW spełniające te same reguły (zdjęcie z GPS potrafi dotrzeć później niż pierwsze ujęcie). Przeżywa starsza sprawa, marka (razem z `brand_source`) i rejestracja przechodzą na nią, jeśli były puste, a ukrycie tymczasowe przechodzi, jeśli sprawa nie była ukryta.
- Człowiek przenosi zdjęcia akcją MOVE (wybrane zdjęcia do istniejącej sprawy albo do nowej) albo rozdziela sprawę akcją SPLIT. Pojedyncze zdjęcie należy do jednej sprawy.
- SPLIT (przycisk „Rozdziel na dwie sprawy”, sprawa REVIEW z co najmniej dwoma zdjęciami): okno `#split-modal` na całą szerokość ekranu pokazuje karty zdjęć z wyborem „Zostaje w #N” lub „Nowa sprawa”, a kliknięcie zdjęcia otwiera nad nim `#split-zoom` z tym samym wyborem (`setSide` w panel.js synchronizuje kartę, powiększenie i podsumowanie). W każdej sprawie musi zostać co najmniej jedno zdjęcie i wszystkie muszą należeć do rozdzielanej sprawy, inaczej akcja kończy się konfliktem.
- SPLIT tworzy nową sprawę REVIEW bez marki i rejestracji. W sprawie, która została, czyści rejestrację (w REVIEW zawsze pochodzi z rozpoznawania) i markę `AUTO`; marka `MANUAL` zostaje. Po zatwierdzeniu transakcji `Recognizer.kt` kolejkuje w tle (jeden wątek, po jednej sprawie) ponowne rozpoznanie obu spraw z ich własnych zdjęć przez `Worker.recognizeIncident`; błąd daje zwykły komunikat `recognition`. `Panel` dostaje `Recognizer` przez konstruktor (drugi konstruktor bez niego służy testom).
- Każdą parę (zdjęcie zostające, zdjęcie przeniesione) SPLIT zapisuje w `merge_block` (V11, `asset_a < asset_b`, bez kluczy obcych). `mergeReview()` nie łączy dwóch spraw, które zawierają taką parę, także gdy zdjęcia trafiły do nich przez wcześniejsze scalenia.

## Dane GPS

V4 dodaje do photo opcjonalną parę latitude i longitude. Odczyt przez właściwość location w Zdjęciach korzysta z identyfikatora zasobu, a nie z czasu modyfikacji pliku. Synchronizacja uzupełnia wyłącznie brakujące pary. Zmiana grupowania przenosi zdjęcie razem ze współrzędnymi. Aplikacja nie wysyła osobno tych danych do usług mapowych ani do Pushover. Załącznik pozostaje niezmieniony i może zawierać metadane.

POST /queue/{id}/bay-hint przyjmuje wybrane identyfikatory zdjęć. Każde potwierdzone parkowanie z READY, OPENING, DRAFT, ERROR lub SENT wnosi jeden punkt z median szerokości i długości. Większość punktów sprawy musi mieścić się w promieniu 15 m od jej mediany. W promieniu 25 m głosuje do pięciu najbliższych spraw. Najbliższa zatoka potrzebuje minimum trzech głosów i co najmniej 80% poparcia. Konkurencyjna zatoka w odległości różniącej się od najbliższej o najwyżej 5 m blokuje sugestię. Powrót do REVIEW wycofuje przykład z historii.

## Podgląd rejestracji

GET /plate-regions analizuje JPEG z bazy przez lokalne Apple Vision w trybie --regions. Współrzędne są znormalizowane względem lewego górnego rogu po uwzględnieniu orientacji EXIF. Pamięć procesu przechowuje do 128 wyników OCR. Panel dopasowuje kandydatów do numeru z tolerancją jednego błędu, a odczyt zawierający cały numer z dodatkowymi znakami (np. litery z niebieskiego pasa UE) też jest przyjmowany. Rysuje wycinek w canvas z pełnego zdjęcia. Wycinek nie trafia do bazy ani do GCK. Pole zbliżenia ma stałą wysokość 200 px, więc karta sprawy nie zmienia wysokości po wyszukaniu. W localStorage zapisują się tylko preferencja gck.theme oraz filtry listy spraw gck.filters (JSON status i brand; loadFilters w overview.js zwraca REVIEW, gdy nie ma poprawnego zapisu, a zapisany pusty status oznacza „wszystkie”; przycisk #show-all czyści oba filtry). Numer jest w bazie zawsze bez spacji (tak działa porównywanie przy łączeniu spraw); formatPlate (plate.js) dodaje spację po 2–3 literowym prefiksie powiatu wyłącznie przy wyświetlaniu („GTC 50180”).

## Panel i endpointy

Panel to statyczne pliki (index.html, kolejka.html, panel.js, queue.js, overview.js, cycles.js, duration.js, notices.js, plate.js, validation.js, style.css) serwowane przez tę samą aplikację na 127.0.0.1:8876. Filtr `LocalOnly` wymaga nagłówka Host, a dla zapisów także Origin.

- Podgląd zdjęcia: kliknięcie zdjęcia w sprawie otwiera `#photo-modal` (`openPhoto` w panel.js) z dużym zdjęciem i mapą zatok z szablonu `#bay-map`. Kliknięcie zatoki ustawia ją w liście sprawy i zamyka okno, tak samo jak kliknięcie poza oknem, Esc i ×. W sprawach innych niż REVIEW okno pokazuje samo zdjęcie. Obok nagłówka „Sprawa #N” `copyButton` kopiuje ten napis do schowka.
- Filtry: `#status-filter` (statusy i `HIDDEN`, patrz „Ukrycie tymczasowe”) oraz `#brand-filter` działają razem na kartach `data-state`, `data-brand` i `data-temp-hidden`. `brandKind(row)` w overview.js zwraca `EMPTY` (brak marki: „Do uzupełnienia”), `MANUAL` („Poprawione ręcznie”) lub `AUTO` („Automatyczna propozycja”) z `brandSource` (kolumna `brand_source`). BRAND i READY ustawiają `MANUAL` tylko wtedy, gdy marka faktycznie się zmieniła. Starsze sprawy mają `AUTO`.
- Harmonogram na obu stronach: odliczania importu i archiwizacji, `ready-eta` (za ile wyślą się wszystkie gotowe) oraz `next-report` (następna automatyczna wysyłka lub powód oczekiwania).

| Endpoint | Działanie |
| --- | --- |
| GET /queue | Aktywne sprawy ze zdjęciami, zatoki i domyślne ustawienia formularza; pola `brandSource` i `hiddenReason` |
| GET /queue/status | Lekka lista dla kolejki (pozycja, blockedUntil, failureStage, `brandSource`, `hiddenReason`) |
| POST /queue/{id} | Decyzja z numerem rewizji. Akcje: BRAND, MOVE, SPLIT, READY, HIDE, UNHIDE, SENT, RETRY, REVIEW, SKIP. Nieaktualna rewizja lub niedozwolony stan daje 409 |
| POST /queue/{id}/recognize | Ponowne rozpoznanie marki i rejestracji (tylko puste pola) |
| POST /queue/{id}/bay-hint | Podpowiedź zatoki z GPS |
| GET /image, GET /plate-regions | JPEG z bazy i wycinki tablicy |
| GET /cycle, POST /cycle/prepare | Harmonogram i ręczne przygotowanie szkicu (zapisywane w audit_log) |
| GET /notices, POST /notices/{key}/dismiss | Czerwone komunikaty i ich zamknięcie |

## Stany

Przerwany szkic pozostaje w DRAFT (weryfikacja zapisu w GCK). Adapter czyta historię od daty zdjęć, porównuje załączniki po SHA-256 i rozpoznaje także przeskalowane lub ponownie skompresowane kopie tego samego ujęcia. Przy dopasowaniu starszego zgłoszenia wymagane są odpowiedniki wszystkich wybranych zdjęć. Aplikacja ponawia nieudany odczyt w kolejnych cyklach, a po trzech próbach pokazuje komunikat. Zamknięcie komunikatu wznawia sprawdzanie. Brak dopasowania zwraca sprawę do READY dopiero po udanym odczycie.

REVIEW → READY → OPENING → DRAFT → SENT. SKIP ukrywa pominiętą sprawę. ERROR (z failure_stage, jeśli znany jest etap) wymaga sprawdzenia portalu i powrotu do REVIEW. Po przerwaniu procesu (restart usługi w trakcie przygotowania) OPENING wraca do READY przy kolejnym przygotowaniu, bo nic nie zostało wysłane. Sprawy w DRAFT są sprawdzane niezależnie od kolejki. Odstęp przed następną próbą liczy się od najpóźniejszego przygotowania szkicu lub potwierdzenia wysyłki. Aplikacja sama klika „Zgłoś” po uzupełnieniu formularza i potwierdza wysyłkę odczytem historii GCK; osierocony DRAFT bez procesu przeglądarki rozstrzyga reconcileInterruptedDraft: przyjęte zgłoszenie (zgodność zdjęć) daje SENT z numerem, brak daje READY, a niepowodzenie sprawdzenia daje komunikat do ręcznej decyzji. Nie wolno wywnioskować wysłania z zamknięcia karty. Automatyczny adapter uruchamia Chrome w trybie headless z osobną sesją. Widoczne okno otwiera tylko `make login-gck`. Po znalezieniu potwierdzenia adapter zapisuje plik `confirmed` i kończy pracę. Po trzech odczytach bez potwierdzenia przekazuje sprawę do weryfikacji przez harmonogram. Panel pokazuje pochodne statusy dla SENT z numerem GCK: PHOTOS (zdjęcia czekają na przeniesienie, photos_archived_at puste) i DONE (zdjęcia przeniesione i ukryte). Używaj pojedynczej instancji aplikacji.

### Ukrycie tymczasowe

To nie jest osobny stan. Sprawa w REVIEW z niepustym `hidden_reason` (i `hidden_at`) jest ukryta tymczasowo. Akcje HIDE (wymaga powodu, 1–200 znaków, tylko dla widocznej sprawy REVIEW) i UNHIDE zmieniają tylko te pola i rewizję. „Potwierdź i przygotuj szkic” (READY) zawsze czyści ukrycie i wraca do zwykłego przebiegu; wpis audytu ma wtedy `unhid=true`. Przy łączeniu spraw (mergeReview) ukrycie przechodzi na sprawę, która przeżywa. Front-end: karta ma `data-temp-hidden`, a `matchesStatus(filter, state, tempHidden)` w overview.js pokazuje ukryte sprawy wyłącznie pod filtrem `HIDDEN` („Ukryte tymczasowo”), a w pozostałych filtrach i kafelkach ich nie liczy. Powód widać na karcie (panel i kolejka).

### Dziennik zdarzeń (audit_log)

Tabela `audit_log` (V10): `id`, `at` (UTC), `action`, `incident_id` (bez klucza obcego, więc historia przeżywa scalenie lub usunięcie sprawy), `details` jsonb. Zapisuje ją funkcja `audit(db, action, incident, details)` (Audit.kt) w tej samej transakcji co zmiana. Rejestrowane akcje użytkownika: `incident.brand`, `incident.move`, `incident.split`, `incident.split` (details: `new`, `photos`, `stayed`), `incident.confirm` (READY), `incident.hide`, `incident.unhide`, `incident.mark_sent`, `incident.retry`, `incident.back_to_review`, `incident.skip`, `incident.recognize`, `notice.dismiss` i `cycle.prepare_now`. Nieudane (odrzucone) próby nie są zapisywane. Odczyty i podpowiedź zatoki (`/bay-hint`) nie są rejestrowane. W `details` są tylko dane potrzebne do zrozumienia akcji (poprzedni stan, marka, zatoka, budynek, liczba zdjęć, powód ukrycia), nigdy numer rejestracyjny, adres korespondencyjny ani zdjęcia. Dziennika na razie nie pokazuje żaden ekran ani endpoint. Nowa akcja użytkownika musi wywołać `audit()`.

## Korekty i limit GCK

- BRAND aktualizuje tylko markę, `brand_source` (na `MANUAL`, jeśli marka się zmieniła) i rewizję sprawy w REVIEW. Przy starcie opcjonalny prywatny plik `run/brand-corrections.json` zawiera tablicę obiektów z id, asset i brand. Korekta uzupełnia tylko pustą markę, po zgodności identyfikatora sprawy i przynależności zdjęcia. Nie dodawaj tego pliku do repozytorium.
- Migracje: V7 tabela notice, V8 draft_at, V9 brand_source (AUTO lub MANUAL: ręczna korekta marki; MANUAL ustawia tylko faktyczna zmiana marki), V10 hidden_reason/hidden_at i tabela audit_log, V11 merge_block (pary zdjęć rozdzielone przez użytkownika). V3 dodaje sent_at. Historyczne SENT otrzymują czas migracji z powodu braku dokładnej wcześniejszej daty. Nowe SENT zapisują czas potwierdzenia z zegara bazy.
- Harmonogram: godzinna praca Spring Batch (import, powiadomienia, przygotowanie) oraz osobny zegar co minutę (`Clock.prepareWhenDue` → `Portal.prepareIfDue`), który przygotowuje następną sprawę READY zaraz po upływie limitu, o ile nie ma szkicu DRAFT ani aktywnego procesu przeglądarki. `Portal.waitingReason()` podaje powód, dla którego nic nie ruszy (otwarty szkic, brak READY, ile minut do końca limitu); korzysta z niego przycisk „Wyślij do GCK teraz”. `readyDoneAt()` szacuje, kiedy wyślą się wszystkie sprawy READY: pierwsza najwcześniej po limicie od ostatniego `sent_at`, każda następna po kolejnym odstępie, a otwarty szkic liczy się jak wysłany teraz. GET /cycle zwraca `pending`, `waiting`, `readyCount` i `readyDone`; panel formatuje czas względny w duration.js („za 2 dni i 3 godziny”). `prepare()` jest synchronizowane, więc zegar, przycisk i cykl godzinny nie otworzą dwóch szkiców.
- Portal.claim sprawdza GCK_MIN_INTERVAL_MINUTES w tym samym zapytaniu, które rezerwuje szkic. Po zalogowaniu adapter odczytuje daty najnowszych zgłoszeń dostępnym modułem archiwizacji. Kod wyjścia 75 zwraca oczekujący szkic do READY. Nie powtarzaj próby w tym samym cyklu.

## Backupy bazy

`mac/pg-backup.sh` (`make docker-pg-backup`) zapisuje `pg_dump -Fc` do `run/backup/gck.dump` przez plik tymczasowy, sprawdza go `pg_restore -l` i dopiero wtedy podmienia poprzedni. Obok powstaje `gck-monthly.dump` jako klon APFS (`cp -c`; logrotate nie obraca plików z twardymi dowiązaniami). `mac/pg-backup-rotate.sh` (`make docker-pg-backup-rotate`, to uruchamia cron) wymusza rotację dziennego pliku (31 kopii `gck.dump-RRRRMMDD`), a miesięczny rotuje logrotate sam przy zmianie miesiąca (12 kopii `-RRRRMM`). Konfiguracje szablonowe `mac/logrotate-pg-backup-*.conf` zapisuje `make install-pg-backup-logrotate` do `run/backup` (ścieżka podstawiana, bez sudo i bez plików poza projektem). `make install-pg-backup-cron` ustawia w crontabie użytkownika wpis ze znacznikiem `gck-pg-backup` (domyślnie 02:30). Zrzuty zawierają zdjęcia i dane osobowe: `run/` jest w .gitignore i nie wolno ich commitować.

## Narzędzia

`utilities/codex-commit.sh` i `claude-commit.sh` (cele `make codex-commit` i `make claude-commit`) tworzą commit ze zmian w indeksie. Wybrany agent przygotowuje komunikat, a przy jego awarii skrypt przełącza się na drugiego. Wygasłą sesję Claude rozpoznaje i proponuje `claude auth login`. To osobne kopie skryptu z korzenia homelab, więc zmianę wprowadzaj w obu miejscach.

## Zatoki

Źródło stanowi `/Users/sup/code/cozadzban_non-public/01-zazalenie-do-wojewody/dokumenty/zatoki-opacka.md`. Adresy w Panel.kt pochodzą z 13.12.2026. Tło opacka.svg i położenie znaczników w style.css pochodzą z zatoki-opacka.html w tym samym katalogu. Po zmianie planu sprawdź współrzędne w układzie 1040 × 1230. Panel wiąże znaczniki z numerem zatoki w danych /queue.

| Zatoka | Opacka | Rozróżnienie |
| --- | --- | --- |
| 1 | 33 | Zawsze 33, bez wyboru 31 |
| 2 | 35 | |
| 3 | 37 | |
| 4 | 21 | |
| 5 | 19 | Od wschodu |
| 6 | 19 | Od południa |

## Log przebiegu w GCK

`run/gck-verification.log` zapisuje dla szkicu, sprawdzania historii i logowania: numer sprawy, czas każdego etapu, status i ścieżkę odpowiedzi portalu (bez parametrów), wynik kliknięcia wysyłki, próby potwierdzenia oraz operację i limit czasu przy błędzie. Numer sprawy przy sprawdzaniu historii pojawia się po restarcie usługi.

Portal bywa bardzo wolny, więc `draft.py` czeka na strony do 90 s, a na załączniki do 180 s. Aplikacja daje przygotowaniu szkicu 15 minut, a sprawdzaniu historii 30 minut.

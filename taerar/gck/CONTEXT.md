# Kontekst aplikacji GCK

Projekt w repozytorium homelab, uruchamiany lokalnie na taerar. Kotlin 2.3.21, Spring Boot 4.1.3, Spring Batch 6, Spring JDBC, Flyway, PostgreSQL 18. Z projektu cozadzban pochodzą Gradle Wrapper (dystrybucja 9.9.3 dostępna lokalnie), migracja tabel Batch V19 przenumerowana na V1, konwencje Make, parametryzacji SQL, czasu, testów i konfiguracji bazy. JDK 17 wybrano spośród zainstalowanych JDK. Pominięto wdrożenie OVH, Vaadin, RSS, integracje społecznościowe i publikację obrazów.

## Integracje

- Spring Batch uruchamia kolejno odczyt, powiadomienia i przygotowanie jednego szkicu. Błąd jednego etapu nie zatrzymuje pozostałych. Transakcje importu obejmują pojedyncze zdjęcie. Zewnętrzne programy działają poza transakcją bazy.
- mac/photos.js korzysta ze słownika automatyzacji Zdjęć przez JXA. Nie usuwa ani nie przenosi oryginałów. Pobiera identyfikatory i daty, eksportuje nowe zdjęcia jako renderowany JPEG. Ponowne dodanie tego samego zasobu nie powiela rekordu. Duplikat o nowym ID jest nowym zdjęciem. Zmiana daty w Zdjęciach po imporcie nie aktualizuje rekordu.
- Worker analizuje pomniejszony obraz przez lokalne API Ollama. Przy brakach mac/ocr.swift próbuje odczytać napisy. Zgodna niepusta tablica, zgodne lub brakujące marki i do 10 minut od początku otwartej sprawy pozwalają połączyć zdjęcia. Brak tablicy tworzy osobną sprawę. Człowiek może przenieść zdjęcia. Pojedyncze zdjęcie należy do jednej sprawy.
- Panel wyświetla czas Europe/Warsaw. Baza używa timestamptz. Data formularza pochodzi z najwcześniejszego wybranego zdjęcia. Ręczna zmiana godziny nie modyfikuje metadanych. Numer rewizji chroni przed zatwierdzeniem nieaktualnego widoku.
- mac/draft.py importuje bezpośrednio `wspolne/skills/archiwizuj-zgloszenia-gck/scripts/refresh_gck.py` z sąsiedniego checkoutu. Używa open_portal, read_credentials, navigate, submit_login, open_report_list i check_page. W tym procesie SECRETS wskazuje lokalny .env. Sesja archiwum pozostaje bez zmian. Zmianę współdzielonego modułu sprawdź przed uruchomieniem.
- Formularz sprawdzony 13.12.2026 w zalogowanym Chrome. Ścieżka kategorii /mcity/incidents/category, formularz /mcity/incidents/add-problem/category.107. Przy zmianie adresu formularza adapter przerywa pracę. Pełny przebieg z rzeczywistymi załącznikami wymaga weryfikacji. Nie ma połączenia z interaktywną sesją ChatGPT. Automatyzacja pulpitu działa lokalnie przez JXA i Playwright.

## Stany

REVIEW → READY → OPENING → DRAFT → SENT. SKIP ukrywa pominiętą sprawę. ERROR wymaga sprawdzenia portalu i powrotu do REVIEW. Po przerwaniu procesu OPENING przechodzi w ERROR przy kolejnym cyklu. DRAFT blokuje kolejne szkice. SENT jest ręcznym potwierdzeniem. Nie wolno wywnioskować wysłania z zamknięcia karty. Używaj pojedynczej instancji aplikacji.

## Korekty i limit GCK

- BRAND aktualizuje tylko markę i rewizję sprawy w REVIEW. Przy starcie opcjonalny prywatny plik `run/brand-corrections.json` zawiera tablicę obiektów z id, asset i brand. Korekta uzupełnia tylko pustą markę, po zgodności identyfikatora sprawy i przynależności zdjęcia. Nie dodawaj tego pliku do repozytorium.
- Migracja V3 dodaje sent_at. Historyczne SENT otrzymują czas migracji z powodu braku dokładnej wcześniejszej daty. Nowe SENT zapisują czas potwierdzenia z zegara bazy.
- Portal.claim sprawdza GCK_MIN_INTERVAL_MINUTES w tym samym zapytaniu, które rezerwuje szkic. Po zalogowaniu adapter odczytuje daty najnowszych zgłoszeń dostępnym modułem archiwizacji. Kod wyjścia 75 zwraca oczekujący szkic do READY. Nie powtarzaj próby w tym samym cyklu.

## Zatoki

Źródło stanowi `/Users/sup/code/cozadzban_non-public/01-zazalenie-do-wojewody/dokumenty/zatoki-opacka.md`. Adresy w Panel.kt pochodzą z 13.12.2026. Tło opacka.svg i położenie znaczników w style.css pochodzą z zatoki-opacka.html w tym samym katalogu. Po zmianie planu sprawdź współrzędne w układzie 1040 × 1230. Panel wiąże znaczniki z numerem zatoki w danych /queue.

| Zatoka | Opacka | Rozróżnienie |
| --- | --- | --- |
| 1 | 33 lub 31 | Wybiera użytkownik |
| 2 | 35 | |
| 3 | 37 | |
| 4 | 21 | |
| 5 | 19 | Od wschodu |
| 6 | 19 | Od południa |

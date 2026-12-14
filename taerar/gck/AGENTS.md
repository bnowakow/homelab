# GCK

Przeczytaj README.md i CONTEXT.md. Obowiązują również instrukcje homelab.

- Po zmianach uruchom make test na Macu. Jeśli środowisko blokuje Dockera lub Gradle, opisz zakres faktycznie przeprowadzonych testów.
- Używaj Spring JDBC z nazwanymi parametrami. DDL tylko przez nowe migracje Flyway V<numer>__opis.sql. Nie modyfikuj zastosowanych migracji.
- Przechowuj chwile w UTC, prezentuj w Europe/Warsaw. Rozdziel czas wykonania zdjęcia, obserwacji i zgłoszenia.
- Nie umieszczaj w Git ani logach danych logowania, zdjęć, tablic, adresu korespondencyjnego, sesji i zrzutów bazy. Nie kopiuj zawartości prywatnego archiwum.
- Każda nowa akcja użytkownika w panelu zapisuje wpis przez `audit()` (Audit.kt) w tej samej transakcji. Bez numerów rejestracyjnych, adresu i zdjęć w `details`.
- Zachowaj kontrolę pochodzenia formularza w module logowania. Testy automatyczne nie mogą wysyłać prawdziwych zgłoszeń ani załączników. Aplikacja klika „Zgłoś” sama, ale dopiero po sprawdzeniu pochodzenia formularza i potwierdzeniu załączników, a wysyłkę potwierdza odczytem historii GCK; sprawę oznaczoną ręcznie jako zgłoszoną wolno ustawić tylko po przyjęciu przez GCK.

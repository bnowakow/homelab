# Faktura za 128 GB RAM ECC do NAS-a

## Dotychczasowe wyszukiwanie

13 grudnia 2026 r. przeszukano wszystkie skrzynki dostępne w Apple Mail. Nie znaleziono faktury ani potwierdzenia zakupu odpowiadającego pamięci w NAS-ie. Sprawdzono m.in. ECC, RDIMM, UDIMM, DDR4, pojemności 128 GB i 32 GB, zapis 4x32 oraz połączenia ECC z „faktura” i „zamówienie”. Pojawiło się potwierdzenie zakupu procesora Ryzen 5 PRO 4650G i wiadomości o innych komputerach. Producent, konfiguracja modułów i numery części pozostają do ustalenia.

## Zadanie dla Codexa na serwerze

1. Na fizycznym hoście NAS odczytaj inwentarz pamięci. W TrueNAS SCALE lub Linuksie użyj `sudo dmidecode -t 16 -t 17`. Odczyt z maszyny wirtualnej może pokazywać dane wirtualne.
2. Dla każdego obsadzonego slotu zapisz producenta, dokładne pole `Part Number`, pojemność i oznaczenie slotu. Podaj typ, szybkość i informację o ECC, jeśli są dostępne. Jeśli firmware nie podaje modelu, sprawdź SPD lub etykietę, jeśli masz do nich dostęp. Nie zgaduj modelu. Numery seryjne są zbędne.
3. Uzupełnij sekcję poniżej w tym samym pliku. Podaj każdy unikatowy numer części w oryginalnej pisowni, liczbę takich modułów i źródło odczytu.

## Odczyt z NAS-a

Do uzupełnienia po odczycie z fizycznego hosta.

## Ponowne wyszukiwanie w Apple Mail

Przeszukaj wszystkie skrzynki po pełnym numerze części, jego charakterystycznym fragmencie oraz nazwie producenta z pojemnością pojedynczego modułu. Powiąż znalezione zamówienie z fakturą po sprzedawcy, dacie i numerze zamówienia. Jeśli faktura jest w PDF, sprawdź pozycję na fakturze.

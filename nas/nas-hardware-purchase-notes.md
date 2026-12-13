# Zakupy i identyfikacja sprzętu NAS-a

Zbiorczy [inwentarz serwerów do sprzedaży](server-hardware-inventory-for-selling.md) jest tworzony przez playbook i skrypt w `ansible/`. Ten dokument zachowuje szczegóły identyfikacji NAS-a oraz tropy dotyczące faktur. [Instrukcja wyszukiwania faktur w Apple Mail](ansible/skills/find-hardware-invoices/SKILL.md) zapisuje prywatne kopie wyłącznie w ignorowanym przez Git katalogu `nas/invoices/`.

## Dotychczasowe wyszukiwanie

13 grudnia 2026 r. przeszukano wszystkie skrzynki dostępne w Apple Mail. Nie znaleziono faktury ani potwierdzenia zakupu odpowiadającego pamięci w NAS-ie. Sprawdzono m.in. ECC, RDIMM, UDIMM, DDR4, pojemności 128 GB i 32 GB, zapis 4x32 oraz połączenia ECC z „faktura” i „zamówienie”. Pojawiło się potwierdzenie zakupu procesora Ryzen 5 PRO 4650G i wiadomości o innych komputerach. Producent, konfiguracja modułów i numery części zostały później odczytane z SPD poniżej, lecz faktura nadal nie jest ustalona.

## Odczyt sprzętu z fizycznego NAS-a

Odczyt 13 grudnia 2026 r. na hoście `nas`. Źródła: `/sys/class/dmi/id`, `lscpu`, `/sys/devices/system/edac/mc`, `decode-dimms` (SPD przez sterownik `ee1004`), `lspci -nnk`, `lspci -t` i `lsblk -b -d`. Są to urządzenia widoczne dla systemu; nie jest to oględziny obudowy. Nie zapisano numerów seryjnych.

### Płyta, procesor i firmware

| Część | Odczyt | Źródło |
| --- | --- | --- |
| Płyta główna | ASUSTeK COMPUTER INC. **Pro WS X570-ACE**, rewizja płyty według DMI `Rev X.0x` | DMI `board_vendor`, `board_name`, `board_version` |
| Procesor | **AMD Ryzen 5 PRO 4655G with Radeon Graphics**, 1 gniazdo, 6 rdzeni, 12 wątków | `lscpu` |
| BIOS | American Megatrends Inc., wersja **5002**, data **13 stycznia 2025 r.** | DMI `bios_vendor`, `bios_version`, `bios_date` |
| Obudowa | DMI podaje tylko ogólne `chassis_type=3` i `chassis_vendor=Default string`; model obudowy nieustalony | DMI |

Potwierdzenie zakupu wspomniane wyżej dotyczy **Ryzen 5 PRO 4650G**, natomiast obecnie zainstalowany procesor zgłasza się jako **4655G**. Nie należy utożsamiać tych dwóch modeli bez dodatkowego dowodu.

### Pamięć RAM

SPD wykrywa **cztery fizyczne moduły Micron Technology `18ASF4G72AZ-3G2F1`**, każdy po **32768 MB (32 GiB)**. Wszystkie cztery mają ten sam numer części, są typu **DDR4 UDIMM**, mają po **2 rangi**, magistralę **64 + 8 bitów (ECC)**, znamionowe **1,2 V** i maksymalną szybkość z SPD **3200 MT/s (PC4-25600)**. SPD podaje dla wszystkich tydzień produkcji **2022-W36**. `3200 MT/s` jest parametrem modułu, nie potwierdzoną szybkością pracy ustawioną przez BIOS.

| Adres EEPROM SPD | Producent | `Part Number` | Pojemność | Typ i ECC |
| --- | --- | --- | ---: | --- |
| `0-0050` | Micron Technology | `18ASF4G72AZ-3G2F1` | 32 GiB | DDR4 UDIMM, 2 rangi, 64 + 8 bitów |
| `0-0051` | Micron Technology | `18ASF4G72AZ-3G2F1` | 32 GiB | DDR4 UDIMM, 2 rangi, 64 + 8 bitów |
| `0-0052` | Micron Technology | `18ASF4G72AZ-3G2F1` | 32 GiB | DDR4 UDIMM, 2 rangi, 64 + 8 bitów |
| `0-0053` | Micron Technology | `18ASF4G72AZ-3G2F1` | 32 GiB | DDR4 UDIMM, 2 rangi, 64 + 8 bitów |

Kontroler EDAC niezależnie zgłasza **131072 MiB (128 GiB)**, cztery wiersze `csrow0`–`csrow3` po 32768 MiB i osiem wpisów `rank0`–`rank7` w trybie korekcji **SECDED**. To potwierdza, że system używa ECC. `decode-dimms` nazywa adresy EEPROM „bank 1”–„bank 4”, ale zaznacza to jako zgadywanie; dokładnych oznaczeń slotów płyty nie ustalono. `dmidecode` w tej sesji nie mógł odczytać tabel SMBIOS (`Permission denied` dla `/sys/firmware/dmi/tables/smbios_entry_point`, brak dostępu do `/dev/mem`).

### Karty PCIe i kontrolery

| Urządzenie | Identyfikacja z `lspci -nnk` | Adres PCI |
| --- | --- | --- |
| Kontroler SAS / HBA | **Broadcom / LSI SAS 9300-16i**, subsystem `1000:3130`; dwa układy SAS3008 `1000:0097` za przełącznikiem PCIe **PLX PEX 8724** `10b5:8724`. Topologia wskazuje jedną kartę z dwoma kontrolerami; liczba fizycznych kart wymaga oględzin. Sterownik `mpt3sas`. | `03:00.0`, `05:00.0`; przełącznik `01:00.0`, `02:00.0`, `02:08.0`, `02:09.0` |
| Karta graficzna | **ZOTAC GeForce GT 710** (NVIDIA GK208B), `10de:128b`, subsystem `19da:7326`; osobna funkcja audio HDMI/DP. | `08:00.0`, audio `08:00.1` |
| Karta graficzna | **NVIDIA NVS 300** (GT218), `10de:10d8`, subsystem `10de:0863`; osobna funkcja audio. | `0b:00.0`, audio `0b:00.1` |
| Karta sieciowa 10 GbE | **ASUS XG-C100F SFP+** z kontrolerem Aquantia AQC100 `1d6a:00b1`, subsystem `1043:874a`; sterownik `atlantic`. | `0f:00.0` |

System widzi też kontrolery sieciowe **Intel I211 1 GbE** (`09:00.0`, `8086:1539`, sterownik `igb`) i **Realtek RTL8111/8168 1 GbE** (`0a:00.1`, `10ec:8168`, sterownik `r8169`). Funkcje Realtek na `0a:00.*` obejmują również RealManage BMC, UART, EHCI USB i IPMI. Są także kontrolery SATA AHCI i USB 3.x AMD. Sam odczyt PCI nie potwierdza, czy każdy z tych kontrolerów jest na płycie głównej, czy na osobnej karcie; nie liczono mostków AMD jako osobnych kart.

### Dyski widoczne dla systemu

`lsblk` pokazuje **13 fizycznych dysków**: sześć około 8 TB, pięć około 4 TB i dwa SSD. Nazwy `/dev/sdX` opisują stan z dnia odczytu i mogą się zmienić.

| Model zgłaszany przez dysk | Liczba | Pojemność na sztukę | Transport w `lsblk` |
| --- | ---: | ---: | --- |
| Seagate `ST8000VN004-3CP101` | 1 | 8 TB | SAS |
| Seagate `ST8000NE001` | 1 | 8 TB | SAS |
| Seagate `ST8000NM017B-2TJ103` | 1 | 8 TB | SAS |
| Seagate `ST8000NM012A-2KE131` | 3 | 8 TB | 1 × SAS, 2 × SATA |
| HGST `HDN726040ALE614` | 4 | 4 TB | SAS |
| Toshiba `MG04ACA400NY` | 1 | 4 TB | SAS |
| `SSDPR-CX400-256-G2` | 1 | 256 GB | SATA |
| Samsung `SSD 750 EVO 250GB` | 1 | 250 GB | SATA |

`lsblk` pokazuje ponadto `zd0` o pojemności 100 GiB; to wirtualne urządzenie blokowe ZFS, nie dodatkowy fizyczny dysk. `lsusb`/sysfs pokazuje jedynie kontrolery USB hosta, bez zidentyfikowanych urządzeń zewnętrznych. Model zasilacza, chłodzenia i samej obudowy nie jest dostępny z tych odczytów.

## Ewentualne potwierdzenie slotów i szybkości pracy RAM

Jeśli potrzebne są oznaczenia fizycznych slotów i szybkość ustawiona przez BIOS, na hoście poza ograniczoną sesją Codexa uruchom `sudo dmidecode -t 16 -t 17`. Pole `Part Number` można porównać z odczytem SPD powyżej. Nie zapisuj numerów seryjnych.

## Ponowne wyszukiwanie w Apple Mail

Przeszukaj wszystkie skrzynki po pełnym numerze **`18ASF4G72AZ-3G2F1`**, po fragmencie **`18ASF4G72AZ`** oraz po kombinacji **Micron 32 GB ECC UDIMM DDR4**. Szukaj zakupu czterech takich modułów, prawdopodobnie wyprodukowanych nie wcześniej niż w tygodniu 2022-W36. Powiąż znalezione zamówienie z fakturą po sprzedawcy, dacie i numerze zamówienia. Jeśli faktura jest w PDF, sprawdź pozycję na fakturze.

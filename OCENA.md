# Ocena repozytorium `cra-controls` — wymiar naukowy i komercyjny

> Dokument ten stanowi ocenę repozytorium pod kątem przydatności naukowej oraz
> potencjału komercyjnego. Nie jest oceną zgodności z przepisami i nie zastępuje
> konsultacji prawnej.

---

## 1. Charakterystyka repozytorium

`cra-controls` to maszydalne (machine-readable) zestawienie Załączników I i II
Rozporządzenia (UE) 2024/2847 (Cyber Resilience Act) ze stabilnymi, cytowalnymi
identyfikatorami. Każdy z 38 rekordów zawiera:

- unikalny identyfikator (np. `CRA-A1-P1-02e`),
- cytat z Dziennika Urzędowego w języku angielskim i polskim,
- metadane: typ wymagania, weryfikowalność, status, źródło.

Kod jest napisany w Pythonie; katalog danych jest udostępniony jednocześnie jako
pakiet PyPI (`cra-controls`) i npm (`@cra/controls`). Eksport do formatu OSCAL
(NIST) pozwala na integrację z narzędziami GRC.

---

## 2. Ocena naukowa

### 2.1 Wartość dla badań

| Kryterium | Ocena | Uzasadnienie |
|-----------|-------|--------------|
| Identyfikowalność cytowań | ✅ wysoka | Każdy rekord ma niezmienny identyfikator i cytat weryfikowany wobec PDF Dziennika Urzędowego. Umożliwia to precyzyjne odsyłanie w publikacjach naukowych. |
| Reprodukowalność | ✅ wysoka | Eksporty są deterministyczne (UUIDv5 zamiast losowego, czas z danych a nie zegara). Testy wymuszają zgodność bajtową. |
| Transparentność metody | ✅ wysoka | `catalogue/SOURCES.md` dokumentuje metodę ekstrakcji, ryzyka resztkowe i to, co pozostaje niezweryfikowane. |
| Zakres | ⚠️ ograniczony | Obejmuje wyłącznie Załączniki I i II. Załączniki III–VIII nie są uwzględnione. |
| Mapowania CWE | ✅ wartościowe | 28 mapowań dla 13 wymagań, z uzasadnieniem braku mapowania dla wymagań procesowych. Pinowanie referencji MITRE gwarantuje spójność nazw. |
| Otwartość danych | ✅ CC-BY-4.0 | Dane katalogowe udostępnione na licencji pozwalającej na cytowanie i redystrybucję. |

### 2.2 Przydatność do badań

Repozytorium jest użyteczne dla badań z obszarów:

- **Cyberbezpieczeństwa regulacyjnego** — pozwala na systematyczne odnoszenie się do
  konkretnych punktów Aktu i ich porównywanie z innymi regulacjami (ISO 27001, NIST
  CSF, CIS Controls).
- **Inżynierii wymagań** — katalog ze stabilnymi ID może służyć jako dane wejściowe
  do analiz pokrycia wymagań (requirements traceability), studiów przeglądowych i
  systematycznych map literatury.
- **Informatyki prawniczej (legal informatics)** — struktura identyfikatorów i
  eksport OSCAL stanowią przykład formalnej reprezentacji tekstu normatywnego, użyteczny
  jako studium przypadku.
- **Analiz zgodności** — zmienna `verifiability` (automatable / manual / documentary)
  jest wstępną klasyfikacją weryfikowalności maszynowej, którą można rozwijać i
  kwestionować empirycznie.

### 2.3 Ograniczenia naukowe

- Mapa CWE pochodzi od jednego autora; nie przeszła recenzji niezależnej.
- Podział na `verifiability` jest interpretacją, nie ustalonym faktem prawnym.
- Nie są objęte Załączniki III–VIII, które zawierają m.in. wymagania dla produktów
  o podwyższonym ryzyku (Annex III) i wymagania dla oceny zgodności (Annex IV–VIII).
- Ingest scripts (skrypty ekstrakcji z HTML/PDF) nie są dostępne w repozytorium —
  utrudnia to pełną reprodukowalność procesu tworzenia katalogu.

---

## 3. Ocena komercyjna

### 3.1 Wartość rynkowa

| Kryterium | Ocena | Uzasadnienie |
|-----------|-------|--------------|
| Czas wejścia na rynek | ✅ optymalny | CRA obowiązuje od 10 grudnia 2024; ogólne stosowanie od 11 grudnia 2027. Okno 3 lat to czas masowego wdrażania narzędzi zgodności. |
| Integracja z ekosystemem | ✅ dobra | Pakiet Python (PyPI) i npm, eksport OSCAL — niski próg integracji dla dostawców narzędzi GRC, IDE, SBOM i skanerów. |
| Stabilność identyfikatorów | ✅ kluczowa zaleta | Identyfikatory nigdy nie są zmieniane ani przydzielane ponownie. Produkty klienckie mogą je wbudować bez ryzyka regresji. |
| Licencja kodu | ✅ Apache-2.0 | Zawiera klauzulę patentową — wymaganie dla adopcji korporacyjnej. |
| Licencja danych | ⚠️ CC-BY-4.0 (warunki EUR-Lex niepotwierdzone) | Wymóg atrybucji jest możliwy do spełnienia; jednak warunki ponownego użycia tekstu z EUR-Lex nie zostały jeszcze zweryfikowane — to jedyna blokada przed pierwszym publicznym wydaniem. |
| Kompletność produktu | ✅ wysoka | CLI, eksporty, schema JSON, testy, CI, release pipeline — gotowe do produkcji. |

### 3.2 Możliwe modele komercyjne

1. **Komponent open-source w narzędziach GRC/compliance** — producenci platform
   takich jak ServiceNow, Archer, Drata, Vanta mogą osadzić katalog jako warstwę
   danych referencyjnych bez budowania własnej ekstrakcji z Dziennika Urzędowego.

2. **Integracja z narzędziami SBOM/SCA** — identyfikatory `CRA-A1-P1-02a` (szyfrowanie)
   czy `CRA-A1-P1-02e` (ochrona danych w tranzycie) z mapowaniem CWE mogą być
   bezpośrednio konsumowane przez skanery bezpieczeństwa (Grype, Trivy, OWASP
   Dependency-Check) do wyjaśniania, dlaczego dana podatność jest istotna dla zgodności.

3. **Warstwa policy-as-code** — eksport OSCAL pozwala na użycie w narzędziach
   oceniających polityki (np. OpenSCAP, Compliance Operator w Kubernetes).

4. **Usługi doradcze i szkoleniowe** — cytowalne ID umożliwiają tworzenie matryc
   pokrycia (coverage matrices) i audytów luk, które można sprzedawać jako usługę
   profesjonalną.

### 3.3 Ryzyka komercyjne

| Ryzyko | Poziom | Uwaga |
|--------|--------|-------|
| Warunki EUR-Lex dla cytowanego tekstu | 🔴 blokujące | Muszą zostać wyjaśnione przed publicznym wydaniem. |
| Zasięg tylko Załączników I–II | 🟡 umiarkowane | Klienci mogą potrzebować Załączników III–VIII; dostawcy będą musieli rozbudować katalog samodzielnie lub poczekać. |
| Brak ręcznej weryfikacji 38 cytowań | 🟡 umiarkowane | SOURCES.md dokumentuje to jako jedną otwartą pozycję. Niezrobienie tego przed wydaniem naraża reputację. |
| Konkurencja ze strony organów standaryzacyjnych | 🟢 niskie | CEN/CENELEC JTC 13 pracuje nad normami zharmonizowanymi; mapowania na normy będą możliwe dopiero po ich stabilizacji. Repozytorium jest przed tą falą. |
| Przestarzałość po zmianie aktu | 🟢 niskie | Protokół identyfikatorów (brak reuse, `superseded_by`) obsługuje nowelizacje. |

---

## 4. Podsumowanie

### Naukowe

Repozytorium wyróżnia się **wysoką starannością metodologiczną**: weryfikacja bajtowa
cytowań względem PDF Dziennika Urzędowego, deterministyczne eksporty i szczera
dokumentacja tego, co nie zostało jeszcze zweryfikowane. Dla badacza to rzadka cecha
w projektach tego rodzaju. Główne ograniczenie to niepełny zakres (Załączniki III–VIII)
i brak ingest scripts w repozytorium.

**Ocena naukowa: dobra, z potencjałem rozbudowy.**

### Komercyjne

Repozytorium jest technicznie gotowe do integracji: ma stabilne API, dwa formaty
pakietu, eksport OSCAL i rygorystyczny CI. Jedyną blokadą prawną pozostają warunki
EUR-Lex — po ich wyjaśnieniu projekt może być wydany i stanowić fundament narzędzi
zgodności z CRA dla szerokiego ekosystemu.

**Ocena komercyjna: wysoka gotowość techniczna; jedna blokada prawna do usunięcia.**

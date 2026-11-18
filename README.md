# Fellowship: Domen-specifični jezik za planiranje grupnih putovanja

## 1. Motivacija
Poslednjih 4 do 5 godina, kroz studentske dane i brojna zajednička putovanja sa različitim društvima, suočili smo se sa istim organizacionim problemom: planiranje grupnog putovanja uvek se pretvori u iscrpljujuću i haotičnu debatu. Usklađivanje slobodnih dana, finansijskih budžeta, preferencija prema destinacijama, ličnih animoziteta, viznih režima i socijalnih želja ("ja idem samo ako ide X, ali neću sa Y") kroz neorganizovane četove i poruke gotovo je nemoguće svesti na zajednički imenitelj bez da neko ostane nezadovoljan. Kako se bliži kraj studija i ulazak u poslovni svet, slobodnog vremena je sve manje, a obaveza i razlika u rasporedima sve više, što organizaciju čini još težom. 

Ovaj projekat nastaje iz potrebe da se taj haos eliminiše. Umesto beskonačnih rasprava, potreban nam je alat koji omogućava da svako jasno definiše svoje uslove, a da računar automatski i bez greške pronađe presek svih želja – ili precizno objasni zašto dogovor u datom trenutku nije moguć.

## 2. Core Concept
**Fellowship** je domen-specifični jezik (`textX`) koji zamenjuje haotične dogovore u četu jednim konfiguracionim `.fellas` fajlom. Korisnici kroz deklarativnu sintaksu definišu troškove destinacija, slobodne dane, vize, socijalne veze i lične želje (poput preferiranog prevoza, trajanja i društva). 

Motor jezika automatski kombinuje i proverava sve uslove za svakog učesnika, vraćajući jasne rezultate: sve održive planove putovanja sa obračunom troškova ili preciznu dijagnostiku zašto za određene destinacije nije postignut konsenzus.

---

## 3. Primer Input-a (`trip.fellas`)

~~~text
// --- 1. Hijerarhija lokacija ---
budva is in montenegro
montenegro is in europe

brussels is in belgium
belgium is in europe

// --- 2. Detalji destinacija i troškovi ---
budva {
    type vacation
    duration allowed from 1 to 14 days
    transport bus, car
    apartman price 15 eur per person per day
    bus price 40 eur per person
    car price 25 eur per person
}

brussels {
    type adventure
    duration allowed from 3 to 10 days
    transport flight
    requires visa schengen
    apartman price 45 eur per person per day
    flight price 120 eur per person
}

// --- 3. Ljudi, socijalne veze i vize ---
ana knows marko
marko knows petar

ana partner marko
ana has visa schengen
marko has visa schengen

// Slobodni termini
ana free from 2026-07-05 to 2026-07-18
marko free from 2026-07-08 to 2026-07-22
petar free from 2026-07-07 to 2026-07-14

// --- 4. Kontekstualne preference i ograničenja ---
ana max budget 400 eur
ana wants only known people
ana wants budva in summer with partner by car for 7 days
ana refuses brussels

marko max budget 500 eur
marko wants budva in summer max 4 people
marko wants brussels in summer, winter
~~~

---

## 4. Očekivani Output (Izveštaj programa)

~~~text
====================================================================
                FELLOWSHIP - TRIP EVALUATION REPORT
====================================================================

[✔] USPEŠNE DESTINACIJE (Moguće kombinacije)
--------------------------------------------------------------------
1. DESTINACIJA: Budva (Montenegro, Europe)
   Sezona: Summer | Tip: Vacation | Prevoz: Car
   Validna grupa: [Ana, Marko] (2 osobe)
   Zajednički slobodan period: 2026-07-08 do 2026-07-18
   Izabrano trajanje: 7 dana
   
   Obračun troškova:
   * Smeštaj (7 dana × 15€ × 2 osobe) = 210 EUR
   * Prevoz (Car: 25€ × 2 osobe)         =  50 EUR
   * Ukupna cena: 260 EUR (130 EUR po osobi) -> Ispod pojedinačnih budžeta!

   Zašto ovo prolazi:
   - Ana i Marko su partneri (zadovoljen Anin uslov "with partner").
   - Svi u grupi se međusobno poznaju ("only known people").
   - Ukupna cena po osobi (130€) je u potpunosti unutar budžeta Ane (400€) i Marka (500€).

--------------------------------------------------------------------
[✘] NEUSPEŠNE DESTINACIJE (Zašto nisu uspele)
--------------------------------------------------------------------
1. DESTINACIJA: Brussels (Belgium, Europe)
   Status: Nije pronađena nijedna validna kombinacija grupe.
   
   Analiza po učesnicima:
   - ANA: Eksplicitno odbila Brisel ("ana refuses brussels").
   - MARKO: Želi Brisel, ali jedini podržani prevoz je "flight", dok Markovi uslovi i dostupnost partnera ne mogu da se usaglase sa ostalima.
====================================================================
~~~
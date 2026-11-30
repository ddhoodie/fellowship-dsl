# Fellowship: Domen-specifični jezik za planiranje grupnih putovanja

## 1. Motivacija

Poslednjih 4 do 5 godina, kroz studentske dane i brojna zajednička putovanja sa različitim društvima, suočili smo se sa istim organizacionim problemom: planiranje grupnog putovanja uvek se pretvori u iscrpljujuću i haotičnu debatu. Usklađivanje slobodnih dana, preferencija prema destinacijama, ličnih animoziteta, viznih režima i socijalnih želja ("ja idem samo ako ide X, ali neću sa Y") kroz neorganizovane četove i poruke gotovo je nemoguće svesti na zajednički imenitelj bez da neko ostane nezadovoljan. Kako se bliži kraj studija i ulazak u poslovni svet, slobodnog vremena je sve manje, a obaveza i razlika u rasporedima sve više, što organizaciju čini još težom.

Ovaj projekat nastaje iz potrebe da se taj haos eliminiše. Umesto beskonačnih rasprava, potreban nam je alat koji omogućava da svako jasno definiše svoje uslove, a da računar automatski i bez greške pronađe presek svih želja – ili precizno objasni zašto dogovor u datom trenutku nije moguć.

## 2. Osnovni koncept (Core Concept)

**Fellowship** je domen-specifični jezik (`textX`) koji zamenjuje haotične dogovore u četu jednim konfiguracionim `.fellas` fajlom. Korisnici kroz deklarativnu sintaksu grupisano po osobi definišu svoje slobodne dane, vize, socijalne veze i lične želje ili zabrane (poput preferiranog prevoza, trajanja, nivoa smeštaja i društva), dok se iz ugrađenog kataloga učitava isključivo geografska hijerarhija kontinenata, država i gradova/mesta. Podatke o smeštaju, cenama i prevozu korisnik sam istražuje i unosi za konkretno putovanje.

Motor jezika automatski kombinuje i proverava uslove učesnika (datume, vize, društvene odnose, željene destinacije, prevoz i nivo smeštaja), vraćajući održive kombinacije grupa i planova ili preciznu dijagnostiku zašto dogovor nije moguć. Cene koje korisnik unese služe kao informativni podaci; sistem ne procenjuje niti automatski obračunava ukupnu cenu putovanja.

## 3. Arhitektura sistema i ugrađeni katalog

Kako bi se smanjilo suvišno kucanje, Fellowship koristi ugrađeni geografski katalog, dok se promenljivi podaci o smeštaju i prevozu unose ručno za svako putovanje:

### 3.1 Ugrađeni referentni katalog (automatizovani podaci)

Sistem prilikom pokretanja učitava ugrađeni referentni skup podataka (lokalni JSON/SQLite/CSV ili geo-tabele) koji sadrži:

* **Isključivo lokacije i geografsku hijerarhiju:** Kontinenti sadrže države, a države sadrže gradove/mesta (npr. `budva` $\rightarrow$ Crna Gora $\rightarrow$ Evropa). Korisnik navodi naziv mesta; po potrebi ga precizira kodom države, npr. `budva_me`.

* Katalog **ne sadrži** cene, smeštaje, nivoe smeštaja, opcije prevoza, cene prevoza niti vizne zahteve. Ovi podaci se ne mogu pouzdano unapred zadati jer se brzo menjaju i zavise od načina putovanja i potreba grupe.

* **Automatska izvođenja:**

  * **Godišnja doba iz datuma:** Sezone (`spring`, `summer`, `autumn`, `winter`) automatski se izvode iz preklapajućih slobodnih termina, osim ako nisu eksplicitno ograničene.

  * **Simetrična poznanstva:** Ako `ana` navede `marko` u listi `knows`, relacija je automatski simetrična (`marko` poznaje `ana`). Relacija `partner` se tretira kao poseban blizak odnos koji takođe automatski podrazumeva `knows`.

  * **Globalna podešavanja:** Valuta se definiše jednom na nivou celog putovanja (`trip`) i koristi se za prikaz ručno unetih cena.

### 3.2 Korisničke izmene i dopune (`trip` blok)

Katalog služi samo za razrešavanje geografskih odnosa. Unutar `trip` bloka korisnik za željeno mesto unosi opis, eventualni vizni zahtev, dostupne nivoe smeštaja sa cenama i opcije prevoza sa cenama i kapacitetima. Ti podaci važe samo za konkretno putovanje; ne postoje podrazumevane cene niti override cena iz kataloga.

## 4. Sintaksa jezika (`.fellas`)

Fajl sa ekstenzijom `.fellas` sastoji se od globalnog `trip` bloka za podešavanja, nakon čega sledi po jedan `person` blok za svakog učesnika.

### 4.1 `trip` blok i definisanje mesta (`place`)

```
trip "Summer 2026" {
    currency eur

    place budva {
        description "Letovalište na crnogorskoj obali"
        requires_visa schengen

        stays {
            low { price_per_night 15 }
            mid { price_per_night 30 }
            high { price_per_night 60 }
        }

        transports {
            car { price 100 capacity 5 }
            bus { price 40 }
        }
    }

    place brussels {
        requires_visa schengen
        description "Glavni grad Belgije"
        stays {
            mid { price_per_night 45 }
            high { price_per_night 75 }
        }
        transports {
            flight { price 120 }
        }
    }
}
```

* **`currency`**: Oznaka valute za ručno unete cene u okviru putovanja (npr. `eur`, `rsd`, `usd`).

* **`place <naziv>`**: Referenca na grad/mesto iz geografskog kataloga. Katalog automatski određuje državu i kontinent.

  * **`description "tekst"`** *(opciono)*: Kratak opis mesta.

  * **`requires_visa <naziv_vize>`** *(opciono)*: Vizni zahtev za ulazak u državu/mesto. Pošto katalog ne sadrži vizne podatke, zahtev se navodi ručno kada je primenljiv. Ako je naveden, svaki član grupe mora posedovati odgovarajuću vizu.

  * **`stays { ... }`**: Jedno mesto može imati jednu ili više opcija smeštaja. Opcije su označene nivoima `low`, `mid` i `high`; za svaki nivo korisnik može uneti `price_per_night`, odnosno cenu smeštaja po noćenju. Nije obavezno navesti sva tri nivoa.

  * **`transports { ... }`**: Ručno navedeni vidovi prevoza i njihove informativne cene. Podržani primeri su `car`, `bus`, `flight` i `train`. Za `car` se navodi i `capacity` (najviše 5 osoba po automobilu); cena se unosi kao istraženi podatak za konkretno putovanje.

**Važno:** `stay` i `transport` cene su informativne vrednosti koje unosi korisnik. Fellowship ih ne prikuplja iz kataloga, ne procenjuje, ne deli automatski među putnicima i ne koristi za automatsku proveru budžeta ili rangiranje destinacija. Stvarni trošak zavisi od mnogo faktora, pa istraživanje i procena ostaju na organizatoru putovanja.

### 4.2 `person` blok

Svaki učesnik popunjava sopstveni, samostalni blok:

```
person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free [
        2026-07-05 .. 2026-07-18,
        2026-08-01 .. 2026-08-10
    ]

    wants budva {
        transport [car, bus]
        with partner
        only_known true
        days 5..10
        stay_tier [mid, high]
        people 2..5
    }

    refuses {
        brussels {
            seasons [winter]
        }
        budva {
            if_going [petar]
        }
    }
}
```

#### Atributi osobe

* **`knows [p1, p2, ...]`**: Lista ljudi koje ova osoba poznaje (automatski simetrično).

* **`partner <osoba>`** *(opciono)*: Označava partnera za putovanje (automatski podrazumeva i `knows`).

* **`visas [v1, v2, ...]`**: Lista važećih viza koje osoba poseduje (npr. `schengen`, `us`, `uk`).

* **`free [pocetak .. kraj, ...]`**: Jedan ili više inkluzivnih datumskih intervala kada je osoba slobodna za putovanje.

#### Pravila za `wants` („Navedeno = obavezno, izostavljeno = svejedno“)

Blok `wants <mesto>` izražava želju da se poseti `<mesto>` i postavlja uslove za tu želju:

* **Pravilo ravnodušnosti (svejedno):** Ako je neki atribut unutar `wants` **naveden**, svaki važeći predlog za tu osobu mora da ga ispuni. Ako je atribut **izostavljen**, osoba nema ograničenje po том pitanju („svejedno joj je“).

* **Rasponi i liste:** Gde god ima smisla, vrednosti mogu biti pojedinačna vrednost, lista `[a, b]` ili inkluzivni raspon `min..max`:

  * `days <ceo_broj | min..max>`: Željeno trajanje putovanja u danima (npr. `days 7` ili `days 3..12`).

  * `people <ceo_broj | min..max>`: Željeni ukupan broj ljudi u grupi (npr. `people 2..5` ili `people 3..4`).

  * `transport <prevoz | [prevozi]>`: Željeni vid(ovi) prevoza (npr. `transport car` ili `transport [car, bus]`).

  * `stay_tier <nivo | [nivoi]>`: Prihvatljiv nivo smeštaja (`low`, `mid`, `high`). Vrednost se poredi sa jednom od opcija navedenih u `stays` bloku mesta.

  * `seasons <sezona | [sezone]>`: Željena godišnja doba (`spring`, `summer`, `autumn`, `winter`).

  * `with partner`: Logička zastavica; ako je prisutna, osoba ide isključivo ako je i njen `partner` u važećoj grupi.

  * `only_known <true | false>`: Ako je `true`, osoba koja ima ovaj uslov mora da poznaje svakog drugog člana u rezultujućoj podgrupi.

#### Pravila za `refuses` (stroga zabrana / hard veto)

Blok `refuses` definiše stroga odbijanja (**hard veto**):

* **Bezuslovno odbijanje mesta:** `brussels {}` (ili `refuses_all [brussels]`) znači da osoba odbija da ide u Brisel pod bilo kojim uslovima.

* **Uslovno odbijanje mesta:** `mesto { ... }` odbija destinaciju **samo** kada su ispunjeni navedeni uslovi:

  * `seasons [winter]`: Odbija mesto tokom zime.

  * `if_going [petar]`: Odbija mesto ako je bilo ko od navedenih ljudi u podgrupi.

  * `transport [bus]`: Odbija mesto ako je izabrani prevoz u navedenoj listi.

## 5. Semantika i pravila evaluacije

Evaluacioni mehanizam generiše kandidate predloga na osnovu svih mesta pomenutih u `wants` blokovima i njihovih definisanih opcija smeštaja, a zatim ispituje važeće podgrupe $G \subseteq P$ (gde je $|G| \ge 1$, odnosno u skladu sa rasponima `people`). Svaka kombinacija mesta i izabranog `stay_tier` predstavlja zaseban kandidat.

### 5.1 Filtriranje strogih ograničenja (mora da prođe)

Da bi kandidat $(\text{Mesto}, \text{Podgrupa } G, \text{Prevoz}, \text{Datumski prozor}, \text{Trajanje } D)$ bio važeći:

1. **Poreklo predloga:** Najmanje jedan član podgrupe $G$ mora imati `wants` unos za $\text{Mesto}$.

2. **Stroge zabrane (`refuses`):** Nijedan član podgrupe $G$ ne sme imati aktivirano pravilo iz `refuses` na osnovu mesta, sezone, prevoza ili saputnika u $G$.

3. **Provera vize:** Ako $\text{Mesto}$ zahteva vizu, svaki član podgrupe $G$ mora posedovati tu vizu.

4. **Presek datuma i trajanje:**

   * Izračunava se presek `free` datumskih intervala za sve članove podgrupe $G$.

   * Neka je $L$ dužina (u danima) neprekidnog preklapajućeg slobodnog intervala.

   * Mora postojati važeće trajanje $D$ (koje zadovoljava `days` ograničenje svakog člana koji ga je naveo) takvo da važi $D \le L$. Bilo koji prozor od $D$ dana unutar preklapanja od $L$ dana je važeći.

5. **Društvena ograničenja:**

   * **`only_known true`:** Za svakog člana $u \in G$ koji je naveo `only_known true`, svaki drugi član $v \in G \setminus \{u\}$ mora biti u skupu poznanstava $u.\text{knows}$. (Ne zahteva se da se svi ostali članovi međusobno poznaju, osim ako i oni nemaju `only_known true`.)

   * **`with partner`:** Za svakog člana $u \in G$ koji je naveo `with partner`, njegov partner $p$ mora takođe biti u podgrupi $G$ (i sam ispunjavati sva stroga ograničenja). Ako $p \notin G$, član $u$ ne može učestvovati u ovoj kombinaciji.

   * **Veličina grupe (`people`):** $|G|$ mora pripadati `people` rasponu svakog člana podgrupe $G$ koji ga je definisao.

6. **Prevoz i nivo smeštaja:**

   * Izabrani `stay_tier` mora postojati u `stays` bloku mesta i odgovarati svakom članu podgrupe $G$ koji je naveo `stay_tier`.

   * Izabrani prevoz mora biti naveden u `transports` bloku mesta i dozvoljen od strane svakog člana podgrupe $G$ koji je naveo preferencu za `transport`. Ako je naveden kapacitet prevoza, grupa mora moći da se smesti u odgovarajući broj vozila. Za `car` kapacitet je najviše 5 osoba po automobilu.

7. **Informativni podaci o troškovima:**

   * `price_per_night` i cene prevoza koje su unete u `place` bloku mogu se prikazati u izveštaju kao informacije za organizatora.
   * Sistem ne izračunava ukupnu cenu putovanja, cenu po osobi ili raspodelu troškova među članovima grupe.
   * Sistem ne proverava `budget` i ne koristi cene za rangiranje kandidata. Organizator sam istražuje i procenjuje da li su navedene cene prihvatljive za grupu.

### 5.2 Rangiranje uspešnih kombinacija

Sve važeće kombinacije rangiraju se opadajuće prema **skoru ispunjenih preferenci**:

1. **Broj aktivnih `wants` želja:** Broj članova podgrupe koji su eksplicitno naveli datu destinaciju u svom `wants` bloku (za razliku od članova koji su bili neutralni i samo nisu imali `refuses`).

2. **Broj ispunjenih uslova iz `wants` blokova:** Ukupan broj eksplicitno navedenih kriterijuma iz `wants` blokova koje podgrupa ispunjava (npr. željeni prevoz, raspon dana, nivo smeštaja, veličina grupe, odlazak sa partnerom).

3. **Kriterijum za izjednačen rezultat:** Veći broj ljudi u grupi $|G|$. Cene se ne koriste za rangiranje.

### 5.3 Dijagnostika konflikata i neispunjene želje

Kada destinacija ili učesnik ne prođu proveru — ili kada konkretna `want` želja ne može biti ispunjena — sistem beleži strukturisane dijagnostičke razloge:

* **Unutrašnji konflikti osobe:** npr. *„Ana je tražila `days 7`, ali njen preklapajući slobodni termin sa Markom traje samo 5 dana.“*

* **Aktivirane stroge zabrane (`refuses`):** npr. *„Ana je odbila Budvu jer u grupi ide Petar (`if_going [petar]`).“*

* **Neuspela zavisnost od partnera:** npr. *„Ana ne može u Brisel jer `with partner` zahteva Marka, a Ana je odbila Brisel.“*

* **Neuspesi zbog viza:** npr. *„Petar nema potrebnu `schengen` vizu.“* Cene i budžeti se ne proveravaju automatski.

* **Pregled neispunjenih želja (`wants`):** Prikazuje svaki korisnički `wants` blok koji nije ušao ni u jedan važeći plan, zajedno sa tačnim razlogom (uskim grlom) koji ga je sprečio.

## 6. Kompletan primer (`trip.fellas` i izlazni izveštaj)

### 6.1 Ulazni fajl (`trip.fellas`)

```
trip "Summer 2026" {
    currency eur

    place budva {
        description "Letovalište na crnogorskoj obali"
        stays {
            low { price_per_night 15 }
            mid { price_per_night 30 }
            high { price_per_night 60 }
        }
        transports {
            car { price 100 capacity 5 }
            bus { price 40 }
        }
    }

    place brussels {
        requires_visa schengen
        description "Glavni grad Belgije"
        stays {
            mid { price_per_night 45 }
            high { price_per_night 75 }
        }
        transports {
            flight { price 120 }
        }
    }
}

person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free [
        2026-07-05 .. 2026-07-18
    ]

    wants budva {
        transport [car, bus]
        with partner
        only_known true
        days 5..10
        stay_tier [mid, high]
        people 2..4
    }

    refuses {
        brussels {}
        budva {
            if_going [petar]
        }
    }
}

person marko {
    knows [ana, petar]
    partner ana
    visas [schengen]
    free [
        2026-07-08 .. 2026-07-22
    ]

    wants budva {
        people 2..4
    }

    wants brussels {
        seasons [summer, winter]
        transport flight
    }
}

person petar {
    knows [ana, marko]
    visas []
    free [
        2026-07-07 .. 2026-07-14
    ]
}
```

### 6.2 Očekivani izlazni izveštaj

```
====================================================================
                FELLOWSHIP - IZVEŠTAJ EVALUACIJE PUTOVANJA
====================================================================

[✔] USPEŠNE DESTINACIJE (Rangirane po broju ispunjenih preferenci)
--------------------------------------------------------------------
1. DESTINACIJA: Budva (Crna Gora, Evropa)
   Skor ranga: 8 ispunjenih preferenci (2 eksplicitne želje)
   Sezona: Leto | Nivo smeštaja: Mid | Prevoz: Automobil
   Važeća grupa: [Ana, Marko] (2 osobe)
   Preklapajući slobodni termin: 2026-07-08 do 2026-07-18 (11 dostupnih dana)
   Važeće trajanje boravka: 5 do 10 dana (npr. 7 dana: 2026-07-08 .. 2026-07-14)

   Informativni podaci koje je uneo organizator:
   * Smeštaj Mid: 30 EUR po noćenju
   * Automobil: 100 EUR, kapacitet do 5 osoba
   * Autobus: 40 EUR
   Napomena: Sistem ne obračunava ukupnu cenu niti proverava budžet.

   Zašto Petar nije u ovoj podgrupi:
   - Ana ima strogu zabranu (hard veto): odbija Budvu ako ide Petar (`if_going [petar]`).

--------------------------------------------------------------------
[✘] NEUSPEŠNE DESTINACIJE I NEISPUNJENE ŽELJE
--------------------------------------------------------------------
1. DESTINACIJA: Brisel (Belgija, Evropa)
   Status: Nije pronađena nijedna važeća kombinacija grupe.

   Dijagnostika:
   - ANA: Bezuslovno odbila Brisel (`refuses { brussels {} }`).
   - PETAR: Nedostaje obavezna viza (`schengen`).
   - MARKO: Želi Brisel, ali nije moguće formirati važeću podgrupu od >= 2 osobe
     (Ana je odbila; Petar nema Šengen vizu).

2. PREGLED NEISPUNJENIH ŽELJA:
   - Markov `wants brussels`: Neuspešno zbog nedovoljnog broja važećih saputnika
     (Ana: stroga zabrana; Petar: nedostaje `schengen` viza).
====================================================================
```
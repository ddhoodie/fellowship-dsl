# Fellowship: Domen-specifični jezik za planiranje grupnih putovanja

## Motivacija

Poslednjih 4 do 5 godina, kroz studentske dane i brojna zajednička putovanja sa različitim društvima, suočili smo se sa istim organizacionim problemom: planiranje grupnog putovanja uvek se pretvori u iscrpljujuću i haotičnu debatu. Usklađivanje slobodnih dana, preferencija prema destinacijama, ličnih animoziteta, viznih režima i socijalnih želja ("ja idem samo ako ide X, ali neću sa Y") kroz neorganizovane četove i poruke gotovo je nemoguće svesti na zajednički imenitelj bez da neko ostane nezadovoljan. Kako se bliži kraj studija i ulazak u poslovni svet, slobodnog vremena je sve manje, a obaveza i razlika u rasporedima sve više, što organizaciju čini još težom.

Ovaj projekat nastaje iz potrebe da se taj haos eliminiše. Umesto beskonačnih rasprava, potreban nam je alat koji omogućava da svako jasno definiše svoje uslove, a da računar pronađe presek svih želja, ili objasni zašto dogovor u datom trenutku nije moguć.

Isti haos nastane i kad krene istraživanje. Neko pošalje link ka apartmanu, neko cenu karte, neko "ajde podeli sa pet". Fellowship drži i te nalaze u istom fajlu, pored uslova ljudi, i iz njih složi procenu za grupu koja može da ide.

## Osnovna ideja

Fellowship je domen-specifični jezik za grupno putovanje. Gramatika i obrada fajla rade se u textX-u, kako predmet traži. Fajl ima nastavak .fellas. Jezik se registruje tako da bude vidljiv textX alatu, a provera uslova i procena cene pokreću se kao generator. Uz jezik ide language server, preko textX-LS i Language Server Protocol-a, da u editoru rade dopuna koda i označavanje sintakse. Paket se instalira pip-om i opisan je u pyproject.toml. Kod je javan na GitHub-u, pod OSI licencom.

Cilj jezika je jedan fajl umesto dogovora po četu. Svaka osoba napiše kad je slobodna, sa kim hoće i šta joj ne odgovara. U isti fajl neko unese šta je našao za mesto: smeštaje, karte, auta. Program traži grupe koje prolaze te uslove i, za grupu koja prođe, proceni cenu iz unetih nalaza.

## Kako se piše

Ceo fajl je jedan blok trip. U njemu stoje ime putovanja, opis, valuta, mesta i osobe. Redosled blokova i polja unutar bloka nije bitan.

Imena osoba i mesta su reči bez navodnika i bez razmaka: ana, budva. Naziv konkretnog smeštaja, leta, autobusa ili auta ide u navodnike, jer može imati razmak. Opisi i linkovi su tekst u navodnicima.

Datum se piše kao dan-mesec-godina, sa dve cifre za dan i mesec: 05-07-2026. Raspon je napisan sa dve tačke. Jedan dan je samo taj datum. U listi perioda smeju i weekends i workdays.  Cene su brojevi, smeju imati decimalu, i nisu negativne. Sve cene su u valuti navedenoj u trip-u.

Ime koje se pominje ne mora još da ima svoj blok. Ana može da kaže da zna Marka, a person marko da se doda kasnije. Isto važi za mesto: budva može da stoji u želji ili odbijanju i pre place budva. knows [marko] bez person marko je dozvoljeno. Marko onda ne ulazi u grupe.

Procena za mesto kreće tek kad u tom place bloku postoji bar jedan smeštaj i bar jedan prevoz. Dok toga nema, za to mesto nema šta da se izračuna. Kad bar jedan smeštaj i bar jedan prevoz jesu uneti, računa se samo to što piše. Ako je napisan samo bus, nema aviona i nema auta. Ako je napisan jedan smeštaj, taj smeštaj je jedina opcija.

Ako se kod osobe izostave knows, partner ili visas, osoba to nema. Ako se u želji izostavi neko polje, osoba na to nema uslov.

Grupa ima najmanje dve osobe. Samo ako neko u people izričito dozvoli 1, grupa od jedne osobe može da prođe, i to samo kad taj raspon dozvoljava tu jedinicu.

Osoba koja za neko mesto nema ni wants ni refuses može da uđe u grupu za to mesto, ako prolazi ostale uslove (viza, slobodni dani, i tuđe zabrane). Predlog se generiše i kad niko nema wants za to mesto, ako grupa inače prolazi.

Više prozora slobodnih dana ne spaja se u jedan. Julski i avgustovski termin ostaju dva odvojena perioda, i put mora da stane u jedan neprekidan presek.

days je broj noći koje se plaćaju. Polazak 8. jula i povratak 14. jula su 6 noći. Slobodan termin mora da pokrije i dan polaska i dan povratka. Broj noći je razlika ta dva datuma.

## Trip

```
trip "Leto 2026" {
    description "Zajedničko letovanje posle ispitnog roka"
    currency eur

    place budva {
    }

    person ana {
    }
}
```

- trip "Leto 2026" je ime putovanja.
- description je kratak opis. Može da se izostavi.
- currency je valuta svih cena u fajlu. Piše se jednom. Primeri: eur, rsd, usd.
- place i person blokovi koji slede u ostalim odeljcima stoje unutar ovog trip-a. Prazne vitičaste zagrade ovde samo pokazuju mesto. U pravom fajlu unutra ide sadržaj iz narednih primera. Umesto lokalnog bloka, place i person smeju da dođu i preko import.

## Mesto

```
place budva {
    description "Letovalište na crnogorskoj obali"
    requires_visa schengen

    stays {
        stay "Apartman Rozino" {
            quality medium
            fits 3
            price_per_night 150
            link "https://example.com/rozino"
            area "centar"
            description "blizu plaže, jun slobodan"
        }
        stay "Kuća na brdu" {
            quality high
            fits 4
            price_per_night_per_person 45
            link "https://example.com/brdo"
            description "širi pogled, dalje od mora"
        }
    }

    transports {
        flight "10. jul" {
            way return
            departs 10-07-2026
            returns 17-07-2026
            price_per_person 80
        }
        flight "10. sep" {
            way return
            departs 10-09-2026
            returns 17-09-2026
            price_per_person 200
        }
        bus "Lasta" {
            way oneway
            departs 08-07-2026
            price_per_person 25
        }
        car "Fiat" {
            seats 4
            price 280
        }
        car "Kombi" {
            seats 8
            price_per_person 35
            count 1
        }
    }
}
```

- place budva uvodi mesto. Ime je ono koje se piše u wants i refuses. Želja ili odbijanje za Budvu smeju da stoje i pre ovog bloka, jer place može da se doda kasnije.
- description je opis mesta. Može da se izostavi. Tekst se ne tumači: ako u opisu piše datum ili cena, to ne ulazi u račun.
- requires_visa schengen znači da svaka osoba u grupi za ovo mesto mora imati tu vizu. Ako polja nema, viza nije potrebna. Ime vize je reč, ista reč koja stoji u visas kod osobe.

Smeštaj:

- stays drži jedan ili više stay blokova, sve što je neko našao: apartman, kuću, sobu.
- stay "Apartman Rozino" je naziv tog nalaza.
- quality je low, medium ili high, kako je nalazač procenio taj smeštaj. Polje se piše uvek.
- fits je za koliko osoba je oglas. Ceo broj, najmanje 1. Služi izboru uzorka cene. Grupa od 4 i dalje može da dobije procenu iz oglasa za 3.
- price_per_night je cena celog smeštaja za jednu noć. price_per_night_per_person je cena po osobi za jednu noć. Piše se tačno jedno od ta dva. Oba zapisa postaju ista stvar: iz 150 i fits 3 izlazi 50 po osobi, iz 45 po osobi i fits 4 izlazi 180 za ceo smeštaj.
- link, area i description mogu da se izostave. link je adresa oglasa, area deo mesta, description šta je nalazač video. Ništa od toga ne ulazi u formulu.

Iz nalaza se bira jedan uzorak za dati nivo i datu grupu od N osoba:

- Gledaju se samo stay blokovi čiji quality prihvata svaka osoba u grupi koja je quality navela. Ko quality nije naveo, prihvata sva tri nivoa. Ako prolazi više nivoa, svaki nivo je posebna varijanta, sa svojom procenom.
- Ako postoji oglas sa fits jednakim N, uzima se on. Tačan kapacitet ima prednost i kad je susedni oglas, posle skaliranja, jeftiniji.
- Ako tačnog nema, uzima se oglas kome je fits najbliži N. Cena po osobi iz tog oglasa množi se sa N. Oglas za 3 od 150 i grupa od 4 daju 50 po osobi i 200 po noći.
- Ako su dva oglasa podjednako blizu, uzima se jeftinija cena po osobi. Oba ostaju zabeležena uz procenu. Ako je i cena po osobi ista, uzima se jedan, i uz procenu stoji koji.
- Uz svaku procenu ide i razlika izmedju fits i N.
- Dva oglasa se ne sabiraju u jedan smeštaj. Jedan plan koristi jedan uzorak.
- Cena smeštaja za boravak je cena po noći puta broj noći. Pošto je days raspon, iz toga izlazi raspon, od najmanje do najviše prihvaćenih noći.

Prevoz:

- transports drži nađene letove, autobuse i auta. flight, bus i car mogu da se ponove, svaki nalaz posebno.
- Naziv u navodnicima je kako ga je nalazač obeležio.
- Za flight i bus, price_per_person je cena jedne karte. way je return ili oneway. departs je dan polaska. Za return se piše i returns, dan povratka. Za oneway polja returns nema.
- Karta je referenca koliko bi prevoz otprilike koštao. Gledaju se datum i cena. Raspon days i broj noći između polaska i povratka ne ulaze u ovaj račun.
- Za return se cena deli sa 2, i ta polovina je cena za datum polaska. Povratna od 80 na dan 10. jula daje 40 po osobi za taj datum. Povratna od 200 na dan 10. septembra daje 100 po osobi za taj datum.
- Za oneway cela cena važi za datum polaska. Ne množi se sa dva.
- Kad grupa ide nekog drugog dana, uzme se bliži od nađenih datuma polaska i njegova cena. Za return se gleda blizina do departs. returns ne bira dan. To je referenca, ne karta za njihov tačan dan. Ako hoće da idu otprilike mesec dana od jednog od ta dva datuma, procena je cena onog koji je bliži.
- Dve karte istog dana: uzima se jeftinija, a druga ostaje zabeležena. Ako imaju istu cenu, uzima se jedna, i stoji koja.
- car nema datume. seats je broj mesta, najmanje 1. price je cena celog vozila za put do tog mesta. price_per_person je cena po osobi kad je auto pun. Piše se tačno jedno. Iz 280 i 4 mesta izlazi 70 po osobi kad je pun. Iz 35 po osobi i 8 mesta izlazi 280 za vozilo.
- Broj vozila je zaokruživanje N podeljeno sa seats, na više. Puna cena vozila se množi tim brojem, pa deli na N. Četiri osobe u autu od pet mesta i dalje dele punu cenu jednog auta. Prazno mesto se ne skida.
- count je koliko takvih vozila imamo. Ako se izostavi, uzima se onoliko istih koliko formula traži. Ako je count napisan, a grupi treba više vozila nego što count dozvoljava, taj auto ne važi za tu grupu.
- Više car blokova su različiti oglasi. Uzima se onaj čija ukupna cena za ovu grupu ispada najmanja, među onima u koje grupa staje.
- Mesta u autu jesu granica. Ako grupa ne staje u dozvoljen broj vozila, taj prevoz za nju ne postoji.
- Svaki vid prevoza koji svi članovi prihvataju, i koji mesto ima, posebna je varijanta. Ko transport nije naveo, prihvata sve što je uneto.

## Osoba

```
person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free 01-07-2026 .. 31-07-2026 {
        except 15-07-2026 .. 20-07-2026 {
            keep weekends
        }
    }
}

person marko {
    partner ana
    visas [schengen]
    free 01-07-2026 .. 31-07-2026 {
        except weekends
    }
}

person petar {
    visas [schengen]
    free [ 06-07-2026 .. 16-07-2026 ]
}

person jovan {
    visas [schengen]
    free [ 01-07-2026 .. 31-07-2026 ]
}

person mila {
    visas [schengen]
    free [ 01-07-2026 .. 31-07-2026 ]
}
```

- person ana uvodi osobu. Ime se koristi u knows, partner i u uslovima drugih.
- knows je lista ljudi koje osoba poznaje. Veza važi u oba smera: ako Ana navede Marka, i Marko poznaje Anu. Izostavljeno znači da nikog ne poznaje po ovom polju.
- partner je osoba sa kojom je u vezi. Onda oboje imaju jedno drugo za partnera, i poznaju se. Ako obe strane navedu partnera, mora da bude ista osoba. Inače je greška. Izostavljeno znači da partnera nema. with partner u želji, a nema partnera je greška.
- visas je lista viza koje osoba ima. Izostavljeno znači da nema nijednu. Imena su reči, ista kao u requires_visa.
- free je kad osoba može da bude na putu, uključujući dan polaska i dan povratka. except izbacuje dane iz svog free. keep vraća dane samo iz svog except. except mora da stane u free. keep mora da stane u except. Inače je greška. U listi smeju datum, raspon, weekends i workdays. Jedan dan je samo taj datum. Više free blokova su odvojeni prozori i ne spajaju se. Jednostavan zapis ostaje: free [ 08-07-2026 .. 22-07-2026 ]. Bez free osoba nema nijedan slobodan dan, pa ne može u grupu.
- Petar, Jovan i Mila nemaju ni wants ni refuses. Mogu da uđu u grupu za mesto, i predlog se i dalje generiše. Stavljaju se u bilo šta jer nemaju refuse, osim ako ih neko drugi ne izbaci.

## Želje

Blok wants stoji unutar person. Jedna osoba može imati više wants blokova, za različita mesta.

```
wants budva {
    transport [car, bus]
    with partner
    only_if petar or jovan
    without [mila]
    days 5..10
    dates [
        01-07-2026 .. 31-08-2026
    ]
    seasons [summer]
    quality [medium, high]
    people 2..5
    budget 400
}
```

Isti only_if može da se napiše i ovako. Ovo su zasebni primeri zapisa, ne tri uslova odjednom.

```
only_if petar
only_if petar or marko
only_if petar and marko
only_if petar and (marko or jovan)
```

- wants budva znači da osoba želi to mesto, pod uslovima u bloku.
- transport je prihvatljiv prevoz: jedna reč ili lista. Vrednosti su car, bus i flight.
- only_if je ko mora da ide. Može and i or. and veže jače od or. Zagrade menjaju red. petar or marko and jovan je petar or (marko and jovan).
- without je lista osoba sa kojima neće u tu grupu. Dovoljno je jedno ime, ili lista. Ako je bilo ko od njih u grupi, ova osoba u tu grupu ne ulazi.
- days je prihvatljiv broj noći: jedan broj ili raspon. days 7 znači tačno 7 noći. days 5..10 znači od 5 do 10, oba kraja ulaze.
- dates su datumi u kojima za ovo mesto pristaje da ide, isti oblik kao free. Put mora da upadne i u ovo, i u free svih članova grupe.
- seasons su godišnja doba: spring, summer, autumn, winter, jedno ili lista. winter je 01-12 .. kraj februara, spring 01-03 .. 30-06, summer 15-06 .. 15-09, autumn 01-09 .. 31-10. Sezone smeju da se preklapaju. Dan u dve sezone prolazi ako osoba prihvata bar jednu. Ceo boravak, od polaska do povratka, mora da padne u traženo doba. Malo je proširen opseg dana u jednoj sezoni jer obično ljudi to odokativno lupe.
- quality je prihvatljiv nivo smeštaja, ista tri nivoa kao kod stay. Jedan nivo ili lista.
- people je prihvatljiva veličina cele grupe, broj ili raspon. Grupa mora da uđe u raspon svakog člana koji je people napisao. Podrazumevani donji prag je 2, i važi za člana koji people nije napisao.
- budget je koliko ta osoba najviše daje za ceo ovaj put, po sebi, u valuti putovanja. Ako procena izađe veća, plan i dalje važi. Prekoračenje ostaje zabeleženo uz tu osobu. Budget ne bira koji plan pobedi, samo zapažanje. (Možda ovde možemo dodati +- 10% od budžeta ako prelazi onda je okej, u suprotnom nije okej)
- Polje koje nije napisano ne ograničava osobu. Ana bez seasons pristaje na svako doba koje njeni datumi pokriju.

Uslovi jedne želje važe zajedno. Osoba ulazi u grupu za to mesto samo ako svi njeni napisani uslovi prolaze. Viza mesta važi za svakog člana grupe, i za one koji želju nisu napisali.

## Odbijanja

Blok refuses stoji unutar person. Brisel u primeru ima svoj place blok u istom trip-u. Ovde je izostavljen da odbijanje ostane kratko.

```
refuses {
    brussels {}
    budva {
        seasons [winter]
        transport [bus]
    }
    budva {
        if_going [jovan]
    }
}
```

- brussels {} znači da osoba ne ide u Brisel ni pod kojim uslovom.
- Jedan budva blok sa više polja odbija Budvu kad sva ta polja drže odjednom. U primeru to je zimski odlazak autobusom.
- Isto mesto može da se pojavi u dva bloka. Svaki blok je posebno odbijanje. Drugi budva blok odbija svaku Budvu u kojoj ide Jovan, bez obzira na sezonu i prevoz.
- seasons, transport i dates imaju isto značenje kao u wants. Ovde opisuju kad odbijanje važi.
- if_going je lista osoba. Kad taj blok važi, dovoljno je da bilo ko sa liste bude u grupi. Time se pokriva i neko ko nema wants za to mesto, pa bi inače bio ubačen.
- without u želji i if_going u odbijanju rade istu stvar nad sastavom grupe: ova osoba nije u grupi zajedno sa navedenima. without piše uz želju, if_going uz odbijanje.
- Prazan refuses blok se ne piše. Osoba koja mesto nigde ne pominje i dalje može da uđe u grupu.

## Instalacija i provera

Potreban je Python 3.10 ili noviji. Na Windowsu komanda je `py`, jer `python` i `pip` nisu na PATH-u.

Iz ovog foldera:

```
py -m venv .venv
.venv\Scripts\activate
pip install -e .
textx check examples/leto.fellas
textx generate examples/leto.fellas --target cena
```

`textx list-languages` treba da pokaže `fellowship (*.fellas)`.

## Podrška u editoru (textX-LS / LSP)

Paket `fellowship` se instalira zajedno sa `textx-ls-server`, `textx-gen-coloring` i `textx-gen-vscode` i registruje jezik `fellowship (*.fellas)` za **textX-LS**, kao i prošireni LSP server `fellowship-ls` koji dodaje automatsko dopunjavanje (completion) za `.fellas` fajlove.

### Šta radi u editoru

- **Bojenje sintakse (TextMate)**: automatski se generiše iz [fellowship.tx](src/fellowship/fellowship.tx) preko `textx-gen-coloring` / `textX-LS`.
- **Provera grešaka uživo (diagnostics)**: sintaksne i semantičke greške se podvlače prilikom otvaranja i izmene fajla.
- **Dopunjavanje (completion)** preko `fellowship-ls`:
  - **Imena osoba** gde jezik očekuje osobu: `knows [...]`, `partner`, `only_if` (uključujući posle `and`, `or`, `(`), `without` i `if_going`.
  - **Imena mesta** gde jezik očekuje mesto: `wants` i ulazi u `refuses { ... }`.
  - Imena se čitaju iz trenutnog fajla, importovanih `.fellas` fajlova i ostalih `.fellas` fajlova u istom folderu (npr. dok se menja `examples/people.fellas`, `wants ` nudi `budva` iz `examples/budva.fellas`).
  - Dopunjuju se i vrednosti polja (`car`/`bus`/`flight`, `spring`/`summer`/`autumn`/`winter`, `low`/`medium`/`high`, `return`/`oneway`, `weekends`/`workdays`, vize) i ključne reči blokova.

### Podešavanje

1. Instaliraj paket u aktivnom virtuelnom okruženju:

```
pip install -e .
```

2. **VS Code (textX ekstenzija)**:
   - Instaliraj ekstenziju **textX** (`textX.textx`) iz VS Code Marketplace-a.
   - U podešavanjima ekstenzije podesi Python putanju na `.venv` u kom je instaliran `fellowship` (ili otvori komandnu paletu i pokreni `textX: Install project` u editable modu za ovaj folder).
   - Otvori bilo koji `.fellas` fajl (npr. `examples/leto.fellas`) — bojenje sintakse i provera grešaka rade automatski.

3. **Pokretanje LSP servera sa dopunjavanjem (`fellowship-ls`)**:
   - Standardni ulaz/izlaz (STDIO, podrazumevano — za VS Code, Neovim i ostale LSP klijente):

```
fellowship-ls --stdio
```

   - Ili preko TCP-a:

```
fellowship-ls --tcp --host 127.0.0.1 --port 8080
```

4. **Generisanje TextMate gramatike za bojenje sintakse (opciono, ručno)**:

```
textx generate src/fellowship/fellowship.tx --target textmate --name fellowship -o fellowship.tmLanguage.json --overwrite
```




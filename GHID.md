# Ghid pas cu pas: Scheduler radio WRR în OMNeT++

Acest ghid pornește de la zero: ai doar OMNeT++ instalat. La final vei avea simularea rulată, graficele făcute și notițele pentru prezentarea PDF.

---

## 0. Ce face modelul (pe scurt)

Modelul urmează schema ta:

```
               ┌──────── user[0]: generator → coada (myqq) ───────┐
 SCHEDULER ────┤──────── user[1]: generator → coada (myqq) ───────├──→ SINK
 (perioada Tc, │   ...                                            │
  B canale)    └──────── user[N-1]: generator → coada ────────────┘
       ↑______________ lungimea cozii (qInfo) _________________|
```

| Modul | Fișiere | Ce face |
|---|---|---|
| **Source** (generator) | `Source.ned/.h/.cc` | Generează pachete cu timp exponențial între ele. `sendingTime` se **calculează din încărcarea rețelei** (`networkLoad`). Tot sursa oprește simularea cu `endSimulation()` după `simDuration`. |
| **MyQ** (coada) | `myQ.ned/.h/.cc` | Doar **stochează** pachetele. Când primește comanda `cmd` de la scheduler, trimite spre sink cel mult `nrBlocks` pachete. După orice schimbare trimite schedulerului lungimea cozii (`qInfo`). |
| **User** | `user.ned` | Modul compus: generator + coadă. |
| **Scheduler** | `Scheduler.ned/.h/.cc` | Pornește periodic (o dată la `Tc`), împarte cele `B` canale între utilizatori cu WRR și trimite fiecăruia câte blocuri are voie să trimită. |
| **Sink** | `Sink.ned/.h/.cc` | Primește pachetele, calculează `lifetime = simTime() - getCreationTime()`, emite semnalul `lifetime`, păstrează statistici pe fiecare user (cu un `for` și un `if` pe poarta de sosire) și **șterge** mesajul. |
| **Rețeaua** | `RadioSch.ned` | `RadioSch2`: scheduler + `user[usersCount]` + sink. |
| **Parametri** | `omnetpp.ini` | Configurațiile Prioritati (experimentul) și Debug (animație). |

### Formula încărcării (din notițe)

```
NL             = data_generated / transfer_rate
data_generated = nrUsers * nrPackets * packetLength / sendingTime
transfer_rate  = nrOfChannels / schedulingCycle
=> sendingTime = nrUsers * nrPackets * packetLength * schedulingCycle / (NL * nrOfChannels)
```

Exemplu: 4 useri, B = 10, Tc = 1 ms, NL = 0.5 dau sendingTime = 0.8 ms.

### Algoritmul WRR (cum e implementat)

* Userii sunt parcurși circular (pointer `rrPointer`).
* Când îi vine rândul, userul `i` primește până la `W[i]` blocuri, dar nu mai multe decât are în coadă și nici decât canale libere.
* Dacă se termină canalele în mijlocul turei lui, își păstrează restul (variabila `credit[i]`) și începe primul în ciclul următor. Așa raportul pe termen lung rămâne exact `W[i]/W[j]`.
* Dacă după o tură mai rămân canale libere și mai sunt date în cozi, se face încă o tură, ca să nu se irosească niciun canal.

---

## 1. Creează proiectul în OMNeT++ IDE

1. Pornește **OMNeT++ IDE**. Pe Windows: dublu-clic pe `mingwenv.cmd` din folderul OMNeT++ și scrie `omnetpp`. Pe Linux/Mac: rulează `omnetpp` din terminal.
2. La prima pornire alege un **workspace**, adică folderul unde vor sta proiectele (de exemplu `C:\omnetpp-6.x\samples` sau un folder nou). Apasă **Launch**. Dacă apare ecranul *Welcome*, închide-l.
3. Meniul **File → New → OMNeT++ Project...**
4. La *Project name* scrie `RadioSch`, apoi **Next**.
5. Alege **Empty project** (fără `src` și `simulations`), apoi **Finish**.

> Dacă te întreabă de „C++ Project type”, lasă setările implicite.

## 2. Pune fișierele în proiect

**Varianta rapidă (recomandată):**

1. Descarcă `RadioSch.zip` și dezarhivează-l.
2. Selectează toate fișierele (`*.ned`, `*.h`, `*.cc`, `omnetpp.ini`) și **trage-le** cu mouse-ul peste proiectul `RadioSch` din panoul *Project Explorer* (stânga).
3. La întrebare alege **Copy files** și apasă **OK**.
4. Dacă proiectul are deja un `omnetpp.ini` gol sau un `package.ned`, alege să îl suprascrii, respectiv șterge `package.ned`.

**Varianta manuală (dacă vrei să le creezi tu):**

* Fișier `.ned`: clic dreapta pe proiect → **New → Network Description File (NED)** sau **Simple Module**. Dă numele exact (de exemplu `Scheduler.ned`), alege *Empty*, apoi lipește conținutul. Pentru a lipi, comută pe tabul **Source** din josul editorului NED.
* Fișier `.h` / `.cc`: clic dreapta pe proiect → **New → File**, scrie numele (de exemplu `Scheduler.cc`) și lipește conținutul.
* `omnetpp.ini`: clic dreapta → **New → Initialization File (ini)**, apoi tabul **Source** și lipește.

Lista completă de fișiere pentru simulare (15):
`RadioSch.ned, user.ned, Source.ned, Source.h, Source.cc, myQ.ned, myQ.h, myQ.cc, Scheduler.ned, Scheduler.h, Scheduler.cc, Sink.ned, Sink.h, Sink.cc, omnetpp.ini`

Scriptul `analiza_rezultate.py` îl pui tot în folderul proiectului (lângă `omnetpp.ini`).

## 3. Compilează

1. Selectează proiectul `RadioSch` în *Project Explorer*.
2. **Project → Build Project** (sau `Ctrl+B`).
3. Urmărește panoul **Console** de jos. Trebuie să se termine fără `error`. În folder apare executabilul `RadioSch` (`RadioSch.exe` pe Windows).

Probleme frecvente:

* *„Makefile not found”*: clic dreapta pe proiect → **Properties → OMNeT++ → Makemake**, selectează folderul rădăcină, apoi **Makemake → Build: Makemake** și **Apply and Close**. Apoi compilează din nou.
* *„No such module type ‘User’”*: verifică dacă `user.ned` e în proiect și dacă nu există un `package.ned` cu alt pachet. Șterge `package.ned`.

## 4. Rulează în modul grafic (ca să vezi cum merge)

1. Clic dreapta pe `omnetpp.ini` → **Run As → OMNeT++ Simulation**.
2. Se deschide **Qtenv**. La întrebarea *Set up an inifile configuration* alege **Debug** și apasă **OK**.
3. Apasă **Run** (sau *Step* ca să mergi eveniment cu eveniment). Vei vedea:
   * mesajele `selfMsg` ale schedulerului la fiecare 1 ms;
   * mesajele `cmd` spre useri și `qInfo` înapoi;
   * pachetele `job` care pleacă spre `sink`.
4. Dublu-clic pe un `user[i]` ca să vezi generatorul și coada. Dublu-clic pe `myqq` arată coada cu pachete.
5. În fereastra de jos (*log*) vezi mesaje ca `user[2] primeste 3 blocuri` și `lifetime: ...`.

Configurația *Debug* durează doar 0.1 s simulate, ca să poți urmări animația.

## 5. Rulează experimentele (pentru grafice)

Pentru rezultate se rulează fără grafică (**Cmdenv**), pentru că e mult mai rapid:

1. Clic dreapta pe `omnetpp.ini` → **Run As → Run Configurations...**
2. Selectează în stânga **OMNeT++ Simulation** și apasă butonul **New** (iconița cu „+”).
3. Completează:
   * **Name:** `Prioritati`
   * **Ini file(s):** `omnetpp.ini`
   * **Config name:** `Prioritati`
   * **Runs:** `*` (toate valorile încărcării: 0.3, 0.5, 0.7, 0.9, 0.95)
   * **User interface:** `Cmdenv`
   * **Allow multiple processes:** `4` (opțional, merge mai repede)
4. **Apply → Run**. În consolă apar rulările una după alta.

Rezultatele apar în folderul `results/` al proiectului (fișiere `.sca` cu scalari și `.vec` cu vectori), câte unul pentru fiecare rulare. Exemplu: `Prioritati-#3.sca` corespunde lui `load=0.9`.

**Ce se înregistrează:**

| Nume | Unde | Ce înseamnă |
|---|---|---|
| `lifetime:mean / min / max / histogram / vector` | sink | durata de viață a tuturor pachetelor |
| `lifetimeMean_userI`, `lifetimeMin_userI`, `lifetimeMax_userI` | sink | aceleași statistici, pentru fiecare user `I` |
| `lifetime_userI` (vector) | sink | durata de viață a fiecărui pachet al userului `I`, în timp |
| `throughput_userI`, `receivedPackets_userI` | sink | debitul (pachete/s) și numărul de pachete pe user |
| `allocatedBlocks_userI`, `weight_userI` | scheduler | câte blocuri a primit fiecare user și ponderea lui |
| `usedChannels:mean` | scheduler | câte canale s-au folosit în medie pe ciclu (din B) |
| `qlen:timeavg / max / vector` | fiecare coadă | lungimea cozii |
| `generatedPackets`, `networkLoad` | fiecare generator | câte pachete s-au generat și încărcarea cerută |
| `sentToSink`, `queueRemaining` | fiecare coadă | câte pachete au plecat spre sink și câte au rămas neservite la final |
| `cycles`, `channelsPerCycle`, `allocatedBlocksSum`, `channelUsage` | scheduler | câte cicluri, B, total blocuri alocate și utilizarea canalelor = blocuri / (cicluri × B) |

## 6. Fă graficele

### Varianta rapidă: scriptul `analiza_rezultate.py`

Scriptul citește fișierele `.sca` din `results/`, grupează rulările după încărcarea rețelei și scoate: un tabel în consolă (lifetime mediu pe sistem și pe clasele LP / MP / HP, plus pachete), un CSV, 3 grafice, un tabel-imagine și fișierul cu verificări.

1. O singură dată, instalează matplotlib (din *mingwenv.cmd* al OMNeT++ sau din orice terminal cu Python):
   ```
   pip install matplotlib
   ```
2. Recompilează proiectul (am adăugat scalari noi în C++), apoi rulează **Prioritati** cu **Cmdenv** și **Runs = `*`** (pasul 5).
3. Din folderul proiectului:
   ```
   python analiza_rezultate.py results
   ```
4. Fișierele apar în `results/analiza/Prioritati/`:
   * `sumar.csv`: toate valorile (separator `;`, se deschide direct în Excel)
   * `intarziere_pe_clase.png`: lifetime mediu vs încărcare pentru LP, MP, HP și tot sistemul
   * `intarziere_pe_useri.png`: câte o curbă pentru fiecare din cei 6 useri
   * `utilizare_canale.png`: utilizarea măsurată față de încărcarea cerută (punctele trebuie să stea pe diagonală)
   * `tabel_validare.png`: încărcare, utilizare, întârzieri, generate, livrate, rămase, blocuri, lipsă
   * `verificari.txt`: cele 3 verificări de mai jos și cât de mult așteaptă LP față de HP

**Ce verifică:**
1. **Bilanțul pachetelor:** generate = livrate + rămase în coadă (coloana *Lipsă* = 0).
2. **Blocuri vs pachete:** blocurile alocate de scheduler = pachetele ajunse în sink (1 pachet = 1 bloc).
3. **Utilizarea canalelor:** `channelUsage` = blocuri / (cicluri × B) trebuie să fie aproape de încărcarea din ini.

Dacă pui `repeat = 3` în ini, scriptul face media repetițiilor pentru fiecare încărcare. Configurația *Debug* (o singură încărcare) e ignorată.

### Varianta din IDE


### Grafic 1: întârzierea (lifetime) în funcție de încărcare

1. Dublu-clic pe un fișier din `results/`, de exemplu `Prioritati-#0.sca`. IDE-ul te întreabă dacă creezi un fișier de analiză (`.anf`). Apasă **OK**.
2. În tabul **Inputs** verifică dacă apar `results/Prioritati-*.sca`. Dacă nu apar, adaugă-le cu **Add file...**, folosind `results/*.sca` și `results/*.vec`.
3. Tabul **Browse Data → Scalars**. În filtrul de sus scrie de exemplu:
   ```
   name =~ "lifetimeMean_user*" AND runattr:configname =~ Prioritati
   ```
4. Selectează toate rândurile, apoi clic dreapta → **Plot using... → Scatter Chart (itervars)**. În editorul graficului alege **X axis: load**. Obții câte o curbă pentru fiecare user: *întârzierea medie vs încărcarea rețelei*.
5. Poți folosi și `lifetime:mean` pentru media pe tot sistemul.
6. Pentru a salva imaginea: clic dreapta pe grafic → **Export Chart...** (PNG/SVG/PDF) sau **Copy to Clipboard**.

### Graficul cerut de profesor: LP / MP / HP (configurația Prioritati)

Configurația `Prioritati` din `omnetpp.ini` are 6 useri în 3 clase: 2 LP (W=1), 2 MP (W=2) și 2 HP (W=4), cu B = 8 canale, Tc = 1 ms și load = 0.3, 0.5, 0.7, 0.9, 0.95. Sink-ul scrie direct `lifetimeMean_LP`, `lifetimeMean_MP` și `lifetimeMean_HP`.

1. Rulează configurația **Prioritati** cu Cmdenv și Runs = `*`, la fel ca la pasul 5.
2. F5 pe proiect, apoi deschide fișierul `.anf`. În tabul Inputs trebuie să apară și `results/Prioritati-*.sca`.
3. Browse Data → Scalars, cu filtrul `name =~ "lifetimeMean_?P" AND runattr:configname =~ Prioritati`.
4. Ctrl+A, apoi clic dreapta → **Plot using... → Scatter Chart (itervars)**, cu X axis = **load**. Obții 3 curbe: LP sus, MP la mijloc, HP jos.

Forma așteptată este în `grafic_previzualizare.png`. Acela e obținut cu un model de verificare în Python, nu cu OMNeT++, deci pentru prezentare folosește graficul tău din IDE.

### Alternativă: Excel

În **Browse Data** selectezi rândurile → clic dreapta → **Export Data → CSV**. Deschizi fișierul în Excel și faci graficul de acolo.

## 7. Cum schimbi parametrii

Toate se schimbă din `omnetpp.ini`, fără recompilare:

| Parametru | Exemplu | Ce înseamnă |
|---|---|---|
| `*.usersCount` | `4` | numărul de useri |
| `*.scheduler.schedulingPeriod` | `1ms` (LTE), `20ms` (GPRS) | Tc |
| `*.scheduler.nrChannels` | `10`, `8` (GPRS), `20` sau `30` (LTE) | B |
| `*.scheduler.weights` | `"1 1 2 4"` | W[i], câte unul pentru fiecare user |
| `**.generator.networkLoad` | `${load=0.5,0.7,0.9}` | încărcarea rețelei (se iterează automat) |
| `**.generator.simDuration` | `20s` | când se oprește simularea |
| `**.generator.nrPackets` | `1` | pachete generate odată |

**Atenție la unități:** parametrii cu `@unit(ms)` se citesc în C++ cu `doubleValueInUnit("s")`. Cu `doubleValue()` ai obține `1` (ms) interpretat ca **1 secundă**. Codul inițial din zip avea această problemă la `scheduleAt(... par("schedulingPeriod").doubleValue() ...)`.

**Cât de lungă să fie simularea:** profesorul a cerut ca timpul de simulare să fie de cel puțin 1000 de ori, ideal 10000 de ori, mai mare decât `sendingTime`. La 4 useri și B = 10, `sendingTime` e între 0.4 și 0.8 ms, deci 20 s înseamnă aproximativ 25000 până la 50000 de `sendingTime`.

## 8. Ce s-a schimbat față de fișierele din zip

* **Source:** calculează `sendingTime` din încărcarea rețelei (formula NL), citind `B` și `Tc` de la scheduler. Oprește simularea cu `endSimulation()` la `simDuration` și înregistrează câte pachete a generat.
* **MyQ:** nu mai golește toată coada. Trimite doar `nrBlocks` pachete, cât a dat schedulerul. Emite semnalul `qlen`. A fost scos parametrul `qlp`, care nu se mai folosește.
* **Scheduler:** citește `nrChannels` și `weights` din ini, folosește `std::vector` în loc de tablouri fixe de 10 și implementează WRR (cu credit, ca să păstreze raportul ponderilor). Scade local `q[i]` după alocare, emite `usedChannels` și corectează unitatea perioadei.
* **Sink:** semnalul `lifetime` cu `@statistic`, statistici pe fiecare user și ștergerea mesajelor.
* **Pentru verificări (analiza_rezultate.py):** Source scrie și `networkLoad`; MyQ scrie `sentToSink` și `queueRemaining`; Scheduler numără ciclurile și scrie `cycles`, `channelsPerCycle`, `allocatedBlocksSum`, `channelUsage`.
* **NED:** icoane și poziții pentru animație, iar `gateSize = parent.usersCount`.

---

## 9. Notițe pentru prezentarea PDF (structură propusă, 9 slide-uri)

1. **Titlu:** „Grup de utilizatori și scheduler într-un sistem radio. Simulare în OMNeT++”, numele tău, TPAC.
2. **Problema:** N useri cu cozi, B canale radio, scheduler periodic cu perioada Tc. Exemple: GPRS (Tc = 20 ms, B = 8) și LTE (Tc = 1 ms, B = 20–30). Un pachet ocupă un canal.
3. **Arhitectura modelului:** schema ta, plus o captură din Qtenv cu rețeaua `RadioSch2`. Explică cele 3 tipuri de mesaje: `job` (date), `qInfo` (lungimea cozii spre scheduler) și `cmd` (nrBlocks spre user).
4. **Pornire de la exemplul fifo:** ce s-a schimbat. Serverul a devenit coadă care doar stochează, a apărut schedulerul ca modul separat, iar sink-ul calculează lifetime-ul.
5. **Algoritmul WRR:** pseudocod scurt (tură circulară, credit W[i], fără canale irosite).
6. **Încărcarea rețelei:** formula NL, de unde se calculează `sendingTime`, și parametrii folosiți (N = 6, B = 8, Tc = 1 ms, W = 1 1 2 2 4 4, 50 s simulate).
7. **Rezultate 1:** graficul lifetime mediu vs încărcare pe clase LP / MP / HP (configurația Prioritati) și tabelul `tabel_validare.png`.
   * La încărcare mică toți userii au întârziere aproape egală, aproximativ jumătate de ciclu (≈ 0.5 ms), pentru că pachetul așteaptă următorul ciclu de scheduling.
   * Când încărcarea se apropie de 1, întârzierea crește brusc (comportament tipic de coadă).
   * Userii cu pondere mare au întârziere mai mică, iar cei cu pondere mică mai mare. Cifrele exacte le iei din `verificari.txt` (secțiunea „Efectul ponderilor”).
8. **Rezultate 2 (verificări):** generate = livrate + rămase în coadă, blocuri alocate = livrate, utilizarea canalelor ≈ încărcarea cerută (din `verificari.txt` și `utilizare_canale.png`).
9. **Concluzii:** schedulerul folosește toate canalele cât timp există date (`usedChannels:mean` ≈ B·NL). WRR permite diferențierea serviciilor prin ponderi.

Pentru a face PDF-ul: PowerPoint sau Google Slides → **File → Export / Download → PDF**. Graficele le exporți din IDE ca PNG (pasul 6).

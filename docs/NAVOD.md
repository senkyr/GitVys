# GitVys: návod pro žáky

GitVys ukáže historii projektu jako graf a umí s ním základní práci: commit, větve, pull a push. Tady je, jak s ním pracovat na školním projektu na GitHubu.

## 1. Stáhni si projekt (klon)

1. Spusť `GitVisualizer.exe` a klikni na **Otevřít URL**.
2. Do prvního pole vlož adresu repozitáře z GitHubu (zelené tlačítko **Code** → HTTPS, např. `https://github.com/trida/projekt.git`).
3. Do pole **Kam naklonovat** vyber svou složku (tlačítko **Vybrat…**), třeba `Dokumenty\Projekty`. GitVys v ní založí podsložku se jménem projektu.
   - Když pole necháš prázdné, projekt se stáhne jen dočasně na prohlížení a po zavření se smaže, i s tvou prací.
4. U soukromého repozitáře (a při prvním pushi) se GitVys zeptá na přihlášení ke GitHubu: klikni na **Otevřít GitHub v prohlížeči**, zadej tam kód z okna GitVys a přístup potvrď.

Projekt, který už na disku máš, otevřeš tlačítkem **Otevřít složku** nebo přetažením složky do okna.

## 2. Pracuj a ulož práci (commit)

1. Uprav soubory ve svém editoru (VS Code, Visual Studio…), složka je ta, kterou jsi zvolil při klonu.
2. V GitVys klikni na **Změny** (v závorce je počet změněných souborů) nebo dvakrát na řádek **WIP** v grafu.
3. Vlevo jsou změněné soubory. Ty, které chceš uložit, přesuň doprava (**Přidat ▶**, **Přidat vše ▶▶** nebo dvojklik). Do commitu jde jen to, co je vpravo.
4. Napiš zprávu: krátce co a proč jsi změnil, třeba „Přidáno násobení do kalkulačky“.
5. Klikni na **Commit**.
   - Poprvé se tě GitVys zeptá na jméno a e-mail. Napiš svoje jméno a e-mail, který máš na GitHubu. Uloží se jen do tohoto projektu.

Commit je uložený jen u tebe v počítači. Na GitHub ho pošleš pushem.

## 3. Pošli práci na GitHub (push)

Klikni na **Push**. Číslo u tlačítka (**Push ↑2**) říká, kolik commitů ještě není na GitHubu.

Když GitVys hlásí, že server má commity, které ty ještě nemáš, udělej nejdřív **Pull** a pak znovu **Push**.

## 4. Stáhni práci ostatních (pull)

Klikni na **Pull**. GitVys stáhne commity spolužáků a přidá je k tvým.

- Pokud jste změnili stejné místo ve stejném souboru, vznikne **konflikt**. GitVys pull zruší, tvoje práce zůstane, jak byla, a vypíše soubory v konfliktu. Konflikty zatím neřeší: domluvte se, kdo změnu udělá, nebo zavolej vyučujícího.
- Pokud máš rozdělanou (necommitnutou) změnu v souboru, který pull potřebuje změnit, GitVys tě požádá, abys ji nejdřív commitnul.

Než začneš pracovat, udělej Pull. Ušetříš si konflikty.

## 5. Větve

- **Nová větev:** **Větev…** → napiš jméno (bez mezer, např. `oprava-menu`) → **Založit**. Zaškrtnuté „a přepnout na ni“ tě na ni rovnou přepne.
- **Přepnout na větev:** **Větev…** → vyber větev → **Přepnout** (nebo dvojklik). Větve „jen na serveru“ jsou větve spolužáků z GitHubu, přepnutím si je stáhneš.
- **Větev ze staršího commitu:** pravým tlačítkem klikni na řádek commitu v grafu → **Založit větev z tohoto commitu…**
- Novou větev pošleš na GitHub tlačítkem **Push**.

Na které větvi jsi, ukazuje vpravo nahoře „Větev: …“ a tučný rámeček vlaječky v grafu.

Aby se větve spolužáků v grafu objevily, klikni na **Načíst remote**.

## 6. Než odejdeš od školního počítače

1. Pošli práci na GitHub (**Push**).
2. Klikni vpravo dole na **Odhlásit GitHub**. Jinak by další žák na tomto počítači mohl pracovat pod tvým účtem GitHubu.
3. Zavři GitVys.

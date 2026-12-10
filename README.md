# Git Visualizer

Desktopová aplikace pro studenty: zobrazí historii Git repozitáře jako graf větví a commitů a umí v něm základní práci: commit s výběrem souborů, založení a přepnutí větve, pull a push. Otevře lokální složku i repozitář z URL (naklonuje ho do zvolené složky, nebo jen dočasně na prohlížení) a u soukromých repozitářů na GitHubu se přihlásí přes OAuth.

Návod pro žáky: [docs/NAVOD.md](docs/NAVOD.md). Řešení konfliktů, stash, revert a rebase GitVys zatím neumí.

Je napsaná v Pythonu (tkinter, GitPython) a pro Windows se vydává jako samostatný `GitVisualizer.exe`. Zdrojový kód je v `src/`, testy v `tests/`, skripty pro build .exe v `build/`, dokumentace v `docs/`.

## Spuštění

### Hotový program (Windows)

1. Nainstaluj [Git](https://git-scm.com/downloads) tak, aby byl v `PATH` (aplikace bez něj nefunguje a při startu to ohlásí). Pro klonování **soukromých** repozitářů z GitHubu je potřeba Git 2.31 nebo novější (token se předává přes `GIT_CONFIG_COUNT`).
2. Stáhni `GitVisualizer.exe` z [Releases](https://github.com/senkyr/GitVys/releases) a spusť ho. Python není potřeba, je zabalený v .exe.
3. Přetáhni do okna složku s Git repozitářem nebo URL repozitáře, případně použij tlačítka „Otevřít složku“ / „Otevřít URL“.

### Ze zdrojového kódu

- Python 3.8+ (syntaxe ověřená pro 3.8, testy běží na 3.14)
- Git

```bash
pip install -r requirements.txt
python src/main.py
```

### Build .exe

```bash
build\build-exe.bat
```

Skript nainstaluje závislosti a PyInstaller a spustí `build/build.py`. Výsledek je v `dist/`. Podrobnosti v [docs/BUILD-INSTRUCTIONS.md](docs/BUILD-INSTRUCTIONS.md).

## Upozornění

- **Přihlášení ke GitHubu zůstává po zavření aplikace uložené.** Po prvním klonu soukromého repozitáře se token uloží do `~/.gitvys/github_token` (na Windows zašifrovaný přes DPAPI vázané na účet Windows) a použije ho každý, kdo pod stejným účtem Windows aplikaci spustí. Na sdíleném školním účtu by tak další žák klonoval soukromé repozitáře předchozího. Než od počítače odejdeš, klikni vpravo dole na **„Odhlásit GitHub“**: token se smaže a aplikace si při dalším klonu soukromého repozitáře z GitHubu vyžádá nové přihlášení.
- **Verze 1.6.0 a starší tlačítko „Odhlásit GitHub“ nemají.** V nich se odhlásíš jen smazáním souboru `%USERPROFILE%\.gitvys\github_token`. Tyto verze navíc ke GitHubu použijí i přihlášení uložené v Gitu.
- **Odhlášení token na GitHubu neodvolá,** smaže jen jeho kopii v počítači. Kdo si token stihl zkopírovat, může ho používat dál. Při podezření ho odvolej na GitHubu: Settings → Applications → Authorized OAuth Apps → Revoke.
- **Přihlášení ke GitHubu, které si pamatuje sám Git, aplikace nepoužívá, ale ani nemaže.** Při klonu, stahování („Načíst remote“), pullu a pushi z `github.com` přes HTTP(S) aplikace vypíná credential helper Gitu (na Windows obvykle Git Credential Manager) i program askpass, takže soukromý repozitář naklonuje nebo stáhne jen po přihlášení v aplikaci a po „Odhlásit GitHub“ už ne. Kdo má přihlášení ke GitHubu uložené v Gitu, přihlásí se v aplikaci zvlášť. Mimo aplikaci se nic nemění: příkaz `git` v terminálu uložené přihlášení používá dál, na sdíleném účtu ho proto odeber tam, kam ho Git uložil (u Git Credential Manageru ve Správci pověření Windows). U ostatních hostů (GitLab, Bitbucket a další) aplikace vlastní přihlášení nemá a přihlášení uložené v Gitu používá.
- **Tři cesty ke GitHubu jdou mimo přihlášení v aplikaci.** Adresa SSH (`git@github.com:…`) se klonuje klíčem SSH z profilu uživatele; soubor `_netrc` v domovské složce s údaji pro `github.com` použije Git sám; a stejně tak přihlašovací údaje zapsané přímo v nastavení Gitu (`http.extraHeader`, `url.*.insteadOf`). Soukromý repozitář se pak naklonuje bez přihlášení v aplikaci i po odhlášení. Na sdíleném účtu proto klíče SSH, `_netrc` ani takové nastavení nenechávej.
- **Token má OAuth scope `repo`,** tedy plný zápis do všech soukromých repozitářů přihlášeného uživatele, nejen do toho, se kterým aplikace pracuje. Užší oprávnění by šlo jen přes GitHub App. Na počítači, kterému nevěříš, se proto nepřihlašuj a na sdíleném se vždy odhlas.
- **Dočasný klon se zavřením smaže, i s prací v něm.** Klon z URL bez vyplněného pole „Kam naklonovat“ (i soukromého repozitáře) je v dočasné složce `%TEMP%\gitvys_instance_*` a smaže se při zavření repozitáře nebo aplikace; odhlášení ho nezavírá. Jsou-li v něm commity, které nejsou na serveru, nebo neuložené změny, aplikace se před zavřením zeptá. Když aplikace spadne, zůstane tam do jejího příštího spuštění. Na sdíleném počítači proto před odchodem aplikaci zavři. Na práci klonuj do složky.
- **Klon do zvolené složky zůstává.** Aplikace ho při zavření nemaže, je to běžný repozitář. Na sdíleném účtu Windows ho uvidí každý, kdo se pod účtem přihlásí, soukromý repozitář proto klonuj do složky, kterou ostatní nevidí, nebo ho po práci smaž.
- **Pull a push mění repozitář i server.** Pull stáhne změny z `origin` a začlení je do aktuální větve: bez vlastních commitů ji posune, jinak vytvoří merge commit. Skončí-li sloučení konfliktem, aplikace ho zruší a repozitář vrátí do stavu před pullem, konflikty zatím neřeší. Push pošle aktuální větev do `origin` (novou větev tam založí a nastaví sledování), přepsat historii na serveru (force-push) neumí. Pull i push jdou jen na povolené hosty (stejný seznam jako u klonu, viz Funkce), remote s jinou adresou včetně místní cesty aplikace odmítne. Pracuje jen s remote jménem `origin`.
- **Autora commitů aplikace zapisuje do repozitáře, ne do Gitu.** Jméno a e-mail z dialogu „Změny a commit“ jdou do `.git/config` repozitáře (`git config --local`). Globální nastavení Gitu zůstává, jak je, a commity v jiných repozitářích na tomtéž účtu Windows se dál zapisují pod ním. Pro shodu s GitHubem použij e-mail, který máš na GitHubu.
- **Verze do 1.5.0 včetně nepoužívat.** Vkládají token do URL klonu (skončí v `.git/config` klonu a v textu chyb), ukládají ho jako čitelný text a přetažením URL na graf v nich jde obejít seznam povolených hostů.
- **„Načíst remote“ stahuje ze serveru a zapisuje do složky `.git` otevřeného repozitáře.** Tlačítko spustí `git fetch --prune origin`: stáhne nové commity a přepíše remote-tracking větve `origin/*`, a větve, které na serveru už nejsou, z nich odstraní. Místní větve, pracovní složku ani rozpracované změny nemění. Stahuje jen z povolených hostů (stejný seznam jako u klonu, viz Funkce) a z remote jménem `origin`. Když se stáhnout nepodaří (bez sítě, nepovolený host, odmítnuté přihlášení), graf ukáže naposledy stažený stav a aplikace na to upozorní. Refresh (F5) ze sítě nestahuje. Verze 1.6.0 a starší nestahovaly vůbec a ukazovaly jen stav z posledního `git fetch` nebo `git pull`.
- **Se starším Gitem než 2.31 přihlášení v aplikaci nefunguje.** Git token od aplikace nepřevezme, klon soukromého repozitáře skončí chybou autentizace i po úspěšném přihlášení a hláška na verzi Gitu neupozorní. Starý Git také ignoruje vypnutí credential helperu, takže ke GitHubu použije přihlášení, které má uložené sám. Aktualizuj Git.
- **Překlep v adrese repozitáře na GitHubu vypadá jako chybějící přihlášení.** GitHub u neexistujícího repozitáře odpovídá stejně jako u soukromého, takže aplikace otevře přihlašovací dialog a uložené přihlášení smaže. Zkontroluj adresu a přihlas se znovu.

## Funkce

- **Lokální repozitář:** přetažením složky nebo přes dialog.
- **Repozitář z URL:** HTTPS nebo SSH (`git@host:user/repo.git`) z povolených hostů: GitHub, GitLab, Bitbucket, Codeberg, gitea.io, sr.ht (i jejich subdomény). S vyplněným polem „Kam naklonovat“ vznikne v dané složce podsložka se jménem repozitáře a s klonem se dál pracuje jako s lokální složkou (cílová podsložka musí být prázdná nebo neexistovat). Bez něj se klonuje do dočasné složky (každá spuštěná instance má vlastní `%TEMP%/gitvys_instance_*` se zámkem), která se smaže při zavření repozitáře nebo aplikace. Po pádu aplikace se zbytky uklidí při dalším startu; klony jiné běžící instance zůstanou. URL s přihlašovacími údaji (`https://user:heslo@...`) se odmítají.
- **Soukromé repozitáře na GitHubu:** když klon selže kvůli přihlášení, aplikace otevře přihlášení přes GitHub (OAuth Device Flow). Token:
  - se používá jen pro `https://github.com`, nikdy pro jiné hosty ani přes `http://`;
  - se Gitu předává hlavičkou přes proměnné prostředí, takže se neobjeví v URL, v `.git/config` klonu ani v chybových hláškách;
  - se ukládá do `~/.gitvys/github_token`: na Windows zašifrovaný přes DPAPI (vázaný na účet uživatele), jinde jako soubor s právy 0600;
  - pokud ho GitHub odmítne (odvolaný, vypršelý), smaže se a aplikace požádá o nové přihlášení;
  - je jediné přihlášení, které aplikace ke GitHubu použije: credential helper Gitu a askpass jsou pro `github.com` vypnuté;
  - smaže tlačítko „Odhlásit GitHub“ ve stavovém řádku. Klonování, které token získalo před odhlášením, se zruší a token neuloží.
- **Graf:** commity seřazené podle času, ale potomek je vždy nad rodičem (jako `git log --date-order`), takže graf nerozbijí ani rozjeté hodiny autora. Každá větev má vlastní barvu a sloupec; sloupce se recyklují, až skončí větev i její spojnice.
- **Velké repozitáře:** na canvas se kreslí jen řádky kolem viditelné části (při scrollování se dokreslují), takže ani desetitisíce commitů nevytvoří statisíce položek canvasu. Šířky sloupců se nad 2000 commitů odhadují ze šířek znaků.
- **Merge větve:** větve, které po sloučení zmizely, se kreslí jako světlejší samostatná odbočka.
- **Tagy** s emoji ikonou; u anotovaných tagů tooltip se zprávou.
- **Vlaječky větví:** každá větev má vlaječku u commitu, na který ukazuje. Ukazuje-li na jeden commit víc větví (čerstvě založená větev, větev sloučená fast-forwardem), stojí vlaječky vedle sebe. Aktuální větev má tučný rámeček; po `git checkout <hash>` ho nese vlaječka `HEAD`.
- **Neuložené změny** (staged/working/untracked) jako pseudo-commit „WIP“ nad commitem, na kterém stojíš.
- **Lišta operací:** „Změny“ (počet změněných souborů), „Větev…“, „Pull ↓n“ a „Push ↑n“ (kolik commitů je ke stažení a k odeslání podle naposledy staženého stavu serveru) a aktuální větev.
- **Změny a commit:** dialog se změněnými soubory vlevo a připravenými ke commitu (stage) vpravo; přesun tlačítky nebo dvojklikem, zpráva, Commit (Ctrl+Enter). Otevře ho i dvojklik na řádek WIP. Autor commitů jde změnit a zapisuje se jen do repozitáře (viz Upozornění).
- **Větve:** dialog „Větev…“ přepne na místní větev i na větev, která je jen na serveru, a založí novou větev. Pravé tlačítko na řádku grafu nabídne založení větve z daného commitu a přepnutí na větve, které na něj ukazují. Přepnutí, které by přepsalo neuložené změny, aplikace odmítne a soubory vypíše.
- **Pull a push** aktuální větve (viz Upozornění).
- **Remote větve:** tlačítko „Načíst remote“ (u repozitáře z URL „Načíst větve“) stáhne aktuální stav ze serveru (`git fetch`, viz Upozornění) a zobrazí i větve `origin/*`.
- **Refresh (F5)** znovu načte repozitář z disku, ze sítě nestahuje.
- **Sloupce tabulky** (zpráva, autor, e-mail, datum) jdou roztáhnout tažením oddělovače; tooltipy u zkrácených textů.
- **Čeština/angličtina** a **světlý/tmavý režim**; volby se ukládají do `~/.gitvys/settings.json`.
- **Kontrola Gitu při startu** s návodem, když chybí.

## Screenshot

![Git Visualizer](docs/screenshot.png)

## Testy

```bash
pytest tests/ -q
pytest tests/ --cov=src --cov-report=html   # coverage (potřebuje pytest-cov)
```

Většina testů je jednotková s mocky GitPythonu a tkinteru. `tests/integration/test_real_repository.py` staví skutečné repozitáře přes `git` v dočasné složce a ověřuje celé načtení i vlastnosti grafu (hrany vedou jen dolů, větve se v jednom sloupci nepřekrývají). `tests/integration/test_large_repository.py` vyrobí přes `git fast-import` repozitář s ~12 000 commity a ověří virtualizované kreslení (běží řádově deset sekund). Testy vytvářejí skrytá okna Tk, takže potřebují funkční tkinter; když je stroj zároveň vytížený něčím jiným, občas některý test spadne už na startu Tk (`TclError: Can't find a usable init.tcl`) a opakované spuštění projde. Strategie testování: [docs/TESTING_STRATEGY.md](docs/TESTING_STRATEGY.md).

## Struktura projektu

```
src/
├── main.py                   # vstupní bod, kontrola Gitu
├── auth/
│   ├── github_auth.py        # OAuth Device Flow (GitHub)
│   ├── token_storage.py      # uložení tokenu (DPAPI / 0600)
│   └── git_credentials.py    # whitelist URL, předání tokenu Gitu, čištění tajemství z textů
├── gui/
│   ├── main_window.py        # hlavní okno a rozvržení
│   ├── repo_manager.py       # načítání, klonování, refresh ve vláknech, odhlášení
│   ├── git_actions.py        # operace (commit, větve, pull, push) ve vláknech
│   ├── changes_dialog.py     # dialog Změny a commit, autor commitů
│   ├── branch_dialog.py      # dialog Větve
│   ├── temp_clones.py        # dočasné složky klonů, zámek instance
│   ├── graph_canvas.py       # canvas s grafem, scrollování
│   ├── drag_drop.py          # úvodní obrazovka, drag & drop, dialog URL
│   ├── auth_dialog.py        # dialog přihlášení ke GitHubu
│   └── ui_components/        # přepínač jazyka a tématu, statistiky, lišta operací
├── repo/
│   ├── repository.py         # fasáda GitRepository
│   ├── operations.py         # operace, které repozitář mění (stage, commit, větve, pull, push)
│   ├── parsers/              # commity, přiřazení větví, tagy
│   └── analyzers/            # detekce merge větví
├── visualization/
│   ├── layout.py             # pořadí řádků a přidělení sloupců větvím
│   ├── graph_drawer.py       # orchestrace kreslení
│   ├── drawing/              # spojnice, uzly, tagy, vlaječky větví
│   ├── ui/                   # sloupce, tooltipy, práce s textem
│   └── colors.py
└── utils/                    # datové struktury, konstanty, logování, témata, překlady
build/                        # build skripty (PyInstaller), ikona
docs/                         # instalace, build, design, changelog, testovací strategie
tests/                        # unit/ a integration/
```

## Technologie

- Python + tkinter (graf se kreslí na `tk.Canvas`)
- GitPython (čtení repozitáře; volá `git`)
- tkinterdnd2 (drag & drop)
- requests (komunikace s GitHub OAuth)

## Další dokumentace

- [docs/INSTALLATION.md](docs/INSTALLATION.md) – instalace ze zdrojového kódu
- [docs/BUILD-INSTRUCTIONS.md](docs/BUILD-INSTRUCTIONS.md) – build .exe
- [docs/DESIGN.md](docs/DESIGN.md) – architektura
- [docs/CHANGELOG.md](docs/CHANGELOG.md) – historie verzí
- [CLAUDE.md](CLAUDE.md) – instrukce pro Claude Code
- [LICENSE.md](LICENSE.md) – licence

# Vedlejší úkoly – návrh ke schválení

Stav k 20. 12. 2026: **všechno je připravené, ale zatím není zapojené do hry.** Postavy, úkoly, rozhovory a okna
existují jako hotový kód a data a dají se vyfotit (`--only=quests`). Ve hře se zatím neobjeví, dokud je
nezapojíme (viz „Co zbývá zapojit“ na konci).

Obsah složky:

| Soubor | Co v něm je |
|---|---|
| `README.md` | tenhle přehled (česky) |
| `QUESTS.md` | **všech 66 úkolů**: tabulka a pod ní každý úkol celý (nabídka, otázky, kroky, čekání, odevzdání, volba, deník, odměny) |
| `NPCS.md` | **všech 18 postav**: vzhled, hlas, pozdrav, hlášky, jejich úkoly |
| `npc_sheet.jpg` | všechny postavy vedle sebe, jak je kreslí Godot, i s počty trojúhelníků |
| `npc_<id>.jpg`, `npc_<id>_home.jpg` | každá postava zblízka a doma ve světě |
| `play_*.jpg`, `talk_*.jpg`, `journal_*.jpg`, `map_*.jpg`, `banner_*.jpg` | ukázky ze hry: značky nad hlavou, rozhovor, deník, mapa, oznámení |

Texty ve hře jsou anglicky (jako zbytek hry), tenhle přehled je česky.

---

## 1. Postavy (18)

Každá postava má svůj domov ve světě, vlastní model (stejná kostra jako hrdina, takže se hýbe stejně
přirozeně), pohyby **idle / walk / talk / wave** a 2–5 úkolů. Jsou to obyčejní lidé z Wildwoodu,
unavení, zocelení a trochu podivní, vše v našem stylu.

| Postava | Kdo to je | Kde žije | Úkolů |
|---|---|---|---|
| **Old Bram** | starý správce statku, dlouhé šedé vousy, čepice, hůl | Old Homestead (start) | 5 |
| **Maud Hollins** | vdova z Hollow Farm, šátek, zástěra, košík | Hollow Farm | 5 |
| **Tor Ashby** | kovář, holá hlava, kožená zástěra, kladivo | u statku | 4 |
| **Wren** | bylinkářka, zrzavý cop, zelený plášť | Lake Cabin | 5 |
| **Fenwick** | starý rybář, široký klobouk, prut | Mirror Tarn | 3 |
| **Edric Tamsworth** | lovec, kapuce, kožešina, luk | Trapper's Cabin | 4 |
| **Tansy** | malá holka, dřevěný meč, hledá psa | Southern Farm | 3 |
| **Hobb** | potulný kupec s krosnou a lucernou | na cestě | 4 |
| **Captain Aldous Grey** | starý voják, rudý tabard, meč | Beacon Tower | 4 |
| **Sister Ysolde** | poutnice v kápi, lucerna | Ancient Forest Shrine | 4 |
| **Nan Greaves** | bažinná stařena, černý klobouk, hůl | Crone's Bog | 4 |
| **Ingrith** | učenka, drdol, kniha | The Old Stones | 4 |
| **Gideon Ashe** | přeživší z vypálené vesnice | Ashford | 3 |
| **Rook** | dezertér, kápě, dýka | Cutthroat Camp | 3 |
| **Brother Cuthbert** | tlustý mnich, tonzura, kniha | Ancient Ruins | 3 |
| **Mother Elm** | duch lesa: kůra místo kůže, šaty z břečťanu | The Elder Oak | 3 |
| **Grimble** | goblin vyhnanec (model goblina) | u tábora goblinů | 3 |
| **The Lantern Man** | duch vojáka, jen v noci, průsvitný (model Aldouse) | Field of Crows | 2 |

Postavy jsou lehké, upečené a připravené do hry: kolem **15–25 tisíc trojúhelníků** a jedna textura 1024 px.
Psa Biscuita a medvídě z úkolů zatím zastupují zmenšený vlk a medvěd.

## 2. Úkoly (66)

* **Úrovně 1–12**, rozložené po celém světě: od prvních kroků u statku až po Korumpovaný les.
* **18 skupin** podle míst (v deníku se tak i řadí).
* **Řetězy**: 36 úkolů navazuje na předchozí (např. Bram: *Kindling → A Roof of Your Own → Smoke on the Hill*).
* **Typy kroků** (pro pestrost se mísí):

| Krok | Kolikrát | Příklad |
|---|---|---|
| nasbírat (věci v batohu, při odevzdání se odeberou) | 53 | *Gather Wolf Pelt 0 / 2* |
| použít věc ve světě (E) | 36 | *Light the beacon · Beacon Tower* |
| dojít na místo | 26 | *Go to Silver Lake* |
| porazit nepřátele | 26 | *Defeat Wolves 3 / 5* |
| promluvit s někým | 22 | *Speak with Captain Aldous Grey* |
| najít věc (stojí ve světě jen kvůli úkolu) | 20 | *Find Maud's wedding ring* |
| postavit (kladivem, poblíž zadavatele) | 9 | *Build a fence 0 / 6* |
| vyrobit | 8 | *Make Wood Block 0 / 10* |
| doprovodit postavu | 6 | *Walk with Old Bram to Still Pond* |
| počkat na noc | 6 | *Wait for nightfall* |

* **Volby**: *Rook's Choice*. Co řekneš o dezertérovi (uteč / přiveď ho kapitánovi / ať to odčiní),
  to změní odměnu a otevře jiný další úkol.
* **Noční úkoly**: Lantern Man se ukáže jen v noci, Wren potřebuje měsíční květ za tmy, Ysolde drží noční hlídku.
* **Odměny**: XP, mince a věci z naší hry (lektvary, jídlo, stavební materiály, nábytek, výbava, i vzácné kusy).

Pár ukázek (celé znění je v `QUESTS.md`):

> **Seven Sheep** (Maud, lv 2): *„Wolves took three of my ewes this week…“* → poraz 5 vlků, přines 2 vlčí kožešiny → 90 XP, 20 mincí, 2× dušené.
>
> **A Roof of Your Own** (Bram, lv 2): naučí stavění, vyrob 20 dřevěných bloků, postav základy, 6 stěn, střechu → postel a došky.
>
> **Rook's Choice** (Rook, lv 8): tři konce, každý s jinou odměnou a jiným pokračováním.

## 3. Jak to vypadá ve hře

**Značky nad hlavou** (vidět zdálky, mírně se pohupují):
* zlatý **!** = má pro tebe nový úkol
* zlatý **?** = úkol je splněný, běž ho odevzdat
* bledý **?** = úkol máš, ještě není hotový

Zblízka se místo značky ukáže jméno a titul. Postava se k tobě otočí, zamává, když jí neseš splněný úkol,
a občas utrousí hlášku nad hlavou (*„Wolves took three of my ewes this week.“*).

**Rozhovor** (E u postavy): nahoře a dole se objeví černé pruhy jako ve filmu, kamera přijede blíž přes rameno.
Dole je panel se jménem a tím, co postava říká (text se vypisuje jako řeč, kliknutím nebo mezerníkem se ukáže celý).
Odpovídá se klávesami **1–4** nebo myší. Vpravo je **karta úkolu**: název, úroveň, kroky a odměny s ikonami.
Lze se doptávat (*Ask: …*), přijmout, nebo odmítnout. Při odevzdání se ukáže „You receive“ s odměnami,
u volby místo toho možnosti s ◆.

**Sledování úkolů na obrazovce** (vpravo pod minimapou, bez rámečku, jen text se stínem): až 3 sledované úkoly,
u každého jen aktuální krok s počtem (*Defeat Wolves 3 / 5*), hotové kroky přeškrtnuté. Když se krok posune,
krátce zazáří zlatě. Hotový úkol ukáže *Return to Maud Hollins*.

**Deník (J)**: kniha o dvou stranách. Vlevo záložky *Active / Ready / Done* a úkoly seřazené podle míst
(zlatý kosočtverec = sledovaný). Vpravo vybraný úkol: od koho a odkud je, text deníku, kroky
(další kroky schované jako „…“), odměny a tlačítka **Track** a **Show on map**. U hotových úkolů je vidět i tvoje volba.

**Mapa a minimapa**: ! a ? u postav, zlatý kroužek tam, kde se má udělat sledovaný krok. Na minimapě
ukazuje šipka na okraji, když je cíl mimo ni.

**Oznámení** uprostřed nahoře (stejné jako „Level up“): *Quest Accepted* a *Quest Complete* s XP.

## 4. Co je hotové (kód a data)

| Část | Soubor |
|---|---|
| obsah všech postav a úkolů (jediný zdroj, mění se jen tady) | `tools/quests/quest_plan.py` |
| generátor dat → `data/npcs/*.tres`, `data/quests/*.tres` | `tools/quests/build_quests.py` |
| generátor seznamů → `docs/quests/QUESTS.md`, `NPCS.md` | `tools/quests/quest_docs.py` |
| modely postav (Blender, na hrdinově kostře) | `archive/hero_adventurer/meshy_people/` (`ours.py`, `wardrobe.py`, `install.py`) → `assets/source_models/npcs/` |
| data postavy a úkolu | `scripts/quests/npc_definition.gd`, `quest_definition.gd` |
| logika úkolů: přijetí, kroky, odevzdání, odměny, sledování, ukládání | `scripts/quests/quest_log.gd` |
| postava ve světě, značka nad hlavou | `scripts/quests/npc_actor_3d.gd`, `quest_marker_3d.gd` |
| okno rozhovoru, odměny, sledování, deník | `scripts/ui/dialogue_window.gd`, `quest_rewards.gd`, `quest_tracker.gd`, `quest_journal.gd` |
| značky úkolů na mapách (volitelné, bez nich se mapa nemění) | `scripts/ui/map_view.gd` (`quest_pins`) |
| fotky | `scripts/main/showcase_quests.gd` (`--only=quests`) |
| test (data, cíle kroků, přijetí → splnění → odevzdání → uložení, volba) | `tools/tests/test_world3d.gd` `_test_quests` |

## 5. Co zbývá zapojit (po schválení)

1. Postavit postavy do světa a připojit E na rozhovor (`main_3d.gd`), J na deník, sledování úkolů do HUD.
2. Napojit události hry na `QuestLog`: zabití, sebrání, vyrobení, stavba, místa (jako u objevování míst).
3. **Věci k úkolům** (najít / použít): zatím zastoupené modely z naší sady (krabice, pytle, kříže, zvon…).
   Doplnit 4 nové: truhlička (`quest_box_01`), zavázaný uzlík se slabou září (`quest_bundle_01`), klobouk strašáka a pytlík semínek.
4. Doprovod (*follow*): postava jde po cestě a čeká na hráče.
5. Uložení `QuestLog` do hry (`save_state` / `load_state` už jsou).

## 6. Otázky ke schválení

* Líbí se postavy? Některou předělat (obličej, oblečení, barvy)?
* Je to správné množství úkolů, nebo ubrat či přidat?
* Klávesa **J** pro deník je OK?
* Rozhovor s filmovými pruhy a kamerou přes rameno, nebo jen panel dole bez změny kamery?

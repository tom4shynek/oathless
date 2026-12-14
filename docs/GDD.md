# WILDEROOT — Game Design Document

- **Verze:** 1.0
- **Status:** Initial development specification
- **Engine:** Godot 4.x
- **Language:** GDScript
- **Target:** PC first, iOS later

> Pozn.: repozitář a pracovní název projektu jsou zatím `oathless` / OATHLESS.

---

## 1. Vize hry

WILDEROOT je singleplayer survival RPG s otevřeným světem. Hráč v něm objevuje neznámou krajinu, sbírá suroviny, vyrábí předměty, staví vlastní základnu, rozvíjí postavu a postupně obnovuje opuštěnou civilizaci.

Hlavní pilíře hry:

- **Explore** – objevování světa, biomů, jeskyní a ruin.
- **Build** – vytváření vlastní základny a osady.
- **Craft** – výroba nástrojů, zbraní, vybavení a nábytku.
- **Survive** – zdraví, jídlo, nebezpečí a příprava na průzkum.
- **Progress** – levelování, schopnosti, vybavení a nové možnosti.
- **Discover** – příběh, NPC, questy a tajemství světa.

Hráč by měl mít pocit, že si postupně vytváří vlastní svět, nikoliv jen plní předem připravené úkoly.

## 2. Herní svět

### 2.1 Struktura světa

Svět bude jeden propojený open world bez načítacích obrazovek mezi hlavními oblastmi. Každý biom bude mít:

- vlastní vizuální identitu,
- specifické suroviny,
- unikátní rostliny a zvířata,
- vlastní nepřátele,
- speciální crafting materiály,
- tajná místa a objevy.

### 2.2 Plánované biomy

| Biom | Charakteristika |
|---|---|
| Greenhaven | Výchozí lesní oblast |
| Mosswood | Hustý, starý les |
| Ashlands | Suchá a kamenitá oblast |
| Frostvale | Zasněžená krajina |
| Deep Hollows | Jeskynní systém |
| Sunken Marsh | Bažiny a mokřady |

První hratelná verze bude obsahovat pouze Greenhaven.

### 2.3 World design

Svět bude ručně navržený a doplněný procedurálními prvky.

| Ručně navržené | Procedurální |
|---|---|
| Hlavní cesty | Variace vegetace |
| Důležitá místa | Rozmístění běžných surovin |
| Ruiny | Drobné environmentální detaily |
| Dungeony | |
| Vesnice | |
| Speciální příběhové lokace | |

## 3. Hráč a RPG systém

### 3.1 Základní atributy

| Atribut | Význam |
|---|---|
| Health | Maximální zdraví |
| Stamina | Výdrž při aktivitách |
| Strength | Síla fyzických útoků |
| Agility | Rychlost a mobilita |
| Intelligence | Síla speciálních schopností |
| Defense | Odolnost |

### 3.2 Levelování

- Hráč získává XP za průzkum, crafting, questy a souboje.
- Každá nová úroveň přináší skill point.
- Skill pointy se používají k odemykání schopností.
- Maximální úroveň zatím není stanovena.

### 3.3 Skill tree

Tři základní větve:

- **Warrior** – silnější útoky, vyšší odolnost, lepší práce s těžkými zbraněmi.
- **Ranger** – rychlost, úhyby, luky a vzdálené útoky.
- **Survivor** – efektivnější sběr, lepší crafting, vyšší efektivita jídla a regenerace.

## 4. Combat systém

Souboje budou aktivní, dynamické a založené na načasování.

Základní mechaniky:

- basic attack,
- heavy attack,
- dodge,
- stamina management,
- speciální schopnosti,
- různé typy zbraní.

První verze:

- jeden základní typ zbraně,
- jeden základní nepřítel,
- útok,
- úhyb,
- zdraví hráče a nepřítele,
- jednoduchá AI.

Souboj musí být čitelný, responzivní a dobře ovladatelný.

## 5. Building systém

Building bude jeden z hlavních pilířů hry. Kombinuje grid-based a volné umisťování.

### 5.1 Grid building

Na pevnou mřížku se umisťují podlahy, stěny, střechy, dveře a základní konstrukce.

### 5.2 Free placement

Volně se umisťují nábytek, dekorace, rostliny, osvětlení a menší předměty.

### 5.3 Building workflow

1. Hráč otevře stavební menu.
2. Vybere konstrukci.
3. Zobrazí se její průhledný preview.
4. Hráč zvolí pozici.
5. Systém zkontroluje kolize a požadavky.
6. Po potvrzení odečte materiály.
7. Objekt se umístí do světa.

Umístěné objekty musí být možné odstranit a znovu získat část materiálu.

## 6. Inventory a crafting

### 6.1 Inventory

Inventář bude mít:

- sloty,
- stackování předmětů s maximální velikostí stacku,
- přesouvání předmětů,
- hotbar,
- equipment slots,
- popis předmětů.

### 6.2 Kategorie předmětů

Resources, Tools, Weapons, Food, Materials, Furniture, Equipment, Quest items.

### 6.3 Crafting

Crafting bude založený na receptech. Příklady:

| Výsledek | Suroviny |
|---|---|
| Wooden Workbench | 10× Wood, 5× Stone |
| Stone Axe | 5× Wood, 3× Stone |
| Wooden Floor | 4× Wood |

Recepty budou definované jako samostatná data, nikoliv pevně zapsané v logice inventáře.

## 7. Survival systém

Základní potřeby jsou Health, Stamina a Food. Jídlo poskytuje regeneraci nebo dočasné bonusy.

V první verzi nebude potřeba řešit žízeň, teplotu ani složité survival mechaniky. Ty by zbytečně komplikovaly první prototyp.

## 8. NPC a osada

Pozdější rozšíření:

- NPC mají vlastní identitu.
- Hráč je může pozvat do osady.
- NPC mohou dostat vlastní dům.
- Některé NPC mají specifické profese.
- Profesní NPC mohou odemykat nové recepty.
- Osada může postupně růst.

NPC systém není součástí prvního prototypu.

## 9. Quest systém a příběh

Questy budou rozděleny na main quests, side quests, discovery quests a NPC quests.

Příběh bude odhalován postupně prostřednictvím ruin, předmětů, NPC a prostředí.

## 10. Ukládání

Hra musí ukládat:

- pozici hráče,
- inventář,
- atributy a XP,
- postavené objekty,
- sesbírané suroviny,
- stav questů,
- stav světa.

Systém ukládání musí být připravený už v architektuře první verze.

---

# TECHNICAL SPECIFICATION

## 11. Technologický stack

| Technologie | Účel |
|---|---|
| Godot 4.x | Herní engine |
| GDScript | Herní logika |
| Claude Code | AI vývoj |
| Git | Verzování |
| Figma | UI design |
| SVG / PNG | Grafické assety |
| Xcode | iOS export |

### 11.1 Herní rendering

- 2D renderer.
- Moderní ilustrované textury.
- Dynamic lighting.
- 2D shadows.
- Y-sorting.
- Smooth camera follow.
- TileMapLayer pro prostředí.

Doporučená pracovní základní rozlišovací plocha je 1280 × 720. Grafika musí zůstat čitelná při různých rozlišeních a poměrech stran.

### 11.2 Architektura

Projekt bude modulární a datově orientovaný. Hlavní moduly:

| Modul | Části |
|---|---|
| Player | Movement, Combat, Stats, Equipment |
| World | World generation, Biomes, Resource nodes, Environment |
| Inventory | Items, Slots, Stacking, Equipment |
| Crafting | Recipes, Crafting stations, Requirements |
| Building | Placement, Grid snapping, Free placement, Collision validation |
| Progression | XP, Levels, Skill tree |
| Game systems | Save manager, Game manager, Audio manager, UI manager |

### 11.3 Doporučená struktura souborů

```
WILDEROOT/
├── CLAUDE.md
├── project.godot
├── assets/      characters/ environment/ buildings/ items/ enemies/ animations/ audio/ ui/
├── scenes/      main/ player/ world/ enemies/ buildings/ items/ ui/
├── scripts/     player/ world/ inventory/ crafting/ building/ combat/ progression/
├── data/        items/ recipes/ buildings/ enemies/
├── systems/     game_manager.gd save_manager.gd audio_manager.gd
└── docs/        GDD.md TECHNICAL_SPEC.md DEVELOPMENT_LOG.md
```

### 11.4 Datový model

Items, recipes a buildings budou reprezentovány pomocí Godot Resources. Příklad:

```gdscript
class_name ItemDefinition
extends Resource

@export var id: String
@export var display_name: String
@export var description: String
@export var icon: Texture2D
@export var max_stack: int = 99
@export var category: String
```

Důležité: herní systémy nesmí být závislé na názvech předmětů. Každý předmět musí mít stabilní unikátní ID.

### 11.5 Komunikace mezi systémy

Pro komunikaci mezi nezávislými moduly se používají Godot signals. Například:

- Inventory: `item_added`
- Player: `health_changed`
- Building: `building_placed`
- Progression: `level_up`

Tím se omezí přímé závislosti a budoucí změny budou jednodušší.

### 11.6 Mobilní připravenost

I když první vývoj probíhá na PC, od začátku musíme počítat s iOS:

- oddělit herní logiku od vstupního zařízení,
- podporovat myš, klávesnici i touch input,
- používat adaptivní UI,
- optimalizovat množství aktivních objektů,
- omezit náročné světelné efekty,
- ukládat postup bezpečně a pravidelně.

---

# MVP DEVELOPMENT PLAN

## 12. První hratelná verze

Cílem je vytvořit malou, ale kompletní herní smyčku.

| Funkce | Priorita |
|---|---|
| Player movement | P0 |
| Camera follow | P0 |
| Testovací prostředí | P0 |
| Resource gathering | P0 |
| Inventory | P0 |
| Basic crafting | P0 |
| Building placement | P0 |
| Save/load | P0 |
| Basic combat | P1 |
| XP system | P1 |
| NPC | P2 |
| Procedural world | P2 |
| Multiplayer | Mimo scope |

- **P0** je nezbytné pro první prototyp.
- **P1** je následná rozšiřující fáze.
- **P2** je budoucí rozšíření.

## 13. Akceptační kritéria prototypu

Prototyp je funkční, pokud hráč dokáže:

1. Spustit hru a pohybovat se po mapě.
2. Přijít ke stromu a získat dřevo.
3. Přijít ke kameni a získat kámen.
4. Otevřít inventář a vidět nasbírané suroviny.
5. Vyrobit pracovní stůl.
6. Umístit pracovní stůl do světa.
7. Postavit základní podlahu a stěnu.
8. Ukončit hru a znovu načíst uložený postup.
9. Použít základní útok a úhyb.
10. Získat zkušenosti a zvýšit úroveň.

Nejdříve musí fungovat herní logika. Grafické assety lze postupně nahrazovat kvalitnějšími ilustracemi.

---

# CLAUDE CODE — DEVELOPMENT RULES

## 14. Pravidla práce s AI

- Nikdy nevytvářet celý systém bez předchozího návrhu.
- Před implementací vysvětlit architekturu.
- Každý systém musí být samostatně testovatelný.
- Nepřepisovat funkční systémy bez důvodu.
- Používat typované GDScript proměnné a návratové hodnoty.
- Nehardcodovat herní obsah do systémové logiky.
- Dodržovat existující strukturu projektu.
- Po každé implementaci spustit relevantní testy a kontrolu chyb.
- Aktualizovat `DEVELOPMENT_LOG.md`.
- Před většími změnami navrhnout plán a počkat na schválení.

## 15. Definition of Done

Funkce je hotová pouze tehdy, když:

- je implementovaná,
- funguje v Godotu,
- nemá známé runtime chyby,
- je otestovaná,
- má aktualizovanou dokumentaci,
- nezničila existující funkce.

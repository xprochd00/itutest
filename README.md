# ITU – učenie otázok

Jednoduchá webová aplikácia na učenie testových otázok z predmetu ITU (FIT VUT).
Otázky sú vytiahnuté z `exam_otazky.zip`. V `questions.json` sú len otázky s možnosťami (ako na teste) a z nich len tie dôležité: z rokov 2025/26 alebo opakujúce sa vo viacerých ročníkoch (`ALL=1` pri generovaní = bez tohto výberu).

**Spustenie:** stačí otvoriť stránku na GitHub Pages (Settings → Pages → Deploy from a branch → vetva, priečinok `/ (root)`).
Lokálne: `python3 -m http.server` v koreni repozitára a otvoriť http://localhost:8000.

## Funkcie
- **Učenie** – nové otázky idú náhodne; pri chybe sa otázka vráti po 5 iných otázkach. Otázka je naučená po 2 správnych odpovediach po sebe (aj pri správnej odpovedi napoprvé príde ešte raz o 5 otázok). Naučené otázky sa potom pýtajú už len náhodne (~10 %), pri chybe sa vrátia medzi učené.
- **Test** – 20 náhodných alebo všetky otázky, vždy zamiešané (každý nový test iný výber/poradie); buď všetko na jednej stránke s vyhodnotením na konci, alebo po jednej otázke s okamžitou kontrolou. Po teste sa dajú zopakovať chybné. Rozpracovaný test sa ukladá; neovplyvňuje postup v učení.
- **Všetky otázky** – prehľad so správnymi odpoveďami a vyhľadávaním.
- Postup sa ukladá v prehliadači (localStorage). Ovládanie klávesnicou: `1–9` výber, `Enter` kontrola / ďalšia.

## Pregenerovanie otázok
```
pip install pymupdf
unzip exam_otazky.zip -d otazky
python3 tools/build.py raw.json && python3 tools/final.py raw.json questions.json
```
Správne odpovede sa čítajú zo zeleného zvýraznenia v PDF, z riadkov „Správná odpověď je:“ a z `[X]` v markdowne.
Naskenovaný `itu2025.pdf` (len obrázky) a tabuľka `test_prep.pdf` nie sú zahrnuté.

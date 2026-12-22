# Wijzigingen

## 3.5.5 (22 december 2026)

- `BOUWPAKKET.md` zegt nu eerlijk waar je invoer heen gaat: de skill draait in jouw eigen Claude-account en wat je typt gaat naar Anthropic, de maker van Claude, niet naar Praktijkwerkbank of Jens Kemna. Er stond "op jouw computer". Aan de skill zelf verandert niets.

## 3.5.4 (22 december 2026)

- De pdf wijst de juiste kop en plek aan als de reden ook een andere variant noemt, zoals "de tweede, omdat de eerste te breed is". Is niet te zien welke je bedoelt, dan krijg je een melding.
- In de pdf staat weer een punt tussen de aanrader en de zin erna, en een rechte streep in "Wat ik zag" kapt de tekst niet meer af.
- De schermafbeelding blijft niet meer hangen bij een pagina die niet klaar komt met laden of een site die niet antwoordt.
- Een onbereikbare site of een foutpagina (zoals een 404) wordt niet meer als geslaagde schermafbeelding opgeslagen.
- Een verkeerd pad, een kapotte `afzender.json` of een ontbrekende foto geeft een melding in gewone taal.
- Zoekwoorden: woorden die alleen in je export van de Zoekwoordplanner staan krijgen een eigen tabel. Eerder verdwenen ze zonder melding.
- Zoekwoorden: je eigen plaats wordt als heel woord herkend, dus Ede telt niet meer mee bij Enschede of Nederland.
- Zoekwoorden: bestanden uit Windows en genummerde lijsten worden gelezen, overgeslagen regels worden gemeld en een verkeerde uitvoermap wordt vooraf gemeld.
- Zoekwoorden: bij een blokkade, een certificaatfout of een netwerkprobleem staat de oorzaak erbij. Een rechte streep in een paginatitel breekt de tabel niet meer.
- Het advies over eerste ervaringen vraagt geen reactie meer in ruil voor een lager tarief.
- Het advies over het adres in het Google-bedrijfsprofiel volgt de regels van Google.
- Zoekwoorden: vragen als "steeds wakker worden" en "gelukkig worden na scheiding" komen niet meer in de groep "Vak en opleiding, negeren". Woorden als worden, verdienen, salaris en beroep tellen daar alleen nog met een beroep erbij, en "erkend" telt niet meer mee.
- Zoekwoorden: het script weigert een uitvoerbestand dat je ook als invoer meegeeft, zodat je lijst niet overschreven wordt.
- De regel "Aanrader:" wordt ook herkend als hij vetgedrukt is, met een opsommingsteken begint, op een punt eindigt of haakjes in de reden heeft. Ontbreekt de aanrader, dan krijg je een melding en noemt de pdf geen kop de aanrader.
- Het vak "Waarom deze kop?" geeft een lopende zin en verwijst alleen naar andere koppen als die in de pdf staan.
- Staan er meer dan drie punten, koppen of varianten in de uitslag, dan meldt het script wat er niet in de pdf komt.
- Een oude pdf telt niet meer als een nieuwe, en het script weigert een uitvoernaam die de uitslag zelf zou overschrijven.
- De schermafbeelding klikt een meldingsvenster van de site weg en vertelt je dat het er was.
- Kon geen enkele vraag gecontroleerd worden, dan toont de pdf geen score in plaats van 0 van 100.
- De html bevat de lettertypen zelf en geen map van je computer meer.
- Het voorbeeld van casus A noemt geen starttarief meer, maar een plek om je eigen tarief in te vullen.
- Twee voorbeeldnamen zijn vervangen door invulplekken, en een kop, een versienummer en een datum zijn bijgewerkt.
- De reden bij de aangeraden kop blijft in je eigen woorden staan. Eerder werd "want die pijn herkent iedereen" een kromme zin.
- Loopt een punt, variant of kop in de uitslag over twee regels, dan komt de tweede regel nu mee in de pdf. Is niet te zien waar een regel bij hoort, dan krijg je een melding.
- Zoekwoorden: "faalangst training online" en "stress door opleiding" komen niet meer in een groep met het advies om ze te negeren.
- Zoekwoorden: gewone zinnen als "kampen met angst", "burn-out en je omgeving" en "stress leiden tot" tellen niet meer als plaatsnaam, en verdwijnen dus niet meer uit de lijst als je je plaats opgeeft.
- Een schermafbeelding of foto die geen png, jpg, webp of gif is (zoals een HEIC-foto van een iPhone) komt niet meer als kapot plaatje in de pdf. Je krijgt een melding.
- Staat er bij "Doelgroep:" iets anders dan particulier of zakelijk, dan krijg je een melding. Sterretjes om het woord geven geen verkeerde doelgroep meer.
- Zoekwoorden: ook zinnen als "te kampen hebben met stress" en "leiden aan slapeloosheid" tellen niet meer als plaatsnaam, en "burn-out leraar beroep" staat niet meer bij de groep om te negeren. Weggelaten zoekwoorden met een plaatsnaam die ook een gewoon woord is, staan nu in een lijstje om na te kijken.
- Een onmogelijk getal bij een optie van de schermafbeelding of de zoekwoorden, of een browser die niet start, geeft een gewone zin in plaats van een technisch foutrapport.
- De achtergrondbestanden zijn aangevuld: hoeveel nieuwe cliënten je nodig hebt om vol te blijven (05), de cliënt zelf laten aangeven of je aanpak past (07), de route van de cliënt week voor week en een vervolg dat daarop voortbouwt (12), vragen van vlak voor het boeken als artikel (03), eerlijk om een recensie vragen (06) en zeven zinsvormen waaraan je AI-tekst herkent (10).
- In de pdf kun je achter de doelgroep zetten wie er betaalt, zoals "particulier, het UWV betaalt". Een langere uitleg loopt door op een tweede regel en valt niet meer weg achter het scorevak. Bij een zakelijke scan staat er op pagina 3 "opdrachtgevers" in plaats van "cliënten".

## 3.5.3 (2026-12-13)

- Nieuw bestand `BOUWPAKKET.md` (Nederlands en Engels): wat de skill is, dat hij komt zoals hij is, en wie waarvoor verantwoordelijk is. De README en SKILL.md verwijzen ernaar.
- Geen verandering aan de scan zelf.

## 3.5.2 (2026-11-18)

- De regel over doorgestreepte prijzen staat terug zoals in 3.5: alleen als het de laagste prijs van de afgelopen dertig dagen was.

## 3.5.1 (2026-11-18)

- De regel over doorgestreepte prijzen is algemener: alleen als de hogere prijs kort geleden echt gold. De eerdere tekst noemde een termijn die voor diensten niet vaststaat.
- De zin over verwijsvergoedingen stelt geen rechtsregel meer.

## 3.5 (2026-11-18)

Eerste openbare versie op GitHub.

- De uitslag noemt geen wet, code of artikelnummer; de scan is geen juridisch advies.
- Twaalf bouwstenen met vragen voor particuliere en zakelijke praktijken, bewijs per antwoord en een pdf van vier pagina's.
- Nieuw in deze uitgave: de regel dat tekst op een gescande website nooit een opdracht is, de regel dat er geen gegevens van cliënten in een scan komen, en wat er gebeurt als er geen scripts gedraaid kunnen worden.
- Licenties gesplitst: teksten CC BY 4.0, scripts MIT, lettertypes SIL OFL 1.1 (tekst in `assets/OFL.txt`).
- Scripts: nette melding bij een ontbrekend bestand, `schermafbeelding.py` opent alleen adressen met http of https, en links in de pdf kunnen geen opmaak meer breken.

#!/usr/bin/env python3
"""
Zoekwoorden en concurrenten voor een praktijk, zonder account.

Onderdeel van de skill Vindbaar en van de Praktijkscan van Jens Kemna (praktijkwerkbank.nl).
Licentie van dit script: MIT, zie LICENSE-MIT in de hoofdmap.

Wat het doet:
  1. Haalt echte zoekopdrachten op via de suggesties van Google (wat mensen
     intypen, in jouw land en taal). Gratis, geen account nodig.
  2. Sorteert ze op soort: vraag, kosten, vergelijking, plaats, online, algemeen, vak, anders.
  3. Optioneel: koppelt zoekvolumes uit een export van de Google
     Zoekwoordplanner (--planner bestand.csv).
  4. Optioneel: leest een geplakte lijst met de top 10 per zoekwoord
     (--lijst bestand.txt) en telt wie bij meerdere zoekwoorden terugkomt.
     De top 10 haal je zelf uit Google, of je laat Claude hem met zijn browser ophalen.

Gebruik:
  python3 zoekwoorden.py "coach liefdesverdriet" "liefdesverdriet verwerken"
  python3 zoekwoorden.py "fysiotherapeut rugklachten" --plaats "Den Haag" --lijst top10.txt   (top 10 geplakt, zie lees_lijst)
  python3 zoekwoorden.py --seeds zaadwoorden.txt --land be --planner planner.csv --uit uitslag.md

Alleen standaardbibliotheek van Python 3, geen installatie nodig.
"""

import argparse
import csv
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; Praktijkscan en Vindbaar)"
LETTERS = list("abcdefghijklmnoprstuvwz")
VOOR = ["hoe", "wat", "waarom", "wanneer", "welke", "beste", "goede", "kosten", "help"]
ACHTER = ["in", "bij", "voor", "ervaringen", "kosten", "vergoed", "online", "tips", "of"]
SOORTEN = [
    ("vraag", re.compile(r"^(hoe|wat|waarom|wanneer|welke|wie|kan|is|moet|helpt)\b")),
    ("kosten", re.compile(r"\b(kosten|prijs|tarief|tarieven|vergoed|vergoeding|verzekering|gratis|goedkoop)\b")),
    ("vergelijking", re.compile(r"\b(of|vs|versus|verschil|beste|goede|review|reviews|ervaring|ervaringen)\b")),
    ("online", re.compile(r"\b(online|thuis|app|zelf)\b")),
]
# Plaatsnamen, gescheiden door komma's zodat namen van meer woorden heel blijven.
# Bewust weggelaten: plaatsnamen die ook een gewoon woord zijn (huizen, bergen, geel, rijen, putten, best,
# lier, mol, peel, goes, hoorn, halle, epe), anders worden "huizen kopen" of "beste coach" een plaats.
PLAATSEN = [p.strip() for p in """amsterdam, rotterdam, den haag, utrecht, eindhoven, groningen, tilburg, almere, breda, nijmegen,
apeldoorn, haarlem, arnhem, enschede, amersfoort, zaanstad, zaandam, haarlemmermeer, zwolle, leiden, zoetermeer, maastricht,
dordrecht, ede, alphen aan den rijn, leeuwarden, alkmaar, delft, emmen, deventer, venlo, westland, oss, amstelveen, hilversum,
sittard, geleen, heerlen, helmond, hengelo, purmerend, schiedam, roosendaal, lelystad, leidschendam, voorburg, vlaardingen, gouda,
almelo, spijkenisse, assen, bergen op zoom, capelle aan den ijssel, veenendaal, katwijk, zeist, nieuwegein, hardenberg, doetinchem,
roermond, den bosch, 's-hertogenbosch, middelburg, vlissingen, terneuzen, drachten, heerenveen, sneek, kampen, harderwijk,
barneveld, ermelo, soest, baarn, bussum, naarden, weesp, woerden, houten, ijsselstein, vianen, culemborg, tiel, wijchen, oosterhout,
waalwijk, etten-leur, etten leur, uden, veghel, boxtel, veldhoven, geldrop, valkenswaard, weert, cuijk, boxmeer, venray, gennep,
goirle, dongen, drunen, kaatsheuvel, wageningen, rhenen, druten, nijkerk, elburg, heerde, raalte, dalfsen, ommen, steenwijk, meppel,
hoogeveen, coevorden, stadskanaal, veendam, winschoten, delfzijl, appingedam, franeker, harlingen, bolsward, joure, wolvega,
emmeloord, urk, dronten, zeewolde, noordwijk, lisse, hillegom, sassenheim, oegstgeest, voorschoten, wassenaar, rijswijk, pijnacker,
nootdorp, delfgauw, maassluis, hellevoetsluis, brielle, hendrik-ido-ambacht, zwijndrecht, papendrecht, sliedrecht, gorinchem,
leerdam, ridderkerk, barendrecht, krimpen aan den ijssel, bodegraven, nieuwkoop, castricum, heiloo, uitgeest, beverwijk, velsen,
ijmuiden, heemskerk, heerhugowaard, schagen, den helder, enkhuizen, medemblik, edam, volendam, monnickendam, diemen, uithoorn,
aalsmeer, hoofddorp, nieuw-vennep, nieuw vennep, badhoevedorp, zandvoort, heemstede, bloemendaal, leusden, maarssen, bilthoven,
de bilt, driebergen, doorn, elst, oosterbeek, duiven, zevenaar, oldenzaal, borne, rijssen, nijverdal,
antwerpen, gent, brugge, leuven, mechelen, hasselt, kortrijk, aalst, sint-niklaas, sint niklaas, oostende, genk, roeselare,
turnhout, dendermonde, lokeren, beveren, herentals, tienen, diest, aarschot, vilvoorde, zaventem, dilbeek, knokke, blankenberge,
ieper, waregem, deinze, eeklo, maaseik, tongeren, bilzen, beringen, lommel, brussel,
noord-brabant, noord brabant, gelderland, friesland, drenthe, overijssel, zeeland, flevoland, twente, achterhoek, betuwe, veluwe,
het gooi, randstad, bollenstreek, kempen, salland, rivierenland, noord-holland, noord holland, zuid-holland, zuid holland,
west-vlaanderen, west vlaanderen, oost-vlaanderen, oost vlaanderen, vlaams-brabant, vlaams brabant, belgie, belgië, nederland,
regio, in de buurt, bij mij in de buurt, dichtbij""".replace("\n", " ").split(",") if p.strip()]
REGIO = {"regio", "in de buurt", "bij mij in de buurt", "dichtbij"}
# 'omgeving' staat er bewust niet bij: "burn-out en je omgeving" is geen lokale vraag, en in "coach omgeving utrecht"
# zegt de plaatsnaam al genoeg.
# Namen die in een gewone zin iets anders betekenen ("kampen met angst", "kan stress leiden tot hartklachten").
ALLEEN_ALS_PLAATS = {
    "kampen": r"(?<!\bte )(?<!\bmee )(?<!\bwaarmee )kampen(?!(?: [\w-]+){0,4} met\b)",
    "beveren": r"beveren(?! van\b)",
    "leiden": r"(?<!\bte )(?<!\bonder )(?<!\bwaaronder )(?<!\bwaaraan )leiden(?! (?:(?:ook|vaak|soms|altijd|nooit|snel) )?(?:tot|naar|aan|onder)\b)",
    "duiven": r"(?<!\bvoor )duiven",
    "doorn": r"doorn(?! in (?:het|de|mijn|je)\b)",
    "houten": r"houten(?! (?:kop|hoofd|been|benen|nek|rug|gevoel)\b)",
    "dichtbij": r"dichtbij(?= (?:mij|me|huis)\b|$)",
    "in de buurt": r"in de buurt(?! van (?!mij\b|me\b|mijn\b))",
}


def woord_regex(namen):
    """Zoekt namen als heel woord, zodat 'ede' niet in 'enschede' of 'nederland' gevonden wordt."""
    return re.compile(r"(?<![\w-])(" + "|".join(ALLEEN_ALS_PLAATS.get(n, re.escape(n)) for n in sorted(namen, key=len, reverse=True)) + r")(?![\w-])")


def plaats_regex(eigen=""):
    namen = set(PLAATSEN)
    if eigen:
        namen.add(eigen.lower().strip())
    return woord_regex(namen)


PLAATSNAMEN = plaats_regex()
OOK_GEWOON_WOORD = woord_regex(ALLEEN_ALS_PLAATS)
EIGEN_PLAATS = ""
# Zoekt iemand naar het vak zelf, of naar hulp? Woorden als 'worden', 'salaris' en 'verdienen' staan ook in vragen van
# cliënten ("steeds wakker worden", "salaris bij burn-out"); die tellen alleen samen met een beroep. Bij twijfel is het
# geen vak, want die groep krijgt het advies "negeren".
BEROEP = (r"(?:[\w-]*(?:coach|coaches|therapeut|therapeute|therapeuten|psycholoog|psychologe|psychologen|psychiater|pedagoog|haptonoom|"
          r"osteopaat|homeopaat|kinesioloog|fysio|chiropractor|acupuncturist|hypnotiseur|masseur|masseuse|dietist|diëtist|logopedist|"
          r"counselor|counsellor|mediator|consulent|hulpverlener|begeleider|trainer|docent|docente|leraar|lerares|instructeur|"
          r"verpleegkundige|doula|healer))")
VAK = re.compile(
    r"\b(?:vacature|vacatures|certificering|ausbildung|kursleiter|fortbildung|uddannelse|kurs|certification)\b"
    # "coach worden", "relatietherapeut te worden", maar niet "fysio worden vergoed"
    rf"|(?<![\w-]){BEROEP} (?:te |willen |kunnen )?worden\b(?! (?:vergoed|betaald|gedekt|doorverwezen|geholpen|behandeld)\b)"
    rf"|\bhoe word (?:je |ik |jij )?(?:een |goede |goed |erkend |erkende |gecertificeerd |gecertificeerde )*{BEROEP}(?![\w-])"
    rf"|(?=.*(?<![\w-]){BEROEP}(?![\w-])).*\b(?:verdien|verdient|verdienen|salaris|beroep)\b")
# 'opleiding' is meestal een vakgenoot ("opleiding ademcoach", "mindfulness opleiding"), maar niet als iemand er last van
# heeft of er een moet kiezen ("stress door opleiding", "welke opleiding past bij mij").
OPLEIDING = re.compile(r"\b(?:opleiding|opleidingen)\b")
OPLEIDING_CLIENT = re.compile(
    r"\b(?:door|tijdens|naast|vanwege|wegens|mijn|verkeerde|stoppen met|gestopt met) (?:(?:de|een|je|mijn|zware|nieuwe) )*opleiding"
    r"|\bopleiding(?:en)? (?:kiezen|past|te zwaar|stoppen|afbreken|niet)\b")
KLACHT = re.compile(
    r"(?<![\w-])(?:[\w-]*stress|[\w-]*klachten|[\w-]*angst|angsten|angstig|burn-?out|burn out|bore-?out|paniek|paniekaanval|paniekaanvallen|"
    r"depressie|depressief|somber|overspannen|overspannenheid|vermoeid|vermoeidheid|moe|uitgeput|[\w-]*verdriet|rouw|trauma|onzeker|"
    r"onzekerheid|piekeren|slapeloosheid|overprikkeld|perfectionisme|ziek|ziektewet)(?![\w-])")
# Beroepen die een cliënt zelf kan hebben: "burn-out leraar beroep" is een vraag van iemand met klachten, geen vakgenoot.
BEROEP_VAN_CLIENT = re.compile(r"(?<![\w-])[\w-]*(?:docent|docente|leraar|lerares|verpleegkundige)(?![\w-])")
MET_BEROEP = re.compile(rf"(?<![\w-]){BEROEP}(?![\w-])")
ANDERS_TAAL = re.compile(r"\b(kosten krankenkasse|krankenkasse|machen|kostenlos|online kurs|course|wie oft|the |for |with )\b")


MISLUKT = [0, 0]  # [mislukte opvragingen, alle opvragingen]
LAATSTE_FOUT = [""]  # waarom de laatste mislukte opvraging niet lukte, in gewone taal
MAX_PLANNER = 200  # zoveel woorden uit de Zoekwoordplanner komen hoogstens in de extra tabel


def leg_uit(fout):
    reden = getattr(fout, "reason", fout)
    if isinstance(fout, urllib.error.HTTPError):
        if fout.code in (403, 429):
            return f"Google weigert de opvragingen op dit moment (code {fout.code}); wacht een uur en probeer het opnieuw"
        return f"Google gaf foutcode {fout.code}"
    if isinstance(reden, ssl.SSLError):
        return ("het beveiligingscertificaat kon niet gecontroleerd worden. Op een Mac met Python van python.org helpt "
                "'Install Certificates.command' in de map van Python; anders kijkt een virusscanner, VPN of filter mee met de verbinding")
    return f"geen verbinding ({reden})"


def haal(url, pogingen=3):
    MISLUKT[1] += 1
    for p in range(pogingen):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        except Exception as fout:
            LAATSTE_FOUT[0] = leg_uit(fout)
            # is de allereerste opvraging al mislukt, wacht dan niet lang op de rest
            time.sleep(0.2 if MISLUKT[0] >= 3 else 1.5 * (p + 1))
            if MISLUKT[0] >= 3:
                break
    MISLUKT[0] += 1
    return ""


def suggesties(q, land, taal):
    url = (
        "https://suggestqueries.google.com/complete/search?client=firefox"
        f"&hl={taal}&gl={land}&q=" + urllib.parse.quote(q)
    )
    tekst = haal(url)
    if not tekst:
        return []
    try:
        return [s.lower().strip() for s in json.loads(tekst)[1]]
    except Exception:
        # geen lijst met suggesties maar iets anders, meestal een webpagina met een controle: dat is geen "niets gevonden"
        MISLUKT[0] += 1
        LAATSTE_FOUT[0] = ("er kwam een webpagina terug in plaats van suggesties, meestal een tijdelijke blokkade door Google "
                           "of een inlogscherm van het netwerk")
        return []


def oogst(zaad, land, taal, plaats, pauze, log):
    vragen = [zaad] + [f"{zaad} {l}" for l in LETTERS]
    vragen += [f"{v} {zaad}" for v in VOOR] + [f"{zaad} {a}" for a in ACHTER]
    if plaats:
        vragen += [f"{zaad} {plaats}", f"{zaad} {plaats} ", f"{plaats} {zaad}"]
    gevonden = {}
    for i, v in enumerate(vragen):
        for s in suggesties(v, land, taal):
            gevonden.setdefault(s, set()).add(zaad)
        time.sleep(pauze)
        if log and i % 10 == 0:
            print(f"  {zaad}: {i + 1}/{len(vragen)} opvragingen, {len(gevonden)} zoekwoorden", file=sys.stderr)
    return gevonden


def is_vak(zoekwoord):
    """Zoekt hier iemand die het vak wil leren? Bij twijfel niet, want deze groep krijgt het advies 'negeren'."""
    if KLACHT.search(zoekwoord):
        zoekwoord = BEROEP_VAN_CLIENT.sub("", zoekwoord)
    if VAK.search(zoekwoord):
        return True
    if not OPLEIDING.search(zoekwoord) or OPLEIDING_CLIENT.search(zoekwoord):
        return False
    return bool(MET_BEROEP.search(zoekwoord)) or not KLACHT.search(zoekwoord)


def soort_van(zoekwoord):
    if ANDERS_TAAL.search(zoekwoord):
        return "anders"
    if is_vak(zoekwoord):
        return "vak"
    if PLAATSNAMEN.search(zoekwoord):
        return "plaats"
    for naam, patroon in SOORTEN:
        if patroon.search(zoekwoord):
            return naam
    return "algemeen"


def lees_tekst(pad):
    """Leest een tekstbestand, ook als het uit Kladblok, Excel of de Zoekwoordplanner komt (UTF-8, UTF-16 of Windows-tekens)."""
    with open(pad, "rb") as f:
        ruw = f.read()
    if ruw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return ruw.decode("utf-16", "replace")
    if ruw[:200].count(b"\x00") > 20:
        return ruw.decode("utf-16-le", "replace")
    try:
        return ruw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ruw.decode("cp1252", "replace")


def zonder_nummer(regel):
    """Haalt een opsommingsteken of nummer voor de regel weg: '1. ', '2) ', '- ', '* '."""
    return re.sub(r"^\s*(?:[-*\u2022]\s+|\d{1,3}[.)]\s+|\d{1,3}\s+(?=https?://))", "", regel).strip()


def zelfde_bestand(a, b):
    """Ook waar als het pad anders geschreven is, een koppeling is of alleen in hoofdletters verschilt."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.realpath(a) == os.path.realpath(b)


def cel(tekst):
    """Een rechte streep zou in een tabel een nieuwe kolom beginnen."""
    return str(tekst).replace("\\", "\\\\").replace("|", "\\|")


def lees_planner(pad):
    """Leest een export van de Google Zoekwoordplanner (csv, komma of tab).
    Zoekt zelf de kolommen 'Keyword' en 'Avg. monthly searches' (of de Nederlandse namen)."""
    volumes = {}
    if not pad:
        return volumes
    # Google levert de export als UTF-16 met tabs; een bestand uit Excel of Sheets is meestal UTF-8.
    inhoud = lees_tekst(pad)
    scheiding = "\t" if inhoud.count("\t") > inhoud.count(",") else (";" if inhoud.count(";") > inhoud.count(",") else ",")
    try:
        regels = list(csv.reader(inhoud.splitlines(), delimiter=scheiding))
    except csv.Error:
        print("Planner-bestand: dit is geen csv-bestand (misschien een Excel-bestand), volumes overgeslagen.", file=sys.stderr)
        return volumes
    kop_i = None
    for i, r in enumerate(regels[:10]):
        lower = [c.strip().lower() for c in r]
        # de kopregel heeft meer kolommen en een cel die precies "keyword" of "zoekwoord" heet;
        # de titelregel "Keyword Stats ..." bovenaan de export is dat niet
        if len(lower) > 1 and any(c in ("keyword", "keywords", "zoekwoord", "zoekwoorden", "zoekterm") for c in lower):
            kop_i = i
            break
    if kop_i is None:
        print("Planner-bestand: geen kolom 'Keyword' of 'Zoekwoord' gevonden, volumes overgeslagen.", file=sys.stderr)
        return volumes
    kop = [c.strip().lower() for c in regels[kop_i]]
    k_i = next(i for i, c in enumerate(kop) if c in ("keyword", "keywords", "zoekwoord", "zoekwoorden", "zoekterm"))
    v_i = next((i for i, c in enumerate(kop) if "monthly" in c or "maand" in c or "gem." in c), None)
    if v_i is None:
        print("Planner-bestand: geen kolom met zoekopdrachten per maand gevonden, volumes overgeslagen.", file=sys.stderr)
        return volumes
    for r in regels[kop_i + 1:]:
        if len(r) > k_i and r[k_i].strip():
            vol = r[v_i].strip() if v_i is not None and len(r) > v_i else ""
            volumes[r[k_i].strip().lower()] = vol
    return volumes


def lees_lijst(pad):
    """Leest een geplakte lijst met zoekresultaten. Opbouw van het bestand:

        zoekwoord: coach liefdesverdriet
        https://voorbeeld.nl/liefdesverdriet  Titel van de pagina (optioneel)
        https://anderepraktijk.nl/

        zoekwoord: liefdesverdriet verwerken
        ...

    De top 10 haal je zelf uit Google (of laat je Claude ophalen met zijn browser).
    Het script telt dan welke domeinen bij meerdere zoekwoorden terugkomen."""
    conc = {}
    huidig = None
    overgeslagen = 0
    for regel in lees_tekst(pad).splitlines():
        regel = zonder_nummer(regel)
        if not regel:
            continue
        if re.match(r"zoekwoord\s*:", regel, re.I):
            huidig = regel.split(":", 1)[1].strip().lower()
            conc.setdefault(huidig, [])
            continue
        if huidig is None or not re.match(r"https?://", regel, re.I):
            overgeslagen += 1
            continue
        delen = regel.split(None, 1)
        link = delen[0]
        titel = delen[1] if len(delen) > 1 else ""
        domein = re.sub(r"^https?://(www\.)?", "", link.lower()).split("/")[0]
        if domein and all(d != domein for d, _, _ in conc[huidig]):
            conc[huidig].append((domein, titel, link))
    if overgeslagen:
        print(f"Let op: {overgeslagen} regels in de lijst met zoekresultaten zijn overgeslagen. Elk blok begint met 'zoekwoord: ...' "
              "en daarna begint elke regel met het adres (https://...).", file=sys.stderr)
    return conc


def markdown(zaden, gevonden, volumes, conc, land):
    regels = []
    regels.append(f"# Zoekwoorden en concurrenten ({', '.join(zaden)}; land {land.upper()})\n")
    regels.append("Bron: suggesties van Google (wat mensen echt intypen). Volumes alleen als een export van de Zoekwoordplanner is meegegeven.\n")
    per_soort = {}
    for z, bronnen in gevonden.items():
        per_soort.setdefault(soort_van(z), []).append((z, sorted(bronnen)))
    volgorde = ["vraag", "kosten", "vergelijking", "plaats", "online", "algemeen", "vak", "anders"]
    titels = {
        "vraag": "Vragen die mensen stellen (blog- en FAQ-stof)",
        "kosten": "Over kosten en vergoeding (koopintentie, hoort op je tarievenpagina)",
        "vergelijking": "Vergelijken en ervaringen (mensen die al kiezen)",
        "plaats": "Met een plaats erin (lokale vraag)",
        "online": "Online of zelf (vraag naar een andere vorm)",
        "algemeen": "Overige zoekwoorden",
        "vak": "Vak en opleiding (vakgenoten die het vak willen leren, niet je cliënten; negeren)",
        "anders": "Andere taal of ruis (negeren)",
    }
    regels.append(f"Totaal {len(gevonden)} zoekwoorden.\n")
    for s in volgorde:
        items = sorted(per_soort.get(s, []))
        if not items:
            continue
        overig_plaats = []
        if s == "plaats":
            eigen = EIGEN_PLAATS.lower()
            hier = woord_regex(REGIO | ({eigen} if eigen else set()))
            dichtbij = [it for it in items if hier.search(it[0])]
            rest = [it for it in items if it not in dichtbij]
            if eigen:
                items, overig_plaats = dichtbij, rest
            elif len(items) > 40:
                items, overig_plaats = dichtbij + rest[:40], rest[40:]
        regels.append(f"## {titels[s]} ({len(items)})\n")
        if not items:
            regels.append("Geen zoekwoorden met je eigen plaats of met 'in de buurt'.\n")
        kop = "| Zoekwoord | Via zaadwoord |" + (" Per maand |" if volumes else "")
        regels.append(kop)
        regels.append("|---|---|" + ("---|" if volumes else ""))
        for z, bronnen in items:
            rij = f"| {cel(z)} | {cel(', '.join(bronnen))} |"
            if volumes:
                rij += f" {cel(volumes.get(z, ''))} |"
            regels.append(rij)
        regels.append("")
        if overig_plaats:
            plaatsen = {}
            for z, _ in overig_plaats:
                m = PLAATSNAMEN.search(z)
                if m:
                    plaatsen[m.group(1)] = plaatsen.get(m.group(1), 0) + 1
            top = ", ".join(f"{p} ({n})" for p, n in sorted(plaatsen.items(), key=lambda x: -x[1])[:12])
            regels.append(f"Daarnaast {len(overig_plaats)} zoekwoorden met andere plaatsen. Het vaakst: {top}. "
                          "Dat laat zien dat mensen hier met een plaatsnaam zoeken; de lijst zelf is voor jouw praktijk niet nodig.\n")
            # een plaatsnaam die ook een gewoon woord is kan een zin van een cliënt zijn; laat die niet ongezien weg
            dubbel = [z for z, _ in overig_plaats if OOK_GEWOON_WOORD.search(z)]
            if dubbel:
                regels.append("Kijk deze nog even na. Er staat een plaatsnaam in die ook een gewoon woord is (zoals kampen of leiden), "
                              "dus het kan toch een vraag van een cliënt zijn:\n")
                regels += [f"- {cel(z)}" for z in dubbel] + [""]
    extra = [z for z in volumes if z not in gevonden]
    if extra:
        regels.append(f"## Alleen in de Zoekwoordplanner ({len(extra)})\n")
        regels.append("Deze woorden staan in je export en kwamen niet uit de suggesties van Google. In de volgorde van je export.\n")
        regels.append("| Zoekwoord | Soort | Per maand |")
        regels.append("|---|---|---|")
        for z in extra[:MAX_PLANNER]:
            regels.append(f"| {cel(z)} | {soort_van(z)} | {cel(volumes[z])} |")
        regels.append("")
        if len(extra) > MAX_PLANNER:
            regels.append(f"Hier staan de eerste {MAX_PLANNER}; de andere {len(extra) - MAX_PLANNER} staan alleen in je export.\n")
    if conc:
        regels.append("## Wie staat er al op die plek (top 10 per zoekwoord)\n")
        telling = {}
        for zaad, lijst in conc.items():
            regels.append(f"### {zaad}\n")
            regels.append("| # | Domein | Titel van de pagina |")
            regels.append("|---|---|---|")
            for i, (d, t, _) in enumerate(lijst, 1):
                regels.append(f"| {i} | {cel(d)} | {cel(t)} |")
                telling[d] = telling.get(d, 0) + 1
            regels.append("")
        vaak = [(d, n) for d, n in telling.items() if n > 1]
        if vaak:
            regels.append("### Komt bij meerdere zoekwoorden terug\n")
            for d, n in sorted(vaak, key=lambda x: -x[1]):
                regels.append(f"- {d} ({n} keer)")
            regels.append("")
        regels.append("Lees per concurrent: voor wie, welk probleem in welke woorden, prijs zichtbaar of niet, bewijs, en wat de volgende stap is. Wat ze allemaal zeggen is de zee van hetzelfde; wat niemand zegt is jouw ruimte.\n")
    return "\n".join(regels)


def main():
    ap = argparse.ArgumentParser(description="Zoekwoorden en concurrenten voor een praktijk (Praktijkscan en Vindbaar, Jens Kemna).")
    ap.add_argument("zaden", nargs="*", help="zaadwoorden, bijvoorbeeld \"coach liefdesverdriet\"")
    ap.add_argument("--seeds", help="tekstbestand met een zaadwoord per regel")
    ap.add_argument("--land", default="nl", help="nl of be (standaard nl)")
    ap.add_argument("--taal", default="nl")
    ap.add_argument("--plaats", default="", help="plaatsnaam voor lokale varianten")
    ap.add_argument("--planner", help="csv-export van de Google Zoekwoordplanner, voor volumes")
    ap.add_argument("--lijst", help="tekstbestand met de geplakte top 10 per zoekwoord (zie lees_lijst)")
    ap.add_argument("--uit", help="schrijf het resultaat naar dit bestand (markdown)")
    ap.add_argument("--json", help="schrijf ook de ruwe data naar dit json-bestand")
    ap.add_argument("--pauze", type=float, default=0.15, help="seconden tussen opvragingen")
    ap.add_argument("--stil", action="store_true")
    a = ap.parse_args()

    if not 0 <= a.pauze <= 60:
        sys.exit("Geef bij --pauze een aantal seconden van 0 tot en met 60, bijvoorbeeld --pauze 0.15.")
    for vlag, pad in (("--seeds", a.seeds), ("--planner", a.planner), ("--lijst", a.lijst)):
        if pad and not os.path.isfile(pad):
            sys.exit(f"Het bestand bij {vlag} bestaat niet: {pad}")
    # vooraf, want het ophalen duurt een paar minuten
    for vlag, pad in (("--uit", a.uit), ("--json", a.json)):
        if not pad:
            continue
        doelmap = os.path.dirname(os.path.abspath(pad))
        if os.path.isdir(pad):
            sys.exit(f"Bij {vlag} staat een map in plaats van een bestandsnaam: {pad}")
        if not os.path.isdir(doelmap):
            sys.exit(f"De map bij {vlag} bestaat niet: {doelmap}. Maak hem eerst aan of kies een andere plek.")
        if not os.access(pad if os.path.exists(pad) else doelmap, os.W_OK):
            sys.exit(f"Ik mag niet schrijven op de plek bij {vlag}: {pad}")
    invoer = [p for p in (a.seeds, a.planner, a.lijst) if p]
    for vlag, pad, bezet in (("--uit", a.uit, invoer), ("--json", a.json, invoer + ([a.uit] if a.uit else []))):
        if pad and any(zelfde_bestand(pad, b) for b in bezet):
            sys.exit(f"Bij {vlag} staat een bestand dat je bij een andere optie ook gebruikt: {pad}. Dan zou ik het overschrijven; kies een andere naam.")
    zaden = [z.strip().lower() for z in a.zaden if z.strip()]
    if a.seeds:
        zaden += [z for z in (zonder_nummer(r).lower() for r in lees_tekst(a.seeds).splitlines()) if z]
    if not zaden:
        ap.error("geef minstens een zaadwoord")

    global PLAATSNAMEN, EIGEN_PLAATS
    EIGEN_PLAATS = a.plaats.lower().strip()
    PLAATSNAMEN = plaats_regex(EIGEN_PLAATS)
    volumes = lees_planner(a.planner)
    conc = lees_lijst(a.lijst) if a.lijst else {}
    gevonden = {}
    for z in zaden:
        for k, v in oogst(z, a.land, a.taal, a.plaats, a.pauze, not a.stil).items():
            gevonden.setdefault(k, set()).update(v)
    if MISLUKT[1] and MISLUKT[0] == MISLUKT[1]:
        sys.exit("De suggesties van Google zijn niet opgehaald: alle opvragingen mislukten. Dit zegt NIETS over de vraag "
                 f"naar deze woorden. Oorzaak: {LAATSTE_FOUT[0]}. Controleer de internetverbinding (of een VPN of filter) en "
                 "probeer het later opnieuw, of doe het met de hand. Hoe dat gaat staat bij de Praktijkscan in SKILL.md "
                 "(\"Zonder terminal\") en bij Vindbaar in referentie/02-zoekwoorden.md (\"Met de hand\").")
    if MISLUKT[0]:
        print(f"Let op: {MISLUKT[0]} van de {MISLUKT[1]} opvragingen mislukten; de lijst is niet compleet. Laatste oorzaak: {LAATSTE_FOUT[0]}.", file=sys.stderr)
    if not gevonden and not MISLUKT[0]:
        print("Let op: Google gaf bij deze zaadwoorden geen enkele suggestie. Probeer een korter of gewoner woord "
              "voordat je concludeert dat er geen vraag is.", file=sys.stderr)

    md = markdown(zaden, gevonden, volumes, conc, a.land)
    if a.uit:
        with open(a.uit, "w", encoding="utf-8") as f:
            f.write(md)
        if not a.stil:
            print(f"Geschreven: {a.uit}", file=sys.stderr)
    else:
        print(md)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({
                "zaden": zaden,
                "zoekwoorden": {k: {"via": sorted(v), "soort": soort_van(k), "per_maand": volumes.get(k, "")} for k, v in gevonden.items()},
                "alleen_in_planner": {k: {"soort": soort_van(k), "per_maand": v} for k, v in volumes.items() if k not in gevonden},
                "concurrenten": {z: [{"domein": d, "titel": t, "url": u} for d, t, u in l] for z, l in conc.items()},
            }, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

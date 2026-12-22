#!/usr/bin/env python3
"""
Maakt een schermafbeelding van een pagina zoals een telefoon hem toont: 390 bij 844 punten, zonder scrollen.

Onderdeel van de Praktijkscan van Jens Kemna (praktijkwerkbank.nl).
Licentie van dit script: MIT, zie LICENSE-MIT in de hoofdmap.

Waarom een eigen script: Chrome zonder venster rekent met een scherm van minstens 500 punten breed, ook als je
--window-size=390,844 meegeeft. De afbeelding wordt dan rechts afgesneden en je beoordeelt een pagina die geen
telefoon zo laat zien. Dit script zet Chrome echt in telefoonstand (breedte, aanraakscherm, telefoonbrowser).

Gebruik:
  python3 schermafbeelding.py https://www.jouwpraktijk.nl telefoon.png
  python3 schermafbeelding.py https://www.jouwpraktijk.nl laptop.png --breed 1280 --hoog 800 --laptop
  python3 schermafbeelding.py https://www.jouwpraktijk.nl heel.png --heel     (de hele pagina, voor het nalezen)

Nodig: Python 3 op Mac of Linux, en Google Chrome, Chromium, Brave of Edge. Op Windows werkt dit script niet;
gebruik daar de telefoonweergave van de browser zelf (F12, het telefoonicoon) en maak daar een schermafbeelding.
"""

import argparse
import base64
import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time

TELEFOON_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
               "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")

MAX_VENSTERS = 20


def vind_chrome():
    kandidaten = [
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        shutil.which("google-chrome"), shutil.which("google-chrome-stable"), shutil.which("chromium"),
        shutil.which("chromium-browser"), shutil.which("chrome"), shutil.which("brave"), shutil.which("msedge"),
    ]
    for k in kandidaten:
        if k and os.path.exists(k):
            return k
    return None


class Mislukt(Exception):
    """Er is geen bruikbare afbeelding te maken; de tekst is voor de gebruiker."""


class Chrome:
    """Praat met Chrome via twee pijpen (--remote-debugging-pipe): berichten in JSON, gescheiden door een nulbyte."""

    def __init__(self, pad, profiel):
        naar_r, naar_w = os.pipe()   # wij schrijven, Chrome leest op 3
        van_r, van_w = os.pipe()     # Chrome schrijft op 4, wij lezen
        # zet de uiteinden voor Chrome eerst op hoge nummers, zodat 3 en 4 vrij zijn om naartoe te kopiëren
        hoog_r, hoog_w = os.dup2(naar_r, 60), os.dup2(van_w, 61)
        os.close(naar_r); os.close(van_w)

        def koppel():
            os.dup2(60, 3)
            os.dup2(61, 4)

        try:
            self.proc = subprocess.Popen(
                [pad, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--hide-scrollbars",
                 f"--user-data-dir={profiel}", "--remote-debugging-pipe", "about:blank"],
                preexec_fn=koppel, pass_fds=(3, 4, 60, 61), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as e:
            os.close(naar_w); os.close(van_r)
            raise Mislukt(f"de browser op {pad} startte niet ({e.strerror or e}). Staat er een eigen pad in de instelling CHROME, "
                          "controleer dan of dat het programma zelf is") from e
        finally:
            os.close(hoog_r); os.close(hoog_w)
        self.uit, self.inn = naar_w, van_r
        self.buffer = b""
        self.teller = 0
        self.vensters = 0      # zoveel meldingsvensters (alert, confirm, prompt) van de site zijn weggeklikt
        self.antwoorden = []   # antwoorden van de server op een paginaverzoek, per frame: (frame, statuscode)

    def verstuur(self, methode, params=None, sessie=None):
        self.teller += 1
        bericht = {"id": self.teller, "method": methode, "params": params or {}}
        if sessie:
            bericht["sessionId"] = sessie
        os.write(self.uit, json.dumps(bericht).encode() + b"\0")
        return self.teller

    def stuur(self, methode, params=None, sessie=None):
        nummer = self.verstuur(methode, params, sessie)   # vast nummer: tijdens het wachten kan er nog een bericht uitgaan
        return self.wacht(lambda m: m.get("id") == nummer)

    def sluit_venster(self, m):
        """Een meldingsvenster houdt de hele pagina tegen. Klik het weg met 'Annuleren', zodat er niets bevestigd wordt."""
        self.vensters += 1
        if self.vensters > MAX_VENSTERS:
            raise Mislukt("de site opent steeds opnieuw een meldingsvenster, waardoor de pagina niet verder laadt")
        ja = m["params"].get("type") == "beforeunload"   # alleen het verlaten van een pagina mag door
        self.verstuur("Page.handleJavaScriptDialog", {"accept": ja}, m.get("sessionId"))

    def wacht(self, klopt, tijd=45):
        einde = time.time() + tijd
        while time.time() < einde:
            while b"\0" in self.buffer:
                stuk, self.buffer = self.buffer.split(b"\0", 1)
                m = json.loads(stuk)
                if m.get("method") == "Network.responseReceived" and m["params"].get("type") == "Document":
                    self.antwoorden.append((m["params"].get("frameId"), int(m["params"]["response"].get("status", 0))))
                if m.get("method") == "Page.javascriptDialogOpening":
                    self.sluit_venster(m)
                if klopt(m):
                    if "error" in m:
                        raise RuntimeError(m["error"].get("message", "fout van Chrome"))
                    return m
            # wacht hoogstens de tijd die over is; os.read zelf kent geen grens
            klaar, _, _ = select.select([self.inn], [], [], max(0, einde - time.time()))
            if not klaar:
                break
            deel = os.read(self.inn, 1 << 20)
            if not deel:
                break
            self.buffer += deel
        raise TimeoutError("Chrome gaf geen antwoord.")

    def stop(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def main():
    ap = argparse.ArgumentParser(description="Schermafbeelding van een pagina in telefoonstand (Praktijkscan, Jens Kemna).")
    ap.add_argument("adres", help="het webadres, met https://")
    ap.add_argument("uit", help="bestandsnaam van de afbeelding (png)")
    ap.add_argument("--breed", type=int, default=390)
    ap.add_argument("--hoog", type=int, default=844)
    ap.add_argument("--laptop", action="store_true", help="geen telefoonstand: gewone browser op de opgegeven maat")
    ap.add_argument("--heel", action="store_true", help="de hele pagina in plaats van alleen het eerste scherm")
    ap.add_argument("--wacht", type=float, default=4.0, help="seconden wachten na het laden (cookiemelding, lettertypes)")
    a = ap.parse_args()

    if not a.adres.lower().startswith(("http://", "https://")):
        sys.exit("Geef een webadres dat met http:// of https:// begint. Andere adressen (zoals file:) opent dit script niet.")
    for vlag, maat in (("--breed", a.breed), ("--hoog", a.hoog)):
        if not 100 <= maat <= 5000:
            sys.exit(f"Geef bij {vlag} een aantal punten van 100 tot en met 5000, bijvoorbeeld {vlag} {ap.get_default(vlag[2:])}.")
    if not 0 <= a.wacht <= 120:
        sys.exit("Geef bij --wacht een aantal seconden van 0 tot en met 120, bijvoorbeeld --wacht 4.")
    if os.name == "nt":
        sys.exit("Dit script werkt niet op Windows. Gebruik de telefoonweergave van je browser (F12, het telefoonicoon).")
    pad = vind_chrome()
    if not pad:
        sys.exit("Geen Chrome, Chromium, Brave of Edge gevonden.")
    doelmap = os.path.dirname(os.path.abspath(a.uit))
    if os.path.isdir(a.uit):
        sys.exit(f"Geef een bestandsnaam voor de afbeelding, geen map: {a.uit}")
    if not os.path.isdir(doelmap):
        sys.exit(f"De map voor de afbeelding bestaat niet: {doelmap}. Maak hem eerst aan of kies een andere plek.")
    if not os.access(a.uit if os.path.exists(a.uit) else doelmap, os.W_OK):
        sys.exit(f"Ik mag niet schrijven op deze plek: {a.uit}")

    reden = ""
    with tempfile.TemporaryDirectory() as profiel:
        c = None
        try:
            c = Chrome(pad, profiel)
            doel = c.stuur("Target.createTarget", {"url": "about:blank"})["result"]["targetId"]
            sessie = c.stuur("Target.attachToTarget", {"targetId": doel, "flatten": True})["result"]["sessionId"]
            c.stuur("Emulation.setDeviceMetricsOverride",
                    {"width": a.breed, "height": a.hoog, "deviceScaleFactor": 1 if a.laptop else 2, "mobile": not a.laptop}, sessie)
            if not a.laptop:
                c.stuur("Emulation.setUserAgentOverride", {"userAgent": TELEFOON_UA}, sessie)
                c.stuur("Emulation.setTouchEmulationEnabled", {"enabled": True}, sessie)
            c.stuur("Page.enable", {}, sessie)
            c.stuur("Network.enable", {}, sessie)
            try:
                antwoord = c.stuur("Page.navigate", {"url": a.adres}, sessie)["result"]
            except TimeoutError:
                raise Mislukt("de site gaf binnen 45 seconden geen antwoord")
            fout, hoofdframe = antwoord.get("errorText"), antwoord.get("frameId", doel)
            if fout:
                raise Mislukt(f"de pagina is niet te openen ({fout}). Klopt het adres, en is de site bereikbaar?")
            try:
                c.wacht(lambda m: m.get("method") == "Page.loadEventFired", tijd=40)
            except TimeoutError:
                print("Let op: de pagina was na 40 seconden nog niet klaar met laden; de afbeelding kan onvolledig zijn.", file=sys.stderr)
            time.sleep(a.wacht)
            c.stuur("Runtime.evaluate", {"expression": "1"}, sessie)   # leest ook de berichten die tijdens het wachten kwamen
            # de laatste status van de pagina zelf telt: na een doorverwijzing die van de nieuwe pagina, en nooit die van een kader of plaatje
            status = next((s for f, s in reversed(c.antwoorden) if f == hoofdframe), 0)
            if status >= 400:
                uitleg = {404: "de pagina bestaat niet", 410: "de pagina bestaat niet meer",
                          403: "de site laat dit script niet toe", 429: "de site laat dit script nu niet toe"}.get(status, "de site geeft een fout")
                raise Mislukt(f"{uitleg} (code {status}). Een afbeelding daarvan zegt niets over de pagina die bezoekers zien")
            params = {"format": "png"}
            if a.heel:
                params["captureBeyondViewport"] = True
                maat = c.stuur("Page.getLayoutMetrics", {}, sessie)["result"].get("cssContentSize", {})
                if maat:
                    params["clip"] = {"x": 0, "y": 0, "width": maat["width"], "height": min(maat["height"], 12000), "scale": 1}
            beeld = c.stuur("Page.captureScreenshot", params, sessie)["result"]["data"]
            with open(a.uit, "wb") as f:
                f.write(base64.b64decode(beeld))
            breedte = c.stuur("Runtime.evaluate", {"expression": "document.documentElement.scrollWidth", "returnByValue": True},
                              sessie)["result"]["result"].get("value")
            print(f"Geschreven: {a.uit} ({a.breed} bij {a.hoog} punten{'' if a.laptop else ', telefoonstand'})")
            if c.vensters:
                print("Let op: de site opende een meldingsvenster dat ik heb weggeklikt. Een bezoeker moet dat ook doen voor hij verder kan; "
                      "bekijk de pagina zelf in een browser.", file=sys.stderr)
            if breedte and breedte > a.breed + 2:
                print(f"Let op: de pagina is {breedte} punten breed op een scherm van {a.breed}; bezoekers moeten opzij scrollen. "
                      "Dat hoort bij 'Stuk of slordig'.", file=sys.stderr)
        except Mislukt as e:
            reden = str(e)
        except (TimeoutError, RuntimeError, BrokenPipeError) as e:
            reden = f"Chrome werkte niet mee ({e})"
        finally:
            if c:
                c.stop()
    if reden:
        sys.exit(f"Geen schermafbeelding gemaakt: {reden.rstrip('.')}{'' if reden.endswith('?') else '.'}")


if __name__ == "__main__":
    main()

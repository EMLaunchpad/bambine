#!/usr/bin/env python3
"""Bouwt de statische Bambine-site.

Bronnen staan in src/ (enkel de <main>-inhoud per pagina); dit script plakt daar
de gedeelde head, navigatie, footer, iconensprite en structured data omheen en
schrijft klaar-voor-upload HTML weg in deze map.

Diensten, prijzen en veelgestelde vragen staan maar op één plek: hieronder. In de
bronnen staan plaatshouders (<!-- carte:babywellness -->, <!-- faq:alle --> …) die
bij het bouwen worden ingevuld. Zo zeggen de pagina en de structured data altijd
hetzelfde.

    python3 build.py
"""

from __future__ import annotations

import datetime
import hashlib
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parent
SRC = ROOT / "src"

SITE = "https://bambine.be"
NAAM = "Bambine"
VOLUIT = "Bambine babywellness & mamazorg"
TEL = "+32 474 78 26 91"
TEL_HREF = "+32474782691"
MAIL = "info@bambine.be"
STRAAT = "Michiel Jansplein 28/b2"
POSTCODE = "3920"
STAD = "Lommel"
INSTA = "https://www.instagram.com/bambine.babywellness/"
FB = "https://www.facebook.com/BambineBabywellness/"
WEBSHOP = "https://www.bambine-webshop.be/"
# Google-bedrijfsprofiel (Maps, cid van het profiel): voor hasMap en sameAs.
GBP = "https://maps.google.com/?cid=10612497264143992693"
# Kaart en route met de naam van de zaak erbij: zo toont Google het bedrijfsprofiel (met de
# reviews) en niet alleen een kaal adres. Plaatshouders <!-- kaart-embed --> en <!-- route -->.
KAART_EMBED = (
    "https://maps.google.com/maps?q=Bambine%20babywellness%20and%20more%2C%20Michiel%20"
    "Jansplein%2028%2Fb2%2C%203920%20Lommel&t=m&z=15&output=embed"
)
ROUTE = (
    "https://www.google.com/maps/dir/?api=1&destination=Bambine%20babywellness%20and%20more"
    "%2C%20Michiel%20Jansplein%2028%2Fb2%2C%203920%20Lommel"
)

# Interne links en URL's zonder ".html": Cloudflare serveert tarieven.html op /tarieven
# en stuurt /tarieven.html met een omweg door. Links beginnen met "/", zodat ook de
# 404-pagina (die op elk adres kan verschijnen) klopt.
def url_van(path: str) -> str:
    """Bestandsnaam naar het publieke pad: index.html -> /, tarieven.html -> /tarieven."""
    return "/" if path == "index.html" else "/" + path.removesuffix(".html")


# Links in de navigatie op grote schermen; "Reserveren" is daar de gouden knop.
NAV = [
    ("/tarieven", "Tarieven"),
    ("/cadeaubon", "Cadeaubon"),
    ("/#ine", "Over Ine"),
    (WEBSHOP, "Webshop"),
    ("/contact", "Contact"),
]
# Het mobiele menu toont alles onder elkaar.
DRAWER = [
    ("/tarieven", "Tarieven"),
    ("/reserveren", "Reserveren"),
    ("/cadeaubon", "Cadeaubon"),
    ("/#ine", "Over Ine"),
    (WEBSHOP, "Webshop"),
    ("/contact", "Contact"),
]

# --- diensten en prijzen (bron: bambine.be/tarieven, bijgewerkt volgens de prijslijst van Ine, 25/10/2026)

DIENSTEN = [
    dict(groep="babywellness", naam="Hydrotherapie", duur="30 minuten", prijs=60,
         noot="Dobberen en bubbelen in water van ongeveer 37 °C."),
    dict(groep="babywellness", naam="Sessie Bambine", duur="1 uur 10 minuten", prijs=80,
         noot="30 minuten hydrotherapie, daarna 40 minuten Shantala babymassage."),
    dict(groep="babywellness", naam="Duosessie Bambine", duur="1 uur", prijs=160,
         noot="Voor twee kindjes in twee aparte badjes, bijvoorbeeld vriendjes of een "
              "tweeling. 30 minuten hydrotherapie en 30 minuten Shantala babymassage."),
    dict(groep="babywellness", naam="Duosessie hydrotherapie", duur="1 uur", prijs=120,
         noot="Met twee komen bubbelen, bijvoorbeeld vriendjes, een tweeling of een "
              "familiedate. Elk in een eigen badje, en zijn de baby's nog heel klein, dan "
              "mogen ze ook eventjes samen in een badje dobberen."),
    dict(groep="babywellness", naam="Peuter badsessie", duur="1 uur", prijs=45,
         noot="Je peuter mag in het bubbelbad, met een antislipmatje en water van ongeveer "
              "37 °C. Er ligt motorisch speelgoed klaar, en je kindje mag zelf de bubbels "
              "en de lampjes aanzetten."),
    dict(groep="babywellness", naam="Shantala babymassage", duur="± 35 minuten", prijs=40,
         noot="Je geeft je baby zelf de massage, onder begeleiding van Ine."),
    dict(groep="mama", naam="Zwangerschapsmassage", duur="± 75 minuten", prijs=90,
         noot="Eerst een ontspannend voetenbadje en een drankje, dan ongeveer een uur "
              "massage van het volledige lichaam."),
    dict(groep="mama", naam="Ontspanningsmassage voor vrouwen", duur="± 75 minuten", prijs=90,
         noot="Eerst een ontspannend voetenbadje en een drankje, dan ongeveer een uur "
              "massage van het volledige lichaam."),
    dict(groep="mama", naam="Massage nek, rug en schouders", duur="30 minuten", prijs=40,
         noot="Een stevige massage van een half uur, ideaal als je nek en rug wat vast "
              "of geblokkeerd zitten."),
    dict(groep="kids", naam="Verwensessie voor meisjes", sub="3 tot 16 jaar",
         duur="± 60 minuten", prijs=60, eenheid="per kind",
         noot="Op maat van je kind: een drankje, een massage van 15 minuten, een "
              "gelaatsmasker, een voetenbadje, nagels lakken, schminken en haren invlechten. "
              "Voor 1 of 2 kinderen: € 60 per kind."),
    dict(groep="kids", naam="Kids ontspanningsmassage", sub="6 tot 16 jaar",
         duur="± 60 minuten", prijs=75,
         noot="Eerst een ontspannend voetenbubbelbadje en een drankje, dan ongeveer "
              "45 minuten massage van het volledige lichaam."),
    dict(groep="kids", naam="Mini en me", duur="120 minuten", prijs=125,
         noot="Een sessie voor vrouw en meisje samen."),
]


def euro(bedrag: int) -> str:
    return f"€ {bedrag}"


def prijs(naam: str) -> str:
    """Prijs van één dienst op naam. Een onbekende naam stopt de build (StopIteration)."""
    return euro(next(d["prijs"] for d in DIENSTEN if d["naam"] == naam))


def vanaf(groep: str) -> str:
    """Laagste prijs in een groep. Een onbekende groep stopt de build (lege min())."""
    return euro(min(d["prijs"] for d in DIENSTEN if d["groep"] == groep))


# Fysieke cadeaubon: verzending per bestelling, niet per bon (Martijn, 19/12/2026)
VERZENDING = 8
# Betaallinks voor de fysieke bon: (totaal bij 1 bon = prijs + VERZENDING, URL). Op de
# betaalpagina kiest de klant het aantal bonnen; de verzending staat er één keer op. Eén per dienst uit
# DIENSTEN. Verandert een prijs, maak dan eerst een nieuwe prijs en betaallink aan: de build
# stopt zolang het totaal hier niet klopt met de prijs in DIENSTEN plus de verzending.
BON_LINKS = {
    "Hydrotherapie": (68, "https://link.fastpaydirect.com/payment-link/6af45ac1906a8b62055d58bf"),
    "Sessie Bambine": (88, "https://link.fastpaydirect.com/payment-link/6af45b0e906a8b62055d58c0"),
    "Duosessie Bambine": (168, "https://link.fastpaydirect.com/payment-link/6af45b8e21a48a3872d2519f"),
    "Duosessie hydrotherapie": (128, "https://link.fastpaydirect.com/payment-link/6af45bb421a48a3872d251a1"),
    "Peuter badsessie": (53, "https://link.fastpaydirect.com/payment-link/6af45bd9906a8b62055d58c2"),
    "Shantala babymassage": (48, "https://link.fastpaydirect.com/payment-link/6af45bfb21a48a3872d251a3"),
    "Zwangerschapsmassage": (98, "https://link.fastpaydirect.com/payment-link/6af45c2521a48a3872d251a4"),
    "Ontspanningsmassage voor vrouwen": (98, "https://link.fastpaydirect.com/payment-link/6af45c47906a8b62055d58c7"),
    "Massage nek, rug en schouders": (48, "https://link.fastpaydirect.com/payment-link/6af45c92906a8b62055d58ca"),
    "Verwensessie voor meisjes": (68, "https://link.fastpaydirect.com/payment-link/6af45cc821a48a3872d251a7"),
    "Kids ontspanningsmassage": (83, "https://link.fastpaydirect.com/payment-link/6af45cf821a48a3872d251a8"),
    "Mini en me": (133, "https://link.fastpaydirect.com/payment-link/6af45d2e906a8b62055d58cb"),
}
# Naam in de keuzelijst als die preciezer moet zijn dan in DIENSTEN (de betaallink geldt voor 1 kind).
BON_LABELS = {
    "Verwensessie voor meisjes": "Verwensessie voor meisjes (1 kind)",
}


def carte_html(groep: str | None = None, namen: list[str] | None = None) -> str:
    """Tarieven als menukaart: naam, stippellijn, prijs, en daaronder duur en inhoud."""
    rijen = []
    for d in DIENSTEN:
        if groep and d["groep"] != groep:
            continue
        if namen and d["naam"] not in namen:
            continue
        sub = f' <span class="carte-sub">{d["sub"]}</span>' if d.get("sub") else ""
        rijen.append(
            '<li class="carte-item">'
            f'<div class="carte-row"><h3 class="carte-name">{html.escape(d["naam"])}{sub}</h3>'
            '<span class="dots" aria-hidden="true"></span>'
            f'<p class="carte-price">{euro(d["prijs"])}</p></div>'
            f'<p class="carte-note"><span class="carte-duur">{d["duur"]}</span>{d["noot"]}</p>'
            "</li>"
        )
    return '<ul class="carte">' + "".join(rijen) + "</ul>"


def bon_opties_html() -> str:
    """Keuzelijst fysieke bon: per behandeling prijs, totaal met verzending en betaallink."""
    opties = []
    for d in DIENSTEN:
        if d["naam"] not in BON_LINKS:
            raise SystemExit(f"Geen betaallink voor de fysieke bon: {d['naam']}")
        totaal, link = BON_LINKS[d["naam"]]
        if totaal != d["prijs"] + VERZENDING:
            raise SystemExit(
                f"Betaallink {d['naam']} vraagt {totaal}, verwacht {d['prijs'] + VERZENDING}"
            )
        label = html.escape(BON_LABELS.get(d["naam"], d["naam"]))
        opties.append(
            f'<option value="{label} ({euro(d["prijs"])})" data-prijs="{d["prijs"]}" '
            f'data-totaal="{totaal}" data-link="{html.escape(link)}">'
            f'{label} · {euro(d["prijs"])}</option>'
        )
    opties.append('<option value="bedrag">Een bedrag naar keuze</option>')
    return "".join(opties)


# --- veelgestelde vragen (bron: bambine.be/veelgestelde-vragen en /tarieven) --

FAQ = {
    # Alleen opgebouwd uit wat al in DIENSTEN en de andere antwoorden staat.
    "wat-is": (
        "Wat is babywellness?",
        "Babywellness, ook babyspa genoemd, is bij Bambine hydrotherapie voor je baby. Met een "
        "halskraagje van schuim dobbert je baby in water van ongeveer 37 graden en bubbelt met "
        "lichtjes en speeltjes. Daarna drogen we je baby af onder een warmtelamp. Je kan er een "
        "Shantala babymassage bij boeken. Babywellness kan vanaf twee weken tot ongeveer 20 "
        "maanden.",
    ),
    "leeftijd": (
        "Vanaf en tot welke leeftijd is mijn baby welkom?",
        "Vanaf twee weken. Is je baby te vroeg geboren, dan tellen we vanaf de uitgerekende "
        "datum. Babywellness kan tot ongeveer 20 maanden, afhankelijk van hoe groot of klein "
        "je baby is.",
    ),
    "verloop": (
        "Hoe verloopt een sessie babywellness?",
        "We kleden je baby uit in een warme, aangename ruimte en doen een halskraagje aan. "
        "Dat is van schuim, dus het kan niet leeglopen. Dan mag je baby dobberen in water van "
        "ongeveer 37 graden en bubbelen met lichtjes en speeltjes. Daarna drogen we je baby af "
        "onder een warmtelamp. "
        "Wie wil, sluit af met een Shantala babymassage die je erbij boekt.",
    ),
    "water": (
        "Wat doet het warme water met mijn baby?",
        "Door te dobberen in het water komen de darmpjes beter op gang. Dat kan krampjes "
        "verminderen en bij constipatie verloopt de stoelgang vlotter. Het trappelen, het "
        "“zwemmen”, stimuleert de ontwikkeling van de spieren en de motoriek. Het water van "
        "ongeveer 37 graden geeft je baby een veilig gevoel, zoals in de buik van mama, en is goed voor "
        "de bloedsomloop. Je baby verbruikt er ook veel energie bij en heeft nadien misschien "
        "wat sneller honger.",
    ),
    "shantala": (
        "Wat is een Shantala babymassage?",
        "Bij de losse Shantala babymassage "
        f"({next(d['duur'] for d in DIENSTEN if d['naam'] == 'Shantala babymassage')}) geef je zelf de massage aan je baby, "
        "onder begeleiding van Ine. In de sessie Bambine volgt ze op de hydrotherapie. "
        "Ontspanning en een sterkere band tussen je baby en jou staan op de eerste plaats. "
        "Daarnaast kan de massage de darmtransit bevorderen en krampjes verlichten, helpen om "
        "spanningen los te laten, het slaapgedrag verbeteren en de bloedcirculatie op gang "
        "brengen.",
    ),
    "meebrengen": (
        "Wat breng ik mee?",
        "Gewoon de luiertas met een schone luier, propere kleertjes en eventueel wat eten. "
        "Voor de rest zorgt Bambine: massageolie, een floatband, handdoeken, tetradoeken en "
        "een zwemluier.",
    ),
    "personen": (
        "Hoeveel mensen mogen er mee?",
        "Dat kies je zelf, het is jullie moment. Maar hoe meer mensen erbij zijn, hoe meer "
        "prikkels en hoe minder rust je baby ervaart.",
    ),
    "moment": (
        "Wanneer plan ik best een afspraak?",
        "Kies een moment vlak nadat je baby gegeten heeft. Laat je baby vooraf eventueel een "
        "dutje doen: goed uitgeslapen geniet je kleintje extra.",
    ),
    "niet-komen": (
        "Wanneer kom ik beter niet?",
        "Als je baby zich niet lekker voelt of wat koortsig is. Heeft je baby net een prikje "
        "gekregen bij de dokter, wacht dan best een drietal dagen.",
    ),
    "annuleren": (
        "Wat als ik de afspraak niet kan nakomen?",
        "Verwittig zo snel mogelijk, minstens 24 uur op voorhand, en enkel telefonisch. "
        "Verwittig je op tijd en met een geldige reden, dan krijg je een tegoedbon. Kom je te "
        "laat, dan stopt de sessie wel op het afgesproken uur.",
    ),
    "betalen": (
        "Hoe betaal ik?",
        "Ter plaatse betaal je cash of met Payconiq. Met Bancontact betalen kan daar niet. "
        "Een cadeaubon kan je online betalen.",
    ),
    "meisjes": (
        "Hoe ziet een verwenmoment voor meisjes eruit?",
        "Er staan allerlei verwenspulletjes klaar. In ongeveer een uur tovert Ine je kind om "
        "tot een prinses: een korte massage, een voetenbadje, een gelaatsmasker, gelakte "
        "nagels, schmink en ingevlochten haren. Wie meekomt, mag blijven en krijgt ondertussen "
        "een drankje. Dat hoeft niet.",
    ),
    "zwanger": (
        "Vanaf hoeveel weken zwangerschap kan ik een zwangerschapsmassage krijgen?",
        "Je bent welkom hoe ver je ook bent in je zwangerschap. Eerst krijg je een ontspannend "
        "voetenbadje en een drankje, dan ongeveer een uur massage van het volledige lichaam. "
        "Je krijgt ze in dezelfde setting als de ontspanningsmassage; Ine past enkel de "
        "massagetechniek aan.",
    ),
    "massages": (
        "Voor wie is de ontspanningsmassage?",
        "De ontspanningsmassage is voor elke vrouw, met of zonder kinderen. Zitten je nek en "
        "rug wat vast of geblokkeerd, dan is er ook een stevige massage van nek, rug en "
        "schouders van een half uur.",
    ),
    "cadeaubon": (
        "Kan ik een cadeaubon geven?",
        "Ja, voor mama, papa of baby, en ook voor meisjes vanaf 3 jaar. Kies een digitale "
        f"bon of een fysieke bon die naar je opgestuurd wordt ({euro(VERZENDING)} verzending per bestelling). "
        "Allebei koop en betaal je meteen online. Het bedrag kies je zelf: staat jouw bedrag "
        "er niet tussen, mail of bel Ine dan.",
    ),
    # Voorwaarden bevestigd door Ine (klantdossier Bambine, 09/10/2026).
    "bon-geldig": (
        "Hoe lang is een cadeaubon geldig?",
        "Minstens een jaar. Je kan de bon niet inwisselen voor geld, en wat je niet opgebruikt, "
        "blijft op de bon staan.",
    ),
    "waar": (
        "Waar vind ik Bambine?",
        f"In galerij Vivaldi, {STRAAT}, {POSTCODE} {STAD}. Bambine werkt op afspraak.",
    ),
    "afspraak": (
        "Hoe maak ik een afspraak?",
        f"Reserveer online via de agenda op de pagina Reserveren, of bel {TEL} of mail {MAIL}.",
    ),
    "aansprakelijkheid": (
        "Is Bambine aansprakelijk bij een ongeval?",
        "We zorgen samen met veel liefde en zorg voor je kleintje. Om administratieve redenen "
        "moet wel vermeld worden dat Bambine niet aansprakelijk gesteld kan worden voor "
        "eventuele ongevallen.",
    ),
}


def _prijzen(groep: str) -> str:
    """Naam, duur en prijs van een groep uit DIENSTEN, zodat het antwoord nooit afwijkt."""
    return "; ".join(
        f"{d['naam']} ({d['duur']}): {euro(d['prijs'])}" for d in DIENSTEN if d["groep"] == groep
    )


FAQ["prijs"] = (
    "Wat kost babywellness bij Bambine?",
    _prijzen("babywellness")
    + ". Ter plaatse betaal je cash of met Payconiq. Alle tarieven staan op de pagina Tarieven.",
)

# Welke vragen op welke pagina staan (plaatshouder <!-- faq:naam -->). De FAQPage-markup
# staat alleen op /contact (alle vragen); elders staan de vragen zonder markup.
FAQ_SETS = {
    "home": ["wat-is", "leeftijd", "prijs", "meebrengen", "annuleren"],
    "reserveren": ["afspraak", "meebrengen", "personen", "niet-komen", "annuleren", "leeftijd"],
    "cadeaubon": ["cadeaubon", "bon-geldig", "betalen"],
    "alle": ["wat-is", "prijs"] + [k for k in FAQ if k not in ("wat-is", "prijs")],
}


def faq_html(sleutels: list[str]) -> str:
    # Het volgnummer (01, 02 …) komt uit een CSS-teller (.faq-n::before), zodat het niet in
    # de koptekst van de vraag staat.
    items = []
    for k in sleutels:
        vraag, antwoord = FAQ[k]
        items.append(
            '<div class="faq-item">'
            f'<h3 class="faq-h"><button class="faq-q" aria-expanded="false" type="button" id="v-{k}" '
            f'aria-controls="a-{k}"><span class="faq-n" aria-hidden="true"></span><span>{vraag}</span>'
            '<span class="faq-sign" aria-hidden="true"></span></button></h3>'
            f'<div class="faq-a" id="a-{k}"><div><p>{antwoord}</p></div></div>'
            "</div>"
        )
    return '<div class="faq">' + "".join(items) + "</div>"


# --- structured data -------------------------------------------------------

BEDRIJF_ID = f"{SITE}/#bambine"


def aanbod_ld(groep: str | None = None) -> list[dict]:
    uit = []
    for d in DIENSTEN:
        if groep is not None and d["groep"] != groep:
            continue
        offer = {
            "@type": "Offer",
            "price": f"{d['prijs']}.00",
            "priceCurrency": "EUR",
            "url": f"{SITE}/tarieven#{d['groep']}",
            "itemOffered": {
                "@type": "Service",
                "name": d["naam"],
                "description": f"{d['duur']}. {d['noot']}",
                "provider": {"@id": BEDRIJF_ID},
            },
        }
        # Prijs per eenheid (de verwensessie is € … per kind).
        if d.get("eenheid"):
            offer["priceSpecification"] = {
                "@type": "UnitPriceSpecification",
                "price": f"{d['prijs']}.00",
                "priceCurrency": "EUR",
                "unitText": d["eenheid"],
            }
        uit.append(offer)
    return uit


PRIJZEN = [d["prijs"] for d in DIENSTEN]


BEDRIJF = {
    "@type": "HealthAndBeautyBusiness",
    "@id": BEDRIJF_ID,
    "name": VOLUIT,
    # De naam op het logo en het Google-profiel, en de naam van de Facebook-pagina.
    "alternateName": [NAAM, "Bambine babywellness and more", "Bambine babywellness"],
    "description": (
        "Babywellness (babyspa) in Lommel: hydrotherapie in water van ongeveer 37 °C en "
        "Shantala babymassage voor baby's vanaf 2 weken tot ongeveer 20 maanden, en een "
        "peuter badsessie. Daarnaast zwangerschaps- en ontspanningsmassage en een massage "
        "van nek, rug en schouders voor vrouwen, en verwenmomenten en massages voor kinderen."
    ),
    "url": SITE + "/",
    "logo": f"{SITE}/assets/img/logo-320.webp",
    "image": f"{SITE}/assets/img/bambine-og.jpg",
    "telephone": TEL,
    "email": MAIL,
    "priceRange": f"€{min(PRIJZEN)} - €{max(PRIJZEN)}",
    "currenciesAccepted": "EUR",
    "paymentAccepted": "Cash, Payconiq",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": STRAAT,
        "postalCode": POSTCODE,
        "addressLocality": STAD,
        "addressRegion": "Limburg",
        "addressCountry": "BE",
    },
    # Kaal adres hierboven (beter voor de koppeling met het bedrijfsprofiel); de galerij apart.
    "containedInPlace": {"@type": "Place", "name": "Galerij Vivaldi"},
    "hasMap": GBP,
    "areaServed": {"@type": "City", "name": "Lommel"},
    "founder": {"@type": "Person", "name": "Ine Hendriks"},
    "sameAs": [INSTA, FB, GBP, WEBSHOP],
    "subjectOf": {
        "@type": "NewsArticle",
        "url": "https://www.beeldignieuws.be/3205201_van-kinderopvang-naar-babywellness-hoe-ine-hendriks-haar-passie-bleef-volgen",
        "datePublished": "2026-06-03",
        "publisher": {"@type": "Organization", "name": "Beeldig Nieuws"},
    },
    "knowsLanguage": "nl-BE",
    "potentialAction": {
        "@type": "ReserveAction",
        "name": "Een afspraak maken",
        "target": {"@type": "EntryPoint", "urlTemplate": f"{SITE}/reserveren#boeken"},
    },
    "hasOfferCatalog": {
        "@type": "OfferCatalog",
        "name": "Tarieven",
        "itemListElement": aanbod_ld(),
    },
}
# Openingsuren: op afspraak (Martijn, 14/10/2026).


def jsonld(*blocks: dict) -> str:
    data = {"@context": "https://schema.org", "@graph": list(blocks)}
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        + "</script>"
    )


def crumbs_ld(items: list[tuple[str, str]]) -> dict:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": naam,
                "item": SITE + url_van(url) if url else SITE + "/",
            }
            for i, (url, naam) in enumerate(items)
        ],
    }


def faq_ld(sleutels: list[str]) -> dict:
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": FAQ[k][0],
                "acceptedAnswer": {"@type": "Answer", "text": FAQ[k][1]},
            }
            for k in sleutels
        ],
    }


def dienst_ld(naam: str, omschrijving: str, anker: str) -> dict:
    return {
        "@type": "Service",
        "name": naam,
        "description": omschrijving,
        "url": f"{SITE}/tarieven#{anker}",
        "provider": {"@id": BEDRIJF_ID},
        "areaServed": {"@type": "City", "name": "Lommel"},
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": naam, "itemListElement": aanbod_ld(anker)},
    }


WEBSITE = {
    "@type": "WebSite",
    "@id": f"{SITE}/#website",
    "url": SITE + "/",
    "name": VOLUIT,
    "inLanguage": "nl-BE",
    "publisher": {"@id": BEDRIJF_ID},
}

# --- pagina's ---------------------------------------------------------------

PAGES = {
    "index.html": dict(
        title="Babywellness, babyspa en babymassage in Lommel | Bambine",
        desc=(
            "Babywellness (babyspa) in Lommel voor baby's vanaf 2 weken tot ± 20 maanden: "
            "dobberen in water van ± 37 °C, met Shantala babymassage. Ook massages voor mama."
        ),
        ld=[BEDRIJF, WEBSITE],
    ),
    "tarieven.html": dict(
        title="Tarieven babywellness en massage in Lommel | Bambine",
        # Prijzen uit DIENSTEN: een prijswijziging gaat vanzelf mee.
        desc=(
            f"Tarieven van Bambine in Lommel: hydrotherapie {prijs('Hydrotherapie')}, sessie "
            f"Bambine {prijs('Sessie Bambine')}, zwangerschapsmassage "
            f"{prijs('Zwangerschapsmassage')}, verwensessie "
            f"{prijs('Verwensessie voor meisjes')} per kind. Betalen cash of Payconiq."
        ),
        ld=[
            BEDRIJF,
            dienst_ld(
                "Babywellness",
                "Hydrotherapie in water van ongeveer 37 °C en Shantala babymassage, voor baby's "
                "vanaf 2 weken tot ongeveer 20 maanden, en een peuter badsessie.",
                "babywellness",
            ),
            dienst_ld(
                "Mama & vrouw",
                "Zwangerschapsmassage en ontspanningsmassage van het volledige lichaam voor "
                "vrouwen, met of zonder kinderen, en een massage van nek, rug en schouders.",
                "mama",
            ),
            dienst_ld(
                "Kids",
                "Verwensessie voor meisjes van 3 tot 16 jaar, ontspanningsmassage voor kids van "
                "6 tot 16 jaar en Mini en me voor vrouw en meisje samen.",
                "kids",
            ),
            crumbs_ld([("", "Home"), ("tarieven.html", "Tarieven")]),
        ],
    ),
    "reserveren.html": dict(
        title="Babywellness of massage reserveren in Lommel | Bambine",
        desc=(
            "Reserveer je sessie bij Bambine in Lommel online: kies een behandeling en een "
            f"moment. Of bel {TEL}. Zo verloopt een sessie en dit breng je mee."
        ),
        ld=[BEDRIJF, crumbs_ld([("", "Home"), ("reserveren.html", "Reserveren")])],
        # Optioneel per pagina: extra regels in de head. Hier: vroeg verbinden met het
        # boekingssysteem (form_embed.js en de agenda in de iframe).
        head_extra=(
            '<link rel="preconnect" href="https://link.msgsndr.com">\n'
            '<link rel="preconnect" href="https://api.leadconnectorhq.com" crossorigin>\n'
        ),
    ),
    "cadeaubon.html": dict(
        title="Cadeaubon babywellness Lommel, ook als kraamcadeau | Bambine",
        desc=(
            "Cadeaubon van Bambine in Lommel: babywellness of massage cadeau, ook als "
            "kraamcadeau, voor mama, papa, baby of een meisje vanaf 3 jaar. Digitaal of opgestuurd."
        ),
        ld=[BEDRIJF, crumbs_ld([("", "Home"), ("cadeaubon.html", "Cadeaubon")])],
        # Wie /cadeaubon deelt, ziet de bon zelf (1200x630, gemaakt uit cadeaubon-1600.webp).
        og_image="cadeaubon-og.jpg",
        og_alt="Cadeaubon van Bambine babywellness met het gouden logo",
    ),
    "contact.html": dict(
        title="Contact Bambine Lommel: adres en veelgestelde vragen",
        desc=(
            f"Bambine, {STRAAT}, {POSTCODE} {STAD} (galerij Vivaldi). Bel "
            f"{TEL} of mail {MAIL}. Met antwoorden op de veelgestelde vragen."
        ),
        ld=[
            BEDRIJF,
            crumbs_ld([("", "Home"), ("contact.html", "Contact")]),
            faq_ld(FAQ_SETS["alle"]),
        ],
    ),
    # Cloudflare toont 404.html bij een onbekend adres (wrangler.jsonc: not_found_handling).
    "404.html": dict(
        title="Pagina niet gevonden | Bambine Lommel",
        desc="Deze pagina bestaat niet (meer). Bekijk de tarieven, reserveer of neem contact op.",
        ld=[],
        noindex=True,
        geen_canonical=True,
    ),
}

# --- gedeelde onderdelen ---------------------------------------------------

SPRITE = (ROOT / "assets" / "icons.svg").read_text(encoding="utf-8")


def icon(name: str, cls: str = "ico") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"></use></svg>'


def links_html(items: list[tuple[str, str]], current: str, genummerd: bool = False) -> str:
    uit = []
    for i, (href, label) in enumerate(items):
        cur = ' aria-current="page"' if href == url_van(current) else ""
        extern = href.startswith("http")
        if extern:
            cur = ' target="_blank" rel="noopener"'
        nr = f"<em>0{i + 1}</em>" if genummerd else ""
        # Een nieuw tabblad zeggen we ook aan schermlezers.
        sr = '<span class="sr-only"> (opent in een nieuw tabblad)</span>' if extern else ""
        uit.append(f'<li><a href="{href}"{cur}>{nr}{label}{sr}</a></li>')
    return "".join(uit)


# Het lichte logo is alleen zichtbaar zolang de kop over de hero ligt (.is-over). Op
# pagina's zonder hero en in het menu (lichte achtergrond) laadt het dus niet mee.
BRAND = f"""<a class="brand" href="/">
  <img class="brand-logo" src="/assets/img/logo-160.webp" width="160" height="160" alt="{NAAM}, babywellness and more">
</a>"""
BRAND_LICHT = f"""<a class="brand" href="/">
  <img class="brand-logo" src="/assets/img/logo-160.webp" width="160" height="160" alt="{NAAM}, babywellness and more">
  <img class="brand-logo brand-logo--licht" src="/assets/img/logo-licht-160.webp" width="160" height="160" alt="" aria-hidden="true">
</a>"""

HEADER = """<header class="site-header{headerclass}">
  <nav class="sheet nav" aria-label="Hoofdnavigatie">
    <ul class="nav-links">{links}</ul>
    {brand}
    <div class="nav-side">
      <a class="nav-tel" href="tel:{telhref}">{ic_tel}{tel}</a>
      <a class="btn btn--sm nav-cta" href="/reserveren">Reserveren</a>
      <button class="nav-toggle" aria-expanded="false" aria-controls="drawer" aria-label="Menu openen">{ic_menu}</button>
    </div>
  </nav>
</header>
<div class="drawer" id="drawer" role="dialog" aria-modal="true" aria-label="Menu" data-open="false" aria-hidden="true">
  <div class="drawer-top">
    {brand_drawer}
    <button class="drawer-close" data-drawer-close aria-label="Menu sluiten">{ic_x}</button>
  </div>
  <ul class="drawer-links">{dlinks}</ul>
  <div class="drawer-foot">
    <a class="btn" href="tel:{telhref}">{ic_tel}{tel}</a>
    <a class="btn btn--line" href="mailto:{mail}">{ic_mail}{mail}</a>
  </div>
</div>"""

FOOTER = """<footer class="site-footer">
  <div class="sheet">
    <div class="footer-grid">
      <div>
        <img class="footer-logo" src="/assets/img/logo-licht-320.webp" srcset="/assets/img/logo-licht-160.webp 160w, /assets/img/logo-licht-320.webp 320w" sizes="136px" width="320" height="320" alt="{naam}, babywellness and more" loading="lazy">
        <p class="footer-lead">Babywellness, mamazorg en verwenmomenten in galerij Vivaldi, Lommel.</p>
        <div class="socials">
          <a href="{insta}" rel="noopener me" aria-label="Bambine op Instagram">{ic_ig}</a>
          <a href="{fb}" rel="noopener me" aria-label="Bambine op Facebook">{ic_fb}</a>
          <a href="mailto:{mail}" aria-label="Mail Bambine">{ic_mail}</a>
        </div>
      </div>
      <div>
        <p class="footer-h">Aanbod</p>
        <ul>
          <li><a href="/tarieven#babywellness">Babywellness</a></li>
          <li><a href="/tarieven#mama">Mama &amp; vrouw</a></li>
          <li><a href="/tarieven#kids">Kids</a></li>
          <li><a href="/cadeaubon">Cadeaubon</a></li>
        </ul>
      </div>
      <div>
        <p class="footer-h">Praktisch</p>
        <ul>
          <li><a href="/reserveren">Reserveren</a></li>
          <li><a href="/contact#faq">Veelgestelde vragen</a></li>
          <li><a href="/#ine">Over Ine</a></li>
          <li><a href="{shop}" rel="noopener">Webshop</a></li>
        </ul>
      </div>
      <div>
        <p class="footer-h">Contact</p>
        <ul>
          <li>{straat}<br>{post} {stad}<br>galerij Vivaldi</li>
          <li><a href="tel:{telhref}">{tel}</a></li>
          <li><a href="mailto:{mail}">{mail}</a></li>
          <li>Openingsuren: op afspraak</li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© <span data-year>2026</span> {voluit}</span>
      <span>In samenwerking met <a href="https://emlaunchpad.com" rel="noopener">EM Launchpad</a></span>
    </div>
  </div>
</footer>"""

ACTIONBAR = """<nav class="action-bar" aria-label="Snel contact">
  <a href="tel:{telhref}">{ic_tel}Bellen</a>
  <a href="mailto:{mail}">{ic_mail}Mailen</a>
</nav>"""

LAYOUT = """<!DOCTYPE html>
<html lang="nl-BE" class="no-js">
<head>
<meta charset="utf-8">
<script>document.documentElement.className="js"</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{canonical}<meta name="robots" content="{robots}">
<meta property="og:type" content="website">
<meta property="og:locale" content="nl_BE">
<meta property="og:site_name" content="{voluit}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
{og_url}<meta property="og:image" content="{site}/assets/img/{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{og_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#42342a">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/icon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/fraunces-normal-latin-400-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/mulish-normal-latin.woff2" as="font" type="font/woff2" crossorigin>
{preload}{head_extra}<style>
{fonts}</style>
<link rel="stylesheet" href="/assets/css/site.css?v={v_css}">
{ld}
</head>
<body>
<a class="skip-link" href="#main">Naar de inhoud</a>
{sprite}
{header}
<main id="main">
{body}
</main>
{footer}
{actionbar}
<script src="/assets/js/site.js?v={v_js}" defer></script>
</body>
</html>
"""

# Standaard deelbeeld (og:image) en de alt-tekst ervan; PAGES kan og_image/og_alt overschrijven.
OG_IMAGE = "bambine-og.jpg"
OG_ALT = "Baby gluurt van onder een witte badhanddoek"

COMMON = dict(
    naam=NAAM, telhref=TEL_HREF, tel=TEL, mail=MAIL, straat=STRAAT, post=POSTCODE,
    stad=STAD, insta=INSTA, fb=FB, shop=WEBSHOP, voluit=VOLUIT,
    ic_tel=icon("phone"), ic_menu=icon("menu"), ic_x=icon("x"),
    ic_ig=icon("si-instagram"), ic_fb=icon("si-facebook"), ic_mail=icon("mail"),
)


def vul_in(body: str) -> str:
    """Plaatshouders in de bronnen vervangen door tarieven en vragen."""
    body = re.sub(
        r"<!-- carte:([a-z]+) -->",
        lambda m: carte_html(groep=m.group(1)),
        body,
    )
    body = re.sub(
        r"<!-- carte-namen:(.+?) -->",
        lambda m: carte_html(namen=[n.strip() for n in m.group(1).split("|")]),
        body,
    )
    body = re.sub(r"<!-- faq:([a-z]+) -->", lambda m: faq_html(FAQ_SETS[m.group(1)]), body)
    body = body.replace("<!-- bon-opties -->", bon_opties_html())
    body = body.replace("<!-- bon-verzending -->", euro(VERZENDING))
    # Losse prijzen in de tekst: <!-- prijs:Naam --> en <!-- vanaf:groep --> (laagste prijs).
    body = re.sub(r"<!-- prijs:(.+?) -->", lambda m: prijs(m.group(1)), body)
    body = re.sub(r"<!-- vanaf:([a-z]+) -->", lambda m: vanaf(m.group(1)), body)
    # Naam, adres en telefoon (NAP) uit de constanten bovenaan, zodat ze overal gelijk zijn.
    body = body.replace("<!-- nap:adres -->", f"{STRAAT}<br>{POSTCODE} {STAD}")
    body = body.replace("<!-- nap:tel -->", f'<a href="tel:{TEL_HREF}">{TEL}</a>')
    body = body.replace("<!-- nap:mail -->", f'<a href="mailto:{MAIL}">{MAIL}</a>')
    # Kaart, route en Google-profiel (ook binnen een attribuut, dus &amp; voor &).
    body = body.replace("<!-- kaart-embed -->", html.escape(KAART_EMBED, quote=True))
    body = body.replace("<!-- route -->", html.escape(ROUTE, quote=True))
    body = body.replace("<!-- gbp -->", html.escape(GBP, quote=True))
    over = re.findall(r"<!-- (?:carte|faq|bon-|vanaf|prijs|nap|kaart-embed|route|gbp)[^>]*-->", body)
    if over:
        raise SystemExit(f"Onbekende plaatshouder: {over}")
    return body


def versie(pad: str) -> str:
    """Korte hash van een bestand, zodat browsers na een wijziging de nieuwe versie laden."""
    return hashlib.md5((ROOT / pad).read_bytes()).hexdigest()[:8]


# Headers voor Cloudflare (Workers met statische bestanden). CSS en JS hebben een ?v=-hash
# (fonts.css staat inline in de pagina) en een fontbestand verandert niet: een gewijzigd
# font krijgt een nieuwe bestandsnaam. Een jaar bewaren mag dus. Foto's 30 dagen; een
# vervangen foto krijgt best een nieuwe bestandsnaam. Favicons en manifest 30 dagen.
# HSTS staat in het Cloudflare-dashboard, niet hier (anders krijgt elk antwoord twee headers).
HEADERS = """# Gemaakt door build.py: hier niet aanpassen.
/assets/css/*
  Cache-Control: public, max-age=31536000, immutable

/assets/js/*
  Cache-Control: public, max-age=31536000, immutable

/assets/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  Cache-Control: public, max-age=2592000

/favicon-32.png
  Cache-Control: public, max-age=2592000

/apple-touch-icon.png
  Cache-Control: public, max-age=2592000

/icon-192.png
  Cache-Control: public, max-age=2592000

/icon-512.png
  Cache-Control: public, max-age=2592000

/site.webmanifest
  Cache-Control: public, max-age=2592000

/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
"""


# Groepsnamen zoals op /tarieven en in de footer.
GROEPEN = {"babywellness": "Babywellness", "mama": "Mama & vrouw", "kids": "Kids"}


def llms_txt() -> str:
    """Feitenblad voor AI-assistenten (/llms.txt), volledig uit de constanten hierboven.

    Alleen publieke feiten die ook op de site staan: geen todo's, betaallinks of interne
    gegevens. Staat niet in de sitemap (geen HTML-pagina).
    """
    r = [
        f"# {VOLUIT}",
        "",
        f"> {BEDRIJF['description']}",
        "",
        "## Contact en praktisch",
        "",
        f"- Adres: {STRAAT}, {POSTCODE} {STAD} (galerij Vivaldi)",
        f"- Telefoon: {TEL}",
        f"- E-mail: {MAIL}",
        "- Openingsuren: op afspraak",
        "- Betalen ter plaatse: cash of Payconiq, geen Bancontact",
        "- Afzeggen: minstens 24 uur op voorhand, enkel telefonisch",
        "",
        "## Diensten en tarieven",
    ]
    for groep, titel in GROEPEN.items():
        r += ["", f"### {titel}", ""]
        for d in DIENSTEN:
            if d["groep"] != groep:
                continue
            sub = f" ({d['sub']})" if d.get("sub") else ""
            eenheid = f" {d['eenheid']}" if d.get("eenheid") else ""
            r.append(f"- {d['naam']}{sub}: {d['duur']}, {euro(d['prijs'])}{eenheid}. {d['noot']}")
    if set(GROEPEN) != {d["groep"] for d in DIENSTEN}:
        raise SystemExit("llms.txt: groep in DIENSTEN zonder naam in GROEPEN")
    r += [
        "",
        "## Cadeaubon",
        "",
        f"- Fysieke cadeaubon: wordt opgestuurd, verzending {euro(VERZENDING)} per bestelling, ook bij meerdere bonnen.",
        "",
        "## Veelgestelde vragen",
    ]
    for k in FAQ_SETS["alle"]:
        vraag, antwoord = FAQ[k]
        r += ["", f"### {vraag}", "", antwoord]
    r += [
        "",
        "## Links",
        "",
        f"- [Tarieven]({SITE}/tarieven)",
        f"- [Reserveren]({SITE}/reserveren)",
        f"- [Cadeaubon]({SITE}/cadeaubon)",
        f"- [Contact en veelgestelde vragen]({SITE}/contact)",
        f"- [Instagram]({INSTA})",
        f"- [Facebook]({FB})",
        f"- [Webshop]({WEBSHOP})",
        f"- [Google-bedrijfsprofiel]({GBP})",
        "",
    ]
    tekst = "\n".join(r)
    if "<" in tekst or "todo" in tekst.lower():
        raise SystemExit("llms.txt: HTML of todo in de tekst")
    return tekst


def build() -> None:
    footer = FOOTER.format(**COMMON)
    v_css, v_js = versie("assets/css/site.css"), versie("assets/js/site.js")
    # @font-face-regels inline in de head: één render-blokkerend verzoek minder. fonts.css
    # blijft de bron; de paden worden absoluut (de 404-pagina kan op elk adres staan).
    # Omdat de regels in elke pagina staan, telt een fontwijziging mee in de vergelijking
    # met de vorige build (en dus in lastmod).
    fonts = (ROOT / "assets" / "css" / "fonts.css").read_text(encoding="utf-8")
    fonts = re.sub(r"/\*.*?\*/\s*", "", fonts, flags=re.S).replace("url(../fonts/", "url(/assets/fonts/")
    if "../" in fonts:
        raise SystemExit("fonts.css: onverwacht relatief pad")
    actionbar = ACTIONBAR.format(**COMMON)

    # Lastmod van de vorige build, zodat een pagina die niet veranderde haar datum houdt.
    sitemap_pad = ROOT / "sitemap.xml"
    oud_lastmod = dict(
        re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", sitemap_pad.read_text(encoding="utf-8"))
    ) if sitemap_pad.exists() else {}
    gewijzigd: dict[str, bool] = {}

    for path, meta in PAGES.items():
        body = vul_in((SRC / path).read_text(encoding="utf-8"))
        heeft_cover = 'class="hero-cover"' in body
        header = HEADER.format(
            brand=BRAND_LICHT if heeft_cover else BRAND,
            brand_drawer=BRAND,
            links=links_html(NAV, path),
            dlinks=links_html(DRAWER, path, genummerd=True),
            # Boven de hero start de kop doorzichtig, ook voor het script loopt.
            headerclass=" is-over" if heeft_cover else "",
            **COMMON,
        )
        # Het hero-beeld is het grootste element boven de vouw: vroeg laden. De cursieve
        # Fraunces staat alleen in de hero-kop (<em>), dus die ook voorladen.
        preload = (
            '<link rel="preload" as="image" type="image/webp" fetchpriority="high" '
            'href="/assets/img/baby-onder-handdoek-1600.webp" '
            'imagesrcset="/assets/img/baby-onder-handdoek-800.webp 800w, '
            '/assets/img/baby-onder-handdoek-1600.webp 1600w" imagesizes="100vw" '
            'media="(min-aspect-ratio: 4/5)">\n'
            '<link rel="preload" as="image" type="image/webp" fetchpriority="high" '
            'href="/assets/img/baby-onder-handdoek-staand-900.webp" media="(max-aspect-ratio: 4/5)">\n'
            '<link rel="preload" href="/assets/fonts/fraunces-italic-latin-400.woff2" as="font" '
            'type="font/woff2" crossorigin>\n'
            if heeft_cover else ""
        )
        url = SITE + url_van(path)
        page = LAYOUT.format(
            title=html.escape(meta["title"], quote=True),
            desc=html.escape(meta["desc"], quote=True),
            canonical="" if meta.get("geen_canonical") else f'<link rel="canonical" href="{url}">\n',
            og_url="" if meta.get("geen_canonical") else f'<meta property="og:url" content="{url}">\n',
            robots="noindex, follow" if meta.get("noindex") else "index, follow, max-image-preview:large",
            site=SITE,
            # Deelbeeld: standaard de hero; een pagina kan een eigen beeld van 1200x630 geven.
            og_image=meta.get("og_image", OG_IMAGE),
            og_alt=html.escape(meta.get("og_alt", OG_ALT), quote=True),
            voluit=html.escape(VOLUIT),
            preload=preload,
            head_extra=meta.get("head_extra", ""),
            fonts=fonts,
            ld=jsonld(*meta["ld"]) if meta["ld"] else "",
            v_css=v_css,
            v_js=v_js,
            sprite=SPRITE,
            header=header,
            body=body,
            footer=footer,
            actionbar=actionbar,
        )
        doel = ROOT / path
        oud = doel.read_text(encoding="utf-8") if doel.exists() else None
        gewijzigd[path] = oud != page
        doel.write_text(page, encoding="utf-8")
        print(f"  ✓ {path}  ({len(page) // 1024} kB)")

    # Sitemap: URL's zonder .html. Lastmod is vandaag als de gebouwde pagina inhoudelijk
    # veranderde (ook door DIENSTEN, FAQ of de gedeelde schil) of nog geen datum had; anders
    # blijft de datum uit de vorige sitemap.xml. Een checkout of herbouw zonder wijziging
    # laat lastmod dus staan. Pagina's met noindex (404) staan er niet in.
    vandaag = datetime.date.today().isoformat()

    def lastmod(p: str) -> str:
        oud = oud_lastmod.get(SITE + url_van(p))
        return vandaag if gewijzigd[p] or not oud else oud

    urls = "".join(
        f"<url><loc>{SITE}{url_van(p)}</loc>"
        f"<lastmod>{lastmod(p)}</lastmod>"
        f"<changefreq>monthly</changefreq>"
        f"<priority>{'1.0' if p == 'index.html' else '0.8'}</priority></url>"
        for p, meta in PAGES.items()
        if not meta.get("noindex")
    )
    sitemap_pad.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + urls
        + "</urlset>\n",
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8"
    )
    (ROOT / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    (ROOT / "_headers").write_text(HEADERS, encoding="utf-8")
    print("  ✓ sitemap.xml, robots.txt, llms.txt, _headers")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows-console kent ✓ niet
    print("Bambine bouwen …")
    build()
    print("Klaar.")

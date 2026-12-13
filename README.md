# Bambine

De website van **Bambine babywellness & mamazorg** (Michiel Jansplein 28/b2, 3920 Lommel,
galerij Vivaldi), live op **https://bambine.be**. Gemaakt door **EM Launchpad**.

Een snelle, statische site zonder CMS. De inhoud komt van de vorige bambine.be en van Ine:
dezelfde diensten, tarieven, voorwaarden, veelgestelde vragen en contactgegevens, in
warmere bewoording. Er is niets bijverzonnen. Wat nog niet gekend is, staat op de site als
*nog aan te vullen* (zoek op `class="todo"`).

## Pagina's

| Pagina | Inhoud |
|---|---|
| `index.html` | Hero met vullend beeld, hydrotherapie, het aanbod in drie rijen, over Ine, citaat met fotogalerij, cadeaubon, vier vragen en contact |
| `tarieven.html` | Alle diensten als menukaart, met ankers `#babywellness`, `#mama`, `#kids`, `#cadeaubon` en `#praktisch` (betalen, afzeggen, aansprakelijkheid) |
| `reserveren.html` | Online reserveren via het boekingssysteem van Bambine (`#boeken`), bellen of mailen als alternatief, het verloop van een sessie babywellness en wat je vooraf moet weten |
| `cadeaubon.html` | Keuze tussen een **digitale** bon (online checkout) en een **fysieke** bon die opgestuurd wordt (per behandeling online betalen via een betaallink, bon + verzending; een eigen bedrag via een ingevulde mail aan Ine). Met `#digitaal` of `#fysiek` in de link opent meteen de juiste keuze |
| `contact.html` | Adres, gegevens, een kaart die pas na een klik laadt, en alle veelgestelde vragen |
| `404.html` | Foutpagina bij een onbekend adres, met links naar tarieven, reserveren, cadeaubon en contact (`noindex`) |

Verder: `sitemap.xml`, `robots.txt`, `llms.txt`, `_headers`, `site.webmanifest`, favicons, zelf gehoste
webfonts en een iconensprite.

Interne links en canonicals zijn **zonder `.html`** en beginnen met `/` (`/tarieven`,
`/contact#faq`, `/`). Cloudflare serveert `tarieven.html` op `/tarieven`; de 404-pagina
kan op elk adres verschijnen, daarom zijn ook de paden naar CSS, JS en beelden in de
gedeelde schil absoluut.

## Bouwen

De pagina's worden samengesteld uit `src/*.html` (enkel de inhoud van `<main>`) plus de
gedeelde schil in `build.py`: head, navigatie, footer, meta-tags en JSON-LD.

```bash
python3 build.py
```

**Tarieven en veelgestelde vragen staan maar op één plek**, bovenaan `build.py`
(`DIENSTEN` en `FAQ`). In de bronnen staan plaatshouders die bij het bouwen ingevuld
worden:

- `<!-- carte:babywellness -->`, `<!-- carte:mama -->`, `<!-- carte:kids -->`: de menukaart van één groep
- `<!-- carte-namen:Hydrotherapie|Sessie Bambine -->`: losse diensten op naam
- `<!-- faq:home -->`, `<!-- faq:reserveren -->`, `<!-- faq:cadeaubon -->`, `<!-- faq:alle -->`: een set vragen (`FAQ_SETS`)
- `<!-- prijs:Hydrotherapie -->`: de prijs van één dienst op naam
- `<!-- vanaf:mama -->`: de laagste prijs van een groep
- `<!-- bon-opties -->`, `<!-- bon-verzending -->`: de keuzelijst en de verzending van de fysieke bon
- `<!-- nap:adres -->`, `<!-- nap:tel -->`, `<!-- nap:mail -->`: adres, telefoon en e-mail uit de
  constanten bovenaan `build.py` (`STRAAT`, `POSTCODE`, `STAD`, `TEL`, `MAIL`)
- `<!-- kaart-embed -->`, `<!-- route -->`, `<!-- gbp -->`: de kaart, de routelink en het
  Google-bedrijfsprofiel (`KAART_EMBED`, `ROUTE`, `GBP`)

Een onbekende of niet ingevulde plaatshouder stopt de build.

Ook de description van `/tarieven` en `priceRange` komen uit `DIENSTEN`. De
FAQPage-markup staat alleen op `/contact` (alle vragen); op home, reserveren en cadeaubon staan de
vragen wel zichtbaar, zonder markup, om dubbele markup te vermijden.

Zo zeggen de pagina en de structured data (Offer, FAQPage) altijd hetzelfde. Een prijs
aanpassen doe je dus in `build.py`, daarna opnieuw bouwen.

## Publiceren

De site draait op **Cloudflare Workers met statische bestanden** (Worker `bambine`).
De bron staat in de GitHub-repository `EMLaunchpad-Demo/bambine`. De bestanden in de root
zijn de site.

- `wrangler.jsonc`: naam van de Worker, `assets.directory "."` en
  `not_found_handling "404-page"` (onbekende adressen tonen `404.html`).
- `.assetsignore`: wat niet publiek mag (README, `build.py`, `src/`, `emails/`,
  `boekingssysteem/`, `.claude/`, `_screens/` …). Zonder dit bestand staat alles online.
- `_redirects`: 301's van de oude adressen (`/over-mij`, `/veelgestelde-vragen`,
  `/tarieven/` …) en van de `.html`-adressen naar de URL zonder extensie.
- `_redirects`: ook `/index`, `/index/`, `/404` en `/404.html` gaan met één 301 naar `/`,
  en `/favicon.ico` naar `/favicon-32.png`.
- `_headers`: wordt door `build.py` geschreven (caching voor `/assets/`, de favicons en
  `site.webmanifest`, `nosniff` en `Referrer-Policy`). HSTS staat in het Cloudflare-dashboard,
  niet hier.
- `sitemap.xml`: `lastmod` wordt alleen vandaag als de gebouwde pagina echt veranderde
  (ook door een prijs in `DIENSTEN` of de gedeelde schil); anders blijft de vorige datum.

Lokaal testen: `npx wrangler dev` (kent de URL's zonder `.html`, de redirects en de
404-pagina; `python -m http.server` niet). Na een deploy: de sitemap opnieuw indienen in
Search Console.

## Bronnen van de inhoud

Alles komt van bambine.be (home, tarieven, veelgestelde vragen, over mij, cadeaubon,
contact), gelezen op 23 september 2026. De diensten en prijzen (`DIENSTEN` in `build.py`)
zijn bijgewerkt volgens de prijslijst van Ine (25/10/2026). Aanvullend, met akkoord van EM Launchpad, uit het
artikel over Ine op Beeldig Nieuws (3 juni 2026): haar achternaam, dat ze geboren en
getogen is in Lommel en in Balen woont, en dat ze één op één werkt.

Waar de oudere briefing en bambine.be verschilden, volgt de site bambine.be:

- Babywellness kan tot **ongeveer 20 maanden** (niet 9).
- De **Shantala babymassage** bestaat ook los: je geeft ze zelf, onder begeleiding van Ine.
- Voor de **cadeaubon** kies je zelf het bedrag.
- Ook op de site: zwangerschapsmassage en ontspanningsmassage, kids
  ontspanningsmassage en Mini en me. De actuele prijzen staan alleen in `DIENSTEN` in
  `build.py`.
- **Betalen** ter plaatse kan cash of met Payconiq, niet met Bancontact. Een cadeaubon kan je
  online betalen (digitaal via de checkout, fysiek per behandeling via een betaallink).

## Foto's en logo

Alle beelden komen van bambine.be. Ze staan als webp in `assets/img/`: 1600 px breed voor
grote beelden, 800 px voor kleine. De hero heeft ook een staande uitsnede voor smalle
schermen. Elke foto is bekeken en heeft een beschrijvende alt-tekst.

| Bestand | Wat erop staat | Waar |
|---|---|---|
| `baby-onder-handdoek-*` | Baby gluurt van onder een witte badhanddoek | Hero, deelbeeld (`bambine-og.jpg`) |
| `zeepbellen-hand-*` | Kinderhandje vol zeepbelletjes | Home, hydrotherapie |
| `baby-onder-dekentje-*` | Baby met blauwe ogen onder een wit dekentje | Home, aanbod |
| `zwangere-buik-*` | Zwangere buik in een roze jurk, handen in hartvorm | Home en tarieven, mama & vrouw |
| `meisje-gezichtsmassage-676` | Meisje krijgt een gezichtsmassage (uitsnede van `mini-en-me`) | Home, kids |
| `ine-met-baby-*` | Ine met een pasgeboren baby in de praktijk | Home, over Ine |
| `babyvoetjes-in-doek-*`, `baby-gaapt-teddybeer-*`, `handen-rond-babyvoetjes-*` | Sfeerbeelden | Galerij, tarieven, reserveren |
| `kind-rugmassage-*` | Kind krijgt een rugmassage | Tarieven, kids |
| `mini-en-me-*` | Vrouw en meisje krijgen samen een gezichtsmassage | Tarieven |
| `cadeaubon-*` | De cadeaubon van Bambine | Home, tarieven, cadeaubon |
| `logo-*`, `logo-licht-*` | Het huidige logo (gouden cirkel) en een lichte variant voor donkere vlakken | Header en footer (het lichte headerlogo staat alleen op pagina's met een hero: `BRAND_LICHT` in `build.py`) |

De favicons (`favicon-32.png`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png`) zijn
gemaakt van het site-icoon van bambine.be.

## Ontwerp

De merkkleuren zijn goud, lichtbruin en wit.

| Rol | Kleur |
|---|---|
| Grond | wit `#ffffff` en warm crème `#fbf8f3` |
| Goud (knoppen, lijnen, accenten op donker) | `#c8aa66` |
| Goud voor grote cijfers op licht (3,3:1) | `#a8884a` |
| Goud voor tekst op licht (4,7:1 of meer) | `#8a6a35` |
| Donkerbruin (donkere secties, footer) | `#42342a` en `#2b211a` |
| Tekst | `#241d18` |

Knoppen zijn goud met donkere tekst (7:1); wit op goud zou onder de norm blijven.

Typografie: **Fraunces** (display) en **Mulish** (tekst), allebei zelf gehost in
`assets/fonts/`. De site maakt dus geen verbinding met Google tijdens het bezoek. Er zijn
drie uitzonderingen. De kaart op de contactpagina laadt pas als de bezoeker erop klikt. De
online checkout van de digitale cadeaubon laadt pas als het blok bijna in beeld is (of
meteen, als de bezoeker zelf kiest of via `#digitaal` binnenkomt). De reserveerpagina laadt
het boekingssysteem (LeadConnector).

De `@font-face`-regels staan in `assets/css/fonts.css`; `build.py` zet ze bij het bouwen
inline in de head van elke pagina (met paden `/assets/fonts/`), zodat er geen apart
stylesheet hoeft te laden. Fraunces is ingeperkt tot wat `site.css` gebruikt: rechtop
gewicht 400 tot 700 en SOFT 0 tot 80 (WONK en opsz variabel), cursief alleen gewicht 400,
SOFT 80, WONK 0 (de cursieve kop in de hero). De volledige variabele bestanden
(`fraunces-*-latin.woff2`, `fraunces-*-latin-ext.woff2`) zijn verwijderd; ze staan nog in de
git-geschiedenis als bron voor nieuwe subsets. Gebruik je Fraunces met een ander gewicht of andere SOFT- of WONK-waarde, maak dan nieuwe
bestanden met fontTools (`varLib.instancer`), onder een **nieuwe naam**: `/assets/fonts/`
staat een jaar in de cache zonder `?v=`.

De opbouw is redactioneel, niet het gangbare stramien van kaartjes en iconen:

- een **hero met vullend beeld** en een warme bruine sluier, met de navigatie doorzichtig
  erover en een gouden knop "Reserveren";
- **genummerde secties** met een gouden haarlijn;
- **haarlijnen in plaats van kaders**, en een **asymmetrisch raster** van 12 kolommen;
- **bogen** als enige beeldvorm;
- het **aanbod als afwisselende rijen**, de **tarieven als menukaart**;
- **één groot citaat** van Ine. Er is geen reviewblok: bambine.be heeft geen reviews. /contact linkt naar het Google-bedrijfsprofiel (`GBP`), zonder reviews, aantal of score.

De animaties zijn rustig (tekst schuift zacht omhoog, beeld zoomt licht uit) en staan
helemaal uit bij `prefers-reduced-motion`. Zonder JavaScript blijft alles zichtbaar. De kop,
de hero en het eerste blok eronder wachten niet op het script: ze zijn meteen zichtbaar en
schuiven alleen zacht omhoog.

## Cadeaubon: digitaal en fysiek

- **Digitaal**: de embed van de gift card checkout staat in `src/cadeaubon.html`
  (`data-gc-id="6ab3febee345593058111650"`). `site.js` laadt het script
  (`gc-embed.parent.js`) pas wanneer "Digitale cadeaubon" gekozen is en het blok bijna in
  beeld is (binnen 600 px). Digitaal staat standaard aan; wie zelf kiest of via `#digitaal`
  binnenkomt, krijgt de checkout meteen. Het script moet vlak na
  de `div` komen; `site.js` zet het daar. Bedragen, taal en omschrijving van de bon stel je
  in de checkout zelf in, niet op deze site. De tekst ernaast blijft neutraal: je kiest een
  bedrag voor de digitale bon; een bon voor een bepaalde behandeling kies je bij de fysieke
  bon. Noem op de site dus geen bedragen van de checkout.
- **Fysiek**: de bon wordt opgestuurd. De bezoeker kiest wat hij cadeau geeft. De
  keuzelijst met behandelingen en prijzen komt uit `DIENSTEN` in `build.py` (plaatshouder
  `<!-- bon-opties -->`).
  - **Een behandeling** betaal je meteen online. Elke behandeling heeft een eigen betaallink
    in `BON_LINKS` in `build.py`, met als bedrag de prijs plus de verzending (`VERZENDING`,
    plaatshouder `<!-- bon-verzending -->`). De pagina toont de bon, de verzending en het
    totaal, en een knop naar de betaalpagina (in hetzelfde tabblad). Het leveradres vult de
    koper daar in. Moet de naam in de keuzelijst preciezer zijn dan in `DIENSTEN` (de
    verwensessie is een bon voor 1 kind), dan staat die in `BON_LABELS`.
  - **Een eigen bedrag** kan niet online. Het formulier vraagt het bedrag, het leveradres
    (eventueel met de naam van wie hem krijgt) en je gegevens, en maakt een ingevulde mail
    aan info@bambine.be vanuit het mailprogramma van de bezoeker, met de verzending erbij
    vermeld.
  - Zonder JavaScript valt het formulier terug op een gewone `mailto`-verzending.
  - **Prijs of verzending gewijzigd?** Maak dan eerst in ons platform een nieuwe prijs en
    betaallink aan en zet die in `BON_LINKS`. De build stopt zolang een totaal in
    `BON_LINKS` niet klopt met de prijs in `DIENSTEN` plus `VERZENDING`, of als een dienst
    geen betaallink heeft.
- **Vragen**: onderaan staat de FAQ-set `cadeaubon` (`<!-- faq:cadeaubon -->`): of je een
  cadeaubon kan geven, hoe lang hij geldig is en hoe je betaalt. Die vragen staan zonder
  FAQPage-markup; de markup staat alleen op `/contact`.

## Online reserveren

De insluitcode van het boekingssysteem staat in `src/reserveren.html` (sectie `#boeken`),
met `form_embed.js` direct na de iframe. `form_embed.js` verbergt de agenda tot die meldt
dat ze geladen is, en past daarna de hoogte aan. Het laadt `async`, zodat `site.js` (menu,
koppen) niet op het boekingssysteem wacht; de head van die pagina verbindt vooraf met
`link.msgsndr.com` en `api.leadconnectorhq.com` (`head_extra` in `PAGES`). Komt die melding niet door (zoals bij testen op
localhost), dan toont `site.js` de agenda na vier seconden toch. Onder de agenda staat een
link om ze in een nieuw venster te openen. De taal en de teksten van de agenda stel je in
het boekingssysteem zelf in.

### Stijl van de boekingspagina

`boekingssysteem/custom-code.html` geeft de boekingspagina zelf dezelfde huisstijl als de
site (goud, bruin en wit, Fraunces en Mulish). Plak de volledige inhoud in GoHighLevel in
het veld "Custom CSS" van de boekingspagina, **inclusief de `<style>`-tags**: GHL zet dat
veld als HTML in de pagina, dus kale CSS verschijnt als tekst en doet niets. De CSS is getest op de echte pagina: de
categorieën, de lijst met diensten, de kalender met tijdsloten en het formulier.

## E-mails voor de afspraak-automatisaties

In `emails/` staan vijf HTML-e-mails voor de automatisaties van de boekingen in
GoHighLevel: `01-afspraak-bevestigd`, `02-annulering`, `03-opnieuw-inplannen`,
`04-herinnering` en `05-opvolging-review`. Open een bestand, kopieer alles en plak het in de
code-editor van de e-mail. Onderwerp en voorvertoning staan bovenaan als commentaar.

De e-mails gebruiken alleen merge-velden van de servicekalender (`serviceBooking.*` en,
binnen de lus over de diensten, `this.*`). Aanpassen doe je in `emails/maak.py`, daarna:

```bash
python3 emails/maak.py
```

## SEO en toegankelijkheid

Per pagina een eigen title, description, canonical en OG-tags. Structured data:
`HealthAndBeautyBusiness` (adres, betaalwijzen, logo, sociale profielen en alle diensten
met hun prijs), `Service` en `Offer` per groep, `FAQPage`, `BreadcrumbList` en `WebSite`.
Verder `sitemap.xml`, `robots.txt`, `lang="nl-BE"`, één h1 per pagina, een skip-link,
alt-teksten op elke foto, toetsenbordbediening voor het menu en de vragen, en contrast
volgens WCAG AA.

- **`llms.txt`**: een kort feitenblad voor AI-assistenten op `/llms.txt`. `build.py` schrijft het
  volledig uit de constanten (`VOLUIT`, de description van het bedrijf, adres, telefoon,
  e-mail, `DIENSTEN`, `VERZENDING`, alle `FAQ` en de links), dus het loopt nooit uit de pas
  met de site. Niet met de hand aanpassen. Het staat niet in de sitemap en `.assetsignore`
  blokkeert het niet (de naam moet `.txt` blijven: `*.md` wordt niet gepubliceerd).
- **Plaatshouders**: prijzen (`prijs:`, `vanaf:`), naam, adres en telefoon (`nap:`), de
  route en de kaart (`route`, `kaart-embed`) komen bij het bouwen uit de constanten (zie
  Bouwen). Typ ze dus niet zelf in een bron.
- **FAQPage** staat alleen op `/contact`. Home, reserveren en cadeaubon tonen een deel van
  de vragen zonder markup.
- **`lastmod`** in `sitemap.xml` wordt alleen vandaag als de gebouwde pagina echt
  veranderde; twee keer bouwen zonder wijziging geeft geen verschil.
- **'babyspa'** is een synoniem uit de oude bambine.be. Gebruik het hoogstens 1 à 3 keer per
  pagina, naast 'babywellness'.

## Nog aan te vullen

- **Privacyverklaring**: nog niet live. Ze staat klaar op de lokale branch
  `wacht/privacy` (pagina `/privacy`, link in de footer, 301's voor `/privacy/` en
  `/privacy.html`). Ze wacht op het ondernemingsnummer en de bewaartermijnen van Ine
  (`class="todo"`).
- **Foto's van de praktijk zelf**, als Bambine die heeft. Alleen `ine-met-baby` is in de
  zaak genomen; de andere beelden zijn sfeerbeelden.

Openingsuren: "op afspraak" (footer en contactpagina, sinds 14/10/2026). De 301's van de
oude adressen staan in `_redirects`.

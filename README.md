# Lijstjes

Gedeelde gezinslijstjes als installeerbare web-app (PWA): een lijst per winkel, losse lijsten, templates, inzicht in koopgedrag, een winkelronde langs meerdere winkels, live meekijken en Todo-lijsten.
Zonder Firebase-configuratie draait de app in demomodus (alleen lokaal), zodat je direct kunt proberen: open `index.html`.

## Bestanden

| Bestand | Doel |
|---|---|
| `index.html` | De hele app (opmaak, logica en de vaste catalogus van ongeveer 380 bekende producten) |
| `firebase-config.js` | Jouw Firebase-configuratie; blijft staan bij updates van `index.html` |
| `firestore.local.rules` | Toegangsregels met de vaste lijst mailadressen. Staat bewust niet op GitHub (zie `.gitignore`) |
| `sw.js`, `manifest.webmanifest`, `icon-*.png`, `badge.png` | Installeren op het beginscherm en offline starten (bij slecht bereik na 2,5 seconden de opgeslagen versie) |
| `worker.js`, `functions/api/push.js`, `wrangler.jsonc`, `.assetsignore`, `_headers` | Hosting en pushmeldingen bij Cloudflare (zie hieronder) |
| `firebase.json` | Alleen voor de toegangsregels: `firebase deploy --only firestore:rules` |
| `tests/` | Automatische tests: `python tests/alles.py` (nodig: Python met Playwright en Chrome) |

## Eenmalig koppelen (ongeveer 10 minuten)

1. Maak op https://console.firebase.google.com een project aan.
2. **Authentication > Sign-in method**: zet Google aan.
3. **Firestore Database**: maak een database aan (productiemodus, regio `eur3` of `europe-west4`).
4. **Projectinstellingen > Jouw apps > Web-app toevoegen** en plak de waarden in `firebase-config.js`.
5. Zet in `firestore.local.rules` de Google-adressen van je gezin.
6. Zet de regels live: plak de inhoud van `firestore.local.rules` in de Firebase-console bij Firestore Database, Rules, en kies Publish. Let op: staat in het lokale bestand nog een voorbeeldadres, dan sluit je jezelf daarmee buiten.
7. Koppel de repository aan Cloudflare (zie Hosting) en voeg het adres toe onder **Authentication > Settings > Authorized domains**.
8. Op de telefoon: open de link, log in, en zet de app via het browsermenu op het beginscherm.

## Beveiliging

De toegang wordt afgedwongen door `firestore.local.rules` op de server, niet in de app. Wie niet in de lijst staat kan wel inloggen met Google, maar krijgt niets te zien en kan niets schrijven. De waarden in `firebase-config.js` zijn geen geheim.

## Gegevensmodel (Firestore)

- `lists/boodschappen/items/{sleutel}`: de producten op de winkellijsten: naam, cat, qty, unit, note, store (op welke winkellijst), checked, missing en wie het deed. De sleutel is de genormaliseerde productnaam, waardoor hetzelfde product nooit dubbel op een lijst komt en gelijktijdig ophogen veilig optelt.
- `products/{sleutel}`: alleen producten die jullie gebruiken: naam, schap, vaste winkel, eenheid en standaardhoeveelheid, hoe vaak toegevoegd, de aankopen met hoeveelheid (`log`, voor Inzicht) en tijdelijk verborgen (`snooze`). De bekende producten staan als catalogus in `index.html`; wat hier staat gaat daarvoor.
- `stores/{id}`: naam, logo, looproute (schapvolgorde) en of de winkel schappen gebruikt.
- `xlists/{id}` en `xitems/{lijst|sleutel}`: de losse lijsten (zonder winkel) en hun items.
- `cats/{id}`: eigen schappen en aanpassingen aan de standaardschappen.
- `templates/{id}`: naam en producten, met per product de winkel.
- `history/{tijdstip}`: de laatste 10 winkelbezoeken (Vorige lijsten).
- `todolists/{id}` en `todos/{id}`: de Todo-lijsten (naam, kleur, plaatje) en de taken (tekst, gedaan, volgorde).
- `push/{apparaat}`: aangemelde apparaten voor meldingen.
- `state/tour`: de lopende winkelronde (winkels in volgorde, wie, wanneer) en de onthouden route. Gedeeld, zodat meekijken werkt.
- `state/cfg`: of de lijst Boodschappen aan staat en de standaardwinkel. `state/mig`: welke eenmalige omzetting al gedaan is.

Per apparaat (niet gedeeld) worden alleen het thema, de compactheid, de laatst geopende lijst, het scangeluid en de meldingskeuzes onthouden.

Reeksen wijzigingen (afronden, sorteren, een lijst wissen) gaan met `bulk()` in een keer naar Firestore. Documenten zonder naam worden overgeslagen: die ontstaan als de een iets wist terwijl de ander het net afvinkt.

## Hosting en pushmeldingen (Cloudflare Worker)

De app draait als Cloudflare Worker op https://boodschappen.mrodenhuis.workers.dev/, gekoppeld aan deze repository: elke push naar `main` zet hem live. Firebase blijft voor de gegevens (Firestore) en de Google-login.

- `wrangler.jsonc`: instellingen van de Worker. De bestanden van de app worden rechtstreeks geserveerd; alleen `/api/*` gaat langs `worker.js`.
- `worker.js`: stuurt `/api/push` door naar `functions/api/push.js`, die de meldingen versleutelt en verstuurt.
- `.assetsignore`: wat niet online komt (README, Firebase-bestanden, de Worker-code zelf). `_headers`: `sw.js` en `index.html` altijd vers ophalen.
- Geheim bij Cloudflare (Worker, Settings, Variables and Secrets): `VAPID_PRIVATE_KEY`, type Secret, waarde uit `vapid-private.local.txt` (niet in git). De openbare sleutel staat in `wrangler.jsonc` en `index.html`. `FIREBASE_PROJECT` in `wrangler.jsonc` moet gelijk zijn aan `projectId` in `firebase-config.js`.
- Het adres van de Worker (`*.workers.dev`) moet in Firebase bij Authentication, Settings, Authorized domains staan.

Start iemand een winkelronde, dan krijgen de anderen een melding ("Anne is gaan winkelen"); met een tik ga je meteen meekijken. Ook bij Todo krijgt de ander een melding: iets toegevoegd, afgerond of verwijderd, of een lijst gemaakt of verwijderd. Wijzigingen worden een paar seconden verzameld en in een melding gebundeld; met een tik open je die lijst. Per apparaat kun je in Meer, Instellingen, Meldingen kiezen welke soorten je wilt (velden `winkel` en `todo` in de collectie `push`). Web Push met eigen VAPID-sleutels, verstuurd door `functions/api/push.js`.
- Aanmelden doet ieder apparaat zelf in Meer, Instellingen, Meldingen. Het adres komt in Firestore-collectie `push`; de functie leest die met het token van de winkelaar, dus alleen het gezin kan meldingen laten versturen.

## Later: herinnering als een ronde stilligt

Doel: wie aan het winkelen is en 30 minuten niets afvinkt (vaak: al bij de kassa), krijgt een melding "Je winkelronde staat nog open" met de knop **Ronde afronden**. Na 2 uur rondt de app de ronde zelf af; dat werkt nu al zonder server.

Wat al klaar staat in de app:
- `state/tour.last`: tijdstip van het laatste vinkje (en `at` = start, `by` = wie winkelt, `active`).
- `sw.js` toont knoppen onder een melding: stuur `acties:[{actie:"afronden", titel:"Ronde afronden", url:"./?afronden=1"}]` mee.
- De app opent met `?afronden=1` direct het afrondscherm, met de keuze per product wat toch gekocht is.
- Na automatisch afronden (2 uur stil) staat in `state/naloop` welke producten niet waren afgevinkt; de winkelaar krijgt bij het openen eenmalig de vraag wat toch gekocht is.

Nog te bouwen: een Cron Trigger op dezelfde Worker (een `scheduled`-functie in `worker.js`), bijvoorbeeld elke 10 minuten. Die heeft een Firebase-serviceaccount nodig (Secret), omdat er geen gebruiker ingelogd is om mee te lezen. Stappen per run: `state/tour` lezen; als `active` en `now - max(at, last) > 30 min` en nog geen `herinnerd`, dan via dezelfde versleuteling als `functions/api/push.js` een melding sturen naar de apparaten in `push` met het e-mailadres van de winkelaar (`state/tour.mail`), en `herinnerd:true` op de tour zetten.

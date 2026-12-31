# RemoteLive

Open op je telefoon met Tailscale het adres uit `%LOCALAPPDATA%\PartyBobs\BobLive\address.txt`. Kies op **/** een game. **‹ Games** brengt je terug. **⛶** opent volledig scherm. De pc moet ingeschakeld zijn en de gebruiker aangemeld. Elke game heeft één speler tegelijk en stopt uiterlijk na 24 uur zonder speler. De stream geeft beeld, aanrakingen en het bestaande spelgeluid door. Tik in het spel of op de luidspreker om geluid te activeren. De luidspreker rechtsboven dempt alleen deze browser. De browser onthoudt de keuze voor alle spellen op dit adres.

## Geluid

Alle testkopieën krijgen `RemoteLiveAudio.cs` via de host. OnAudioFilterRead leest de mix van de eigen AudioListener, ook bij vertraagde speltijd. Zonder werkende audiocallback schakelt de testkopie over op AudioRenderer. In die modus kan de speltijd ook het geluid vertragen of pauzeren. De microfoon en de systeemaudio van de pc blijven buiten de stream. De audioblokken gaan via een aparte geauthenticeerde loopbackverbinding naar dezelfde gameserver. De speler ontvangt PCM16 mono via de bestaande WebSocket, ook bij WebRTC-beeld. Bij 48 kHz is dit circa 0,77 Mbit/s extra. Een gedempte of verborgen speler krijgt geen audioblokken.

Een scène zonder actieve audiobronnen blijft stil. Controleer bij problemen het mediavolume op de telefoon, de luidsprekerknop, de geluidsinstellingen van het spel en `RemoteLive audio first block` in play.log. Test ook dempen, hervatten en terugkeren via Games. De browsertest meldt de piekwaarde van de afgespeelde blokken. Nul betekent dat er op dat moment stilte in de mix zat.

| Game | Route | Geïsoleerde kopie |
| --- | --- | --- |
| Party Bobs | /party | Library/BobLivePlayer |
| Brainmaxxing 9000 | /brain | Library/BrainLivePlayer |
| Wordfitt | /wordfitt | Library/WordfittLivePlayer |
| Crash Pets | /crashpets | Library/crashpetsLivePlayer |
| Death Is No Excuse | /dine | Library/dineLivePlayer |
| Drift Gear | /driftgear | Library/driftgearLivePlayer |
| Kitchen Royale | /kitchen | Library/kitchenLivePlayer |
| My Little Roomies | /roomies | Library/roomiesLivePlayer |
| My Little Roomies 2 | /roomies2 | Library/roomies2LivePlayer |
| Nauti Gills | /nauti | Library/nautiLivePlayer |
| Planet Rockshot | /rockshot | Library/rockshotLivePlayer |
| Punchball | /punchball | Library/punchballLivePlayer |
| Spinblades | /spinblades | Library/spinbladesLivePlayer |

De Windows-taak `RemoteLive` start bij aanmelding. De Python-supervisor start de Tailscale-gateway en één lokale server per aanwezig project. De gateway accepteert alleen persoonlijke, ongetagde apparaten van dezelfde gebruiker. De apparaatnaam is `remote-live`. Hergebruik de bestaande profielmap voor dezelfde Tailscale-identiteit en hetzelfde IP-adres. De oude hoofdlink opent nu het keuzescherm. De oude WebSocket-route `/live` blijft werken voor Party Bobs.

## Spelstatus en capaciteit

De startpagina ververst de status elke twee seconden. **Starten** opent een nieuwe testkopie. **Bezig met starten** betekent dat de plek al gereserveerd is. **Direct spelen** hergebruikt de draaiende kopie. **In gebruik** geeft aan dat er een speler verbonden is. Bij een verborgen tabblad verbreekt de automatische speler de verbinding en bij terugkeer verbindt hij opnieuw.

Maximaal vier RemoteLive-editors tellen mee, inclusief opstarten en afsluiten. De gewone editor valt erbuiten. Bij een vijfde spel stopt de langst inactieve sessie via haar eigen idle-signaal. De plek komt pas vrij na het afsluiten van het proces. Als alle vier bezet zijn, wacht het nieuwe spel zonder een speler te onderbreken. Een afgesloten sessie begint de volgende keer opnieuw.

De actieve sessie streeft naar 60 FPS. Zonder speler gaat Unity naar 1 FPS en stopt de stream. Na 24 uur zonder speler sluit de kopie. Elke drie seconden controleert de server het beschikbare fysieke geheugen van Windows. Onder 4 GB (4.096 MiB) sluit eerst de langst inactieve testkopie. De server wacht tot die is afgesloten en meet opnieuw voordat hij eventueel een volgende sluit. Actieve spelers, opstartende kopieën en de gewone editor blijven ongemoeid. Controleer de meting in het projectlog via `RemoteLive target`. De server beheert `Library/BobLive/state.txt` zelf.

## Installatie op Windows

1. Zet de Unity-projecten naast `~UnityScripts`. Controleer de geïnstalleerde Unity-versies. Alleen aanwezige projecten krijgen een lokale server.
2. Gebruik Python 3.12 en Go volgens `tail/go.mod`. Voer hier `./Setup.ps1` uit, eventueel met `-Go 'pad/naar/go.exe'`. De omgeving en gateway komen in `%LOCALAPPDATA%\RemoteLive`. Installeer bij een eerste inrichting met `./Install.ps1` en start met `Start-ScheduledTask RemoteLive`. Laat oude PrivatePlay-taken uitgeschakeld. Start nooit twee gateways op hetzelfde profiel.
3. Meld zo nodig het apparaat aan via de tijdelijke link in `%LOCALAPPDATA%\PartyBobs\BobLive\login.txt`. Houd het profiel, de link en alle sessiesleutels privé. De gateway opent geen LAN-poort.
4. Voor onderhoud aan de server maak je `%LOCALAPPDATA%\RemoteLive\stop` aan. Wacht tot de taak gestopt is, bouw bij Go-wijzigingen opnieuw en start de taak. Het serverlog staat in dezelfde map onder `private.log`.

## Testen

Voor een nieuwe speeltest maak je vanuit de betreffende projectroot met PowerShell `New-Item -ItemType File -Force Library/BobLive/idle` aan. Wacht tot de bijbehorende batchinstantie is afgesloten en open de spelroute opnieuw. Controleer `Library/BobLive/private.log` en `play.log` in het project. Gebruik de gewone Unity Editor hier niet voor.

Voer `python -m unittest -v test_pool` uit op Windows voor gelijktijdige startverzoeken, de limiet van vier, de RAM-drempel, de 24-uursgrens, hervatten en het vrijgeven van een plek. Deze tests gebruiken tijdelijke mappen.

Voer hier `go test -C tail ./...` uit voor routecontroles. Voor de mobiele browsertest moeten de gekozen games vrij zijn. Stel `REMOTELIVE_SMOKE=1` en `REMOTELIVE_TEST_PYTHON` in op het pad van Python met Playwright en lokaal geïnstalleerde Chrome. Voer `go test -C tail -count=1 -timeout 10m -v` uit. Deze test gebruikt een tijdelijke loopbackserver en bedient de geïsoleerde games. Met `REMOTELIVE_TEST_GAMES=wordfitt` test je alleen Wordfitt. Controleer Tailscale apart vanaf een telefoon.

## Nieuw spel of andere startscène

Zet in de root van een nieuw Unity-project naast `~UnityScripts` een bestand `RemoteLive.json` met `{}`. Neem dat bestand mee in Git. Kies in de gedeelde Build Settings een startscène. De taak zoekt elke drie seconden naar nieuwe aanmeldingen en voegt de menukaart, lokale poort en testkopie automatisch toe. Pas de gedeelde spellenlijst of HTML hiervoor niet aan.

De standaardroute bestaat uit kleine letters en cijfers uit de mapnaam. Voor een eigen unieke route of liggend scherm kun je bijvoorbeeld `{"route":"mijn-spel","landscape":true}` gebruiken. Gebruik voor nieuwe spellen het Input System met de touch-adapter. Een optioneel batchscript kan in een verborgen map `.RemoteLive` naast de scène staan. De bestaande projecten leggen hun instellingen in hun eigen `RemoteLive.json` vast. Voorbeeld voor Nauti Gills

```json
{"route":"nauti","landscape":true}
```

Alle velden zijn optioneel. Gebruik `project` als adapter voor een eigen invoerstream. De standaard is `touch`. De kopienaam eindigt op `LivePlayer` en is standaard de route gevolgd door `LivePlayer`. Vaste poorten (18769–19999) krijgen bij het starten voorrang. Laat standaardwaarden weg. Zonder `port` kiest RemoteLive de eerste vrije poort in de lijst. De toewijzing kan bij een volgende taakstart veranderen als er projecten bijkomen of verdwijnen. Een nieuw spel wordt automatisch opgepikt. Wijzigingen en verwijderingen gelden bij de volgende taakstart.

Voor alle spellen leest RemoteLive bij iedere nieuwe Unity-start de eerste ingeschakelde scène uit `ProjectSettings/EditorBuildSettings.asset`. Gebruik bij een gewijzigde startscène het idle-signaal van de vrije testkopie zoals hierboven. Een actief spel blijft doorlopen. De actuele lijst staat buiten Git in `%LOCALAPPDATA%\RemoteLive\catalog.json`. De taak genereert dit bestand zelf. Bewerk alleen de projectbestanden.

## Controle na wijzigingen

Controleer het menu, de spelstatus, terugnavigatie, alle geregistreerde spelroutes en de scheiding van de Unity-kopieën. Test bij hervatten de invoer en het doel van 60 FPS. Behoud de Tailscale-eigenaarscontrole. Houd lokale poorten en privésleutels buiten Git. Bedien de gewone editor niet. Commit of push alleen op verzoek.

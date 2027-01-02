# Android-testbuilds op verzoek

Gebruik voor dagelijks spelen RemoteLive. Opslaan, committen en pushen starten geen APK-build.
Voer vanuit de game eerst de controle uit. Laat alleen op verzoek `--dry-run` weg om een APK te bouwen.

~~~powershell
python -I ../~UnityScripts/.AutoAndroid/build.py --dry-run
~~~

Een APK-aanvraag bouwt de gepushte HEAD van main en publiceert de geverifieerde APK in de private GitHub Releases van het spel. De opdracht wacht en toont de directe downloadlink voor die versie. Log op je telefoon in op GitHub, download het bestand en stuur de APK in WhatsApp als document. De ontvanger heeft geen toegang tot de repository nodig. Dezelfde lokale APK blijft beschikbaar voor RemoteLive.

Gebruik voor een uitdrukkelijk lokale test `--local` bij de controle en de bouw. Dit zet alleen de lokale taak in de wachtrij. `--release` blijft werken als expliciete keuze voor de standaard. Party Bobs gebruikt dezelfde opdracht met een eigen taak en installatie. Zie Assets/+PartyBobs/.android/README.md in dat project.

## Installatie

Gebruik alleen vertrouwde code. Unity voert scripts uit als de aangemelde gebruiker. Controleer eerst de origin van FlorisP, de projectnotitie in Assets, Git LFS, de lokale koppelingen en plugins. Gebruik Python 3.12 in C:/Floris/Python/Python312, Unity Hub met de projectversie, Android Build Support inclusief OpenJDK en SDK Build Tools 36.0.0 en een bestaande lokale Android-debugkeystore. Installeer vanuit de game met PowerShell.

~~~powershell
& '../~UnityScripts/.AutoAndroid/Install.ps1' -Projects @($PWD.Path)
~~~

Controleer bij een oude installatie eerst .git/hooks/reference-transaction. Hernoem uitsluitend de oude Android-hook naar reference-transaction.disabled-android. De installatie bewaart de overige registraties. Herhaal voor alle betrokken games na wijzigingen aan lokale afhankelijkheden of de sleutel. Installeer bij een lege wachtrij. De installatie kopieert de worker en het Unity-script naar %LOCALAPPDATA%/UnityAutoAndroid. Een pull vervangt deze kopieën niet.

## Uitvoering

De Windows-taak Unity-AutoAndroid draait op aanvraag terwijl de gebruiker is aangemeld en verwerkt de wachtrij op volgorde. projects.json bevat de paden, package-ID’s en verwachte certificaatvingerafdrukken. De worker pakt Assets, Packages en ProjectSettings van de gekozen commit uit in Library/AutoAndroid. Hij gebruikt de lokale gedeelde scripts en waar nodig lokale plugins. My Little Roomies 2 heeft eigen scripts in Git. Wordfitt heeft geen koppeling.

ProjectSettings bevat de Live-ID. Install.ps1 registreert die exacte naam. De bouwkopie gebruikt kleine letters en voegt `.dev` toe. Zo wordt de Dev-ID van `com.TanoshiMobile.Wordfitt` altijd `com.tanoshimobile.wordfitt.dev`. Beide modi bouwen uitsluitend Dev en gebruiken dezelfde appnaam als Live. DevVariant.cs voorziet de standaardiconen en adaptieve voorgrond van een oranje DEV-label. De worker controleert de Dev-ID, appnaam en lokale ondertekening. Installeer bij wijzigingen ook de afzonderlijke taak van Party Bobs opnieuw.

Alle ingeschakelde scènes gaan mee. De bouwkopie gebruikt ARM64, IL2CPP Release, een oplopende versiecode en de lokale debugsleutel. De worker controleert certificaat, package-ID en versiecode vóór vervanging van Build/Android/<repo>.apk. Een eerdere APK blijft staan als de bouw mislukt.

Voor publicatie zijn Windows curl, Git Credential Manager en schrijfrechten voor Releases nodig. De worker controleert de private repository en main. Hij uploadt de APK naar een concept, vergelijkt de SHA-256 en publiceert de release. Daarna controleert hij de tag, de URL en de SHA-256 van de download. De directe link staat ook in het log en naast de opdracht als `.url.txt`. Bij een publicatiefout blijft de geverifieerde lokale APK beschikbaar. Controleer het log en eventuele concepten voordat je opnieuw bouwt.

Bekijk build.log in de installatiemap voor de commit en de uitkomst en Build/Android/Unity.log in de game voor Unity-fouten. Na een fout staat de opdracht als .failed in queue.

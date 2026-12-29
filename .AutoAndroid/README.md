# Automatische Android-testbuilds

De lokale Git-hook reageert op een geslaagde push naar origin/main vanuit de geïnstalleerde Windows-kopie. De Git-client moet hooks en reflogs voor remote branches ondersteunen. Een commit, fetch of push vanaf een andere computer start niets. Party Bobs heeft een eigen installatie.

De hook vergelijkt de oude en nieuwe commit van de hele push. Hij slaat pushes over met uitsluitend de projectnotitie, de bijbehorende .meta, AGENTS.md en README.md in de root of de geregistreerde Tools-handleidingen. Overige tekstbestanden tellen als speldata. Bij een onbekende basis of mislukte vergelijking gaat de build door.

## Installatie

Gebruik alleen vertrouwde code. Unity voert scripts uit als de aangemelde gebruiker. Controleer eerst de origin van FlorisP, de projectnotitie in Assets, Git LFS, de lokale koppelingen en plugins. Gebruik Python 3.12 in C:/Floris/Python/Python312, Unity Hub met de projectversie, Android Build Support inclusief OpenJDK en SDK Build Tools 36.0.0 en een bestaande lokale Android-debugkeystore. Installeer vanuit de game met PowerShell.

~~~powershell
& '../~UnityScripts/.AutoAndroid/Install.ps1' -Projects @($PWD.Path)
python.exe -I ../~UnityScripts/.AutoAndroid/test_hooks.py
~~~

De installatie bewaart de overige registraties. Herhaal voor alle betrokken games na wijzigingen aan de hook, notitiepaden, lokale afhankelijkheden of de sleutel. Installeer bij een lege wachtrij. De installatie kopieert de worker en het Unity-script naar %LOCALAPPDATA%/UnityAutoAndroid en de hook naar .git/hooks/reference-transaction. Een pull vervangt deze kopieën niet.

## Uitvoering

De Windows-taak Unity-AutoAndroid draait op aanvraag terwijl de gebruiker is aangemeld en verwerkt de wachtrij op volgorde. projects.json bevat de paden, package-ID’s en verwachte certificaatvingerafdrukken. De worker pakt Assets, Packages en ProjectSettings van de gepushte commit uit in Library/AutoAndroid. Hij gebruikt de lokale gedeelde scripts en waar nodig lokale plugins. My Little Roomies 2 heeft eigen scripts in Git. Wordfitt heeft geen koppeling.

Alle ingeschakelde scènes gaan mee. De bouwkopie gebruikt ARM64, IL2CPP Release, een oplopende versiecode en de lokale debugsleutel. De worker controleert certificaat, package-ID en versiecode vóór vervanging van Build/Android/<repo>.apk. Hij installeert en publiceert niets. Een eerdere APK blijft staan als de build mislukt.

Bekijk build.log in de installatiemap voor de commit en de uitkomst en Build/Android/Unity.log in de game voor Unity-fouten. Na een fout staat de opdracht als .failed in queue. Herstart alleen de gewenste versie door de extensie naar .job terug te zetten en Start-ScheduledTask Unity-AutoAndroid uit te voeren. Een oudere taak kan de huidige APK vervangen.

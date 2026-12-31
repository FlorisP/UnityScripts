# Android-testbuilds op verzoek

Gebruik voor dagelijks spelen RemoteLive. Opslaan, committen en pushen starten geen APK-build.
Voer vanuit de game eerst de controle uit. Laat alleen op verzoek `--dry-run` weg om een APK te bouwen.

~~~powershell
python -I ../~UnityScripts/.AutoAndroid/build.py --dry-run
~~~

De bouwtaak gebruikt HEAD. Commit wijzigingen alleen met toestemming. Een lokale test publiceert niets op GitHub. De privé-updater kan de geverifieerde APK aanbieden aan de telefoon. Party Bobs gebruikt hetzelfde commando met een eigen taak en installatie. Zie Assets/+PartyBobs/.android/README.md in dat project.

## Installatie

Gebruik alleen vertrouwde code. Unity voert scripts uit als de aangemelde gebruiker. Controleer eerst de origin van FlorisP, de projectnotitie in Assets, Git LFS, de lokale koppelingen en plugins. Gebruik Python 3.12 in C:/Floris/Python/Python312, Unity Hub met de projectversie, Android Build Support inclusief OpenJDK en SDK Build Tools 36.0.0 en een bestaande lokale Android-debugkeystore. Installeer vanuit de game met PowerShell.

~~~powershell
& '../~UnityScripts/.AutoAndroid/Install.ps1' -Projects @($PWD.Path)
~~~

Controleer bij een oude installatie eerst .git/hooks/reference-transaction. Hernoem uitsluitend de oude Android-hook naar reference-transaction.disabled-android. De installatie bewaart de overige registraties. Herhaal voor alle betrokken games na wijzigingen aan lokale afhankelijkheden of de sleutel. Installeer bij een lege wachtrij. De installatie kopieert de worker en het Unity-script naar %LOCALAPPDATA%/UnityAutoAndroid. Een pull vervangt deze kopieën niet.

## Uitvoering

De Windows-taak Unity-AutoAndroid draait op aanvraag terwijl de gebruiker is aangemeld en verwerkt de wachtrij op volgorde. projects.json bevat de paden, package-ID’s en verwachte certificaatvingerafdrukken. De worker pakt Assets, Packages en ProjectSettings van de gekozen commit uit in Library/AutoAndroid. Hij gebruikt de lokale gedeelde scripts en waar nodig lokale plugins. My Little Roomies 2 heeft eigen scripts in Git. Wordfitt heeft geen koppeling.

Alle ingeschakelde scènes gaan mee. De bouwkopie gebruikt ARM64, IL2CPP Release, een oplopende versiecode en de lokale debugsleutel. De worker controleert certificaat, package-ID en versiecode vóór vervanging van Build/Android/<repo>.apk. Hij installeert en publiceert niets. Een eerdere APK blijft staan als de build mislukt.

Bekijk build.log in de installatiemap voor de commit en de uitkomst en Build/Android/Unity.log in de game voor Unity-fouten. Na een fout staat de opdracht als .failed in queue.

# UnityScripts

Haal deze repository op in `C:/Floris/Unity/~UnityScripts`. Maak vanuit de projectroot de koppeling uit de README.md van het spel aan. Voor Spinblades gebruik je bijvoorbeeld PowerShell.

```powershell
New-Item -ItemType Junction -Path "Assets/+Spinblades/Scripts/+UnityScripts" -Target "C:/Floris/Unity/~UnityScripts"
```

Controleer eerst of het pad al bestaat. Behoud lokale kopieën zoals die van My Little Roomies 2. Bewaar de .meta-bestanden van de gedeelde scripts in deze repository. De GUID’s verbinden de scripts met scènes en prefabs in de games.

## Mobiele speeltests

[RemoteLive](https://github.com/FlorisP/RemoteLive) deelt één Tailscale-server tussen de Unity-projecten. Kloon die repository als `C:/Floris/Unity/~RemoteLive` naast de spellen. [Download de Android-app](https://github.com/FlorisP/RemoteLive/releases/latest/download/RemoteLive.apk).

## Lokale Android-testbuilds

[AutoAndroid](.AutoAndroid/README.md) bouwt op aanvraag een APK, publiceert die in de private GitHub Releases van het spel en geeft de downloadlink. Kies `--local` voor alleen een lokale test.

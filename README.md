# UnityScripts

Haal deze repository op in `C:/Floris/Unity/~UnityScripts`. Maak vanuit de projectroot de koppeling uit de AGENTS.md van het spel aan. Voor Spinblades gebruik je bijvoorbeeld PowerShell.

```powershell
New-Item -ItemType Junction -Path "Assets/+Spinblades/Scripts/+UnityScripts" -Target "C:/Floris/Unity/~UnityScripts"
```

Controleer eerst of het pad al bestaat. Behoud lokale kopieën zoals die van My Little Roomies 2. Bewaar de .meta-bestanden van de gedeelde scripts in deze repository. De GUID’s verbinden de scripts met scènes en prefabs in de games.

## Mobiele speeltests

[RemoteLive](.RemoteLive/README.md) deelt één Tailscale-server tussen de Unity-projecten.

## Lokale Android-testbuilds

[AutoAndroid](.AutoAndroid/README.md) bouwt na een lokale push naar main een APK voor de aangesloten games.

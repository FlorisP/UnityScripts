# RemoteLive voor Android

[Download RemoteLive.apk](https://github.com/FlorisP/UnityScripts/releases/latest/download/RemoteLive.apk)

De Flutter-app opent het menu en de speler van je eigen [RemoteLive-server](../README.md) in Android WebView. Het spel draait op de pc. De app bevat geen spellen, pc-adres of toegangssleutel.

1. Zet Tailscale aan op de telefoon met hetzelfde persoonlijke account als de RemoteLive-server. Laat de pc aan en de Windows-taak RemoteLive draaien.
2. Open RemoteLive. De app zoekt via MagicDNS naar `remote-live` en controleert het antwoord van `/route`. Daarvoor moet Android een VPN met Tailscale-adres melden. De app slaat het eigen telefoonadres over. Als de naam niet werkt probeert hij het opgeslagen adres. Vul zo nodig het menuadres uit `%LOCALAPPDATA%\PartyBobs\BobLive\address.txt` op de pc in. De naam en het antwoord zijn geen cryptografisch identiteitsbewijs. Gebruik alleen je eigen server. De app accepteert het HTTP-adres binnen het Tailscale-bereik 100.64.0.0/10 of de HTTPS-naam onder ts.net. HTTP vertrouwt op de versleutelde Tailscale-verbinding. De server controleert de eigenaar.
3. Kies een spel. De app volgt de afmetingen van de stream, houdt het scherm aan en verbergt de systeembalken tijdens het spelen. Met Android Terug of Games keer je terug. Onder het menu kun je de verbinding wijzigen. Bij een onderbroken stream probeert de speler opnieuw te verbinden.

## Ontwikkeling

Werk vanuit `.RemoteLive/App` in FlorisP/UnityScripts. Gebruik Flutter 3.38.9 stable, JDK 21, Android SDK 36, Build Tools 35.0.0 en NDK 28.2.13676358. De app vereist Android 7.0 of hoger en een actuele Android System WebView.

~~~sh
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub
BUILD_NUMBER=1 bash tool/build.sh
~~~

De lokale build is unsigned. Gebruik voor lokale ontwikkeling `flutter run` op een testtoestel. Test ook een onbereikbaar adres, starten met een opgeslagen adres, portret en landschap, geluid, aanrakingen, de terugknop en hervatten na een verborgen app.

## Automatische APK

[RemoteLive Android](https://github.com/FlorisP/UnityScripts/actions/workflows/remotelive-android.yml) draait voor wijzigingen aan deze app of de workflow, en handmatig. PR’s analyseren, testen en bouwen zonder signing. Op main tekent tool/package.sh de APK met alias remotelive uit REMOTELIVE_KEYSTORE_BASE64 (PKCS12) en REMOTELIVE_KEYSTORE_PASSWORD. De verwachte certificaatvingerafdruk staat vast in de workflow. Houd de sleutel en het wachtwoord buiten Git.

Alleen de releasejob publiceert de gecontroleerde APK van de actuele main in de openbare repository. App-ID `nl.florisp.remotelive`, versiecode 1 plus het workflowvolgnummer. Houd de teller bij een workflowmigratie hoger dan alle eerdere versies. Server- en spelwijzigingen vereisen geen nieuwe APK.

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'endpoint.dart';
import 'discovery.dart';
import 'remote.dart';

const mint = Color(0xff70f6cc);
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = SharedPreferencesAsync();
  final saved = endpoint(await prefs.getString('server') ?? '');
  runApp(
    MaterialApp(
      title: 'RemoteLive',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xff0c1022),
        colorScheme: ColorScheme.fromSeed(
          seedColor: mint,
          brightness: Brightness.dark,
        ).copyWith(primary: mint),
      ),
      home: Home(saved, prefs.setString),
    ),
  );
}

class Home extends StatefulWidget {
  const Home(this.saved, this.save, {super.key, this.find = discover});
  final Finder find;
  final Uri? saved;
  final Future<void> Function(String, String) save;
  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  Uri? server;
  @override
  void initState() {
    super.initState();
    submit(automatic: true);
  }

  late final address = TextEditingController(text: widget.saved?.origin);
  String? error;
  bool busy = false;
  @override
  void dispose() {
    address.dispose();
    super.dispose();
  }

  Future<void> submit({bool automatic = false}) async {
    if (busy) return;
    final uri = endpoint(address.text);
    if (!automatic && uri == null) {
      setState(
        () =>
            error = 'Gebruik het Tailscale-IP of een https://...ts.net-adres.',
      );
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final found = await widget.find(uri, automatic);
      if (!mounted) return;
      if (found == null) {
        setState(
          () => error =
              'RemoteLive niet gevonden. Controleer Tailscale en je pc.',
        );
        return;
      }
      try {
        await widget.save('server', found.origin);
      } catch (_) {
        if (mounted) {
          setState(() => error = 'Opslaan mislukt. Probeer opnieuw.');
        }
        return;
      }
      if (mounted) {
        setState(() {
          address.text = found.origin;
          server = found;
        });
      }
    } on NoVpn {
      if (mounted) {
        setState(() => error = 'Zet Tailscale aan en tik op Opnieuw zoeken.');
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => error = 'Verbinding mislukt. Controleer Tailscale en je pc.',
        );
      }
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (server != null) {
      return Remote(server!, () => setState(() => server = null));
    }
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(26),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 430),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Row(
                    children: [
                      Icon(Icons.sports_esports_rounded, size: 40, color: mint),
                      SizedBox(width: 10),
                      Text.rich(
                        TextSpan(
                          text: 'Remote',
                          children: [
                            TextSpan(
                              text: 'Live',
                              style: TextStyle(color: mint),
                            ),
                          ],
                        ),
                        style: TextStyle(
                          fontSize: 26,
                          fontWeight: FontWeight.w900,
                          letterSpacing: -1,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 44),
                  const Text(
                    'Verbind met je pc',
                    style: TextStyle(
                      fontSize: 30,
                      fontWeight: FontWeight.bold,
                      letterSpacing: -1,
                    ),
                  ),
                  const SizedBox(height: 10),
                  const Text(
                    'RemoteLive zoekt je pc via Tailscale. Je kunt ook zelf het adres van de server invullen.',
                    style: TextStyle(
                      color: Color(0xffbcc5df),
                      height: 1.55,
                      fontSize: 16,
                    ),
                  ),
                  const SizedBox(height: 28),
                  if (busy)
                    const LinearProgressIndicator()
                  else
                    OutlinedButton.icon(
                      onPressed: () => submit(automatic: true),
                      icon: const Icon(Icons.search),
                      label: const Text('Opnieuw zoeken'),
                    ),
                  const SizedBox(height: 18),
                  TextField(
                    enabled: !busy,
                    controller: address,
                    autocorrect: false,
                    enableSuggestions: false,
                    keyboardType: TextInputType.url,
                    onSubmitted: (_) => submit(),
                    textInputAction: TextInputAction.go,
                    decoration: InputDecoration(
                      labelText: 'RemoteLive-adres',
                      hintText: '100.x.x.x',
                      errorText: error,
                      errorMaxLines: 2,
                      prefixIcon: const Icon(Icons.computer_rounded),
                      filled: true,
                      fillColor: const Color(0xff171f3b),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                    ),
                  ),
                  const SizedBox(height: 18),
                  FilledButton.icon(
                    onPressed: busy ? null : submit,
                    icon: const Icon(Icons.play_arrow_rounded),
                    label: const Text(
                      'Open mijn games',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size(0, 56),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'endpoint.dart';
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
  const Home(this.saved, this.save, {super.key});
  final Uri? saved;
  final Future<void> Function(String, String) save;
  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  late Uri? server = widget.saved;
  late final address = TextEditingController(text: server?.origin);
  String? error;
  bool busy = false;
  @override
  void dispose() {
    address.dispose();
    super.dispose();
  }

  Future<void> submit() async {
    if (busy) return;
    final uri = endpoint(address.text);
    if (uri == null) {
      setState(
        () => error = 'Gebruik het Tailscale-IP of een https://…ts.net-adres.',
      );
      return;
    }
    setState(() => busy = true);
    try {
      await widget.save('server', uri.origin);
      if (mounted) {
        setState(() {
          server = uri;
          error = null;
        });
      }
    } catch (_) {
      if (mounted) setState(() => error = 'Opslaan mislukt. Probeer opnieuw.');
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
                    'Zet Tailscale aan op je telefoon en vul het adres van je RemoteLive-menu in. De app onthoudt het op dit toestel.',
                    style: TextStyle(
                      color: Color(0xffbcc5df),
                      height: 1.55,
                      fontSize: 16,
                    ),
                  ),
                  const SizedBox(height: 28),
                  TextField(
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

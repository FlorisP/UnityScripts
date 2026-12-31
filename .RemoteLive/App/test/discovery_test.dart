import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:remotelive/discovery.dart';
import 'package:remotelive/endpoint.dart';
import 'package:remotelive/main.dart';

void main() {
  final phone = endpoint('100.64.0.10')!;
  final pc = endpoint('100.64.0.11')!;
  test('Skip local phone and non-tailnet addresses, even if saved', () async {
    final seen = <Uri>[];
    final found = await chooseServer(
      {phone.host},
      'demo.ts.net',
      phone,
      true,
      (host) async {
        if (host == 'remote-live') return ['192.168.0.1', phone.host];
        expect(host, 'remote-live.demo.ts.net');
        return [pc.host];
      },
      (uri) async {
        seen.add(uri);
        return true;
      },
    );
    expect(found, pc);
    expect(seen, [pc]);
  });
  test('Fallback after failed DNS and reject an unverified server', () async {
    expect(
      await chooseServer(
        {phone.host},
        '',
        pc,
        true,
        (host) async => throw Exception(),
        (u) async => u == pc,
      ),
      pc,
    );
    expect(
      await chooseServer(
        {phone.host},
        '',
        pc,
        false,
        (host) async => fail('Manual lookup'),
        (u) async => false,
      ),
      isNull,
    );
  });
  testWidgets('No VPN leaves the user on the connection screen', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Home(
          phone,
          (k, v) async => fail('No save'),
          find: (uri, automatic) async {
            expect(automatic, isTrue);
            throw NoVpn();
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('Zet Tailscale aan'), findsOneWidget);
    expect(find.text('Opnieuw zoeken'), findsOneWidget);
  });
}

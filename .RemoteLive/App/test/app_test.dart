import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:remotelive/main.dart';
import 'package:remotelive/endpoint.dart';

void main() {
  test('Only a private Tailscale origin and game paths', () {
    final base = endpoint(' 100.64.1.2 ')!;
    expect(base.toString(), 'http://100.64.1.2/');
    expect(endpoint('http://100.127.255.255/'), isNotNull);
    expect(endpoint('https://bob-live.example.ts.net/'), isNotNull);
    for (final bad in [
      '100.63.1.2',
      '100.128.1.2',
      '100.64.256.2',
      '100.064.1.2',
      'http://localhost',
      'https://x.y.ts.net.evil',
      '100.64.1.2/#key',
      '100.64.1.2:8080',
      'http://user@100.64.1.2',
    ]) {
      expect(endpoint(bad), isNull, reason: bad);
    }
    expect(allowed(base, 'http://100.64.1.2/sandbox'), isTrue);
    for (final bad in [
      'javascript:alert(1)',
      'http://100.64.1.3/',
      'http://100.64.1.2:81/',
      'http://100.64.1.2/party/live',
      'http://100.64.1.2/#key',
    ]) {
      expect(allowed(base, bad), isFalse);
    }
  });
  testWidgets('Validate before saving and remember only the origin', (
    tester,
  ) async {
    final saved = <String>[];
    await tester.pumpWidget(
      MaterialApp(
        home: Home(null, (k, v) async {
          saved.add(v);
          throw Exception();
        }, find: (uri, automatic) async => uri),
      ),
    );
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'example.com');
    await tester.tap(find.text('Open mijn games'));
    await tester.pump();
    expect(saved, isEmpty);
    await tester.enterText(find.byType(TextField), '100.64.25.4');
    await tester.tap(find.text('Open mijn games'));
    await tester.pump();
    expect(saved, ['http://100.64.25.4']);
    expect(find.textContaining('Opslaan mislukt'), findsOneWidget);
  });
}

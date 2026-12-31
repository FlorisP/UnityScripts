import 'dart:convert';
import 'dart:io';
import 'package:flutter/services.dart';
import 'endpoint.dart';

typedef Finder = Future<Uri?> Function(Uri? saved, bool automatic);

class NoVpn implements Exception {}

Future<Uri?> discover(Uri? saved, bool automatic) async {
  final info = await const MethodChannel(
    'remotelive/screen',
  ).invokeMapMethod<String, dynamic>('vpn');
  if (info == null) throw NoVpn();
  final local = (info['local'] as List).whereType<String>().toSet();
  if (!local.any((ip) => endpoint(ip) != null)) throw NoVpn();
  return chooseServer(
    local,
    info['domains'] as String,
    saved,
    automatic,
    (name) async => (await InternetAddress.lookup(
      name,
      type: InternetAddressType.IPv4,
    ).timeout(const Duration(seconds: 3))).map((ip) => ip.address).toList(),
    probe,
  );
}

Future<Uri?> chooseServer(
  Set<String> local,
  String domains,
  Uri? saved,
  bool automatic,
  Future<List<String>> Function(String) resolve,
  Future<bool> Function(Uri) check,
) async {
  final candidates = <Uri>{};
  if (automatic) {
    final names = {
      'remote-live',
      for (final domain in domains.split(RegExp(r'[, ]+')))
        if (RegExp(r'^[a-zA-Z0-9-]+\.ts\.net\.?$').hasMatch(domain))
          'remote-live.$domain',
    };
    for (final name in names) {
      try {
        for (final ip in await resolve(name)) {
          final uri = endpoint(ip);
          if (uri != null &&
              uri.scheme == 'http' &&
              !local.contains(uri.host)) {
            candidates.add(uri);
          }
        }
      } catch (_) {
        continue;
      }
      if (candidates.isNotEmpty) break;
    }
  }
  if (saved != null && !local.contains(saved.host)) candidates.add(saved);
  for (final uri in candidates) {
    if (await check(uri)) return uri;
  }
  return null;
}

Future<bool> probe(Uri base) async {
  final client = HttpClient()..findProxy = (_) => 'DIRECT';
  Future<bool> verify() async {
    final request = await client.getUrl(base.resolve('/route'));
    request.followRedirects = false;
    final response = await request.close();
    if (response.statusCode != 200) return false;
    final body = await response.expand((chunk) => chunk).take(64).toList();
    return const {
      'Tailscale',
      'Tailscale direct',
      'Tailscale peer relay',
      'Tailscale DERP',
    }.contains(utf8.decode(body));
  }

  try {
    return await verify().timeout(const Duration(seconds: 4));
  } catch (_) {
    return false;
  } finally {
    client.close(force: true);
  }
}

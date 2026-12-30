Uri? endpoint(String input) {
  final text = input.trim().toLowerCase();
  final ip = RegExp(
    r'^(?:http://)?(100\.\d{1,3}\.\d{1,3}\.\d{1,3})/?$',
  ).firstMatch(text);
  if (ip != null) {
    final parts = ip[1]!.split('.');
    if (parts.any((s) => int.parse(s).toString() != s || int.parse(s) > 255)) {
      return null;
    }
    final block = int.parse(parts[1]);
    if (block >= 64 && block <= 127) return Uri.http(ip[1]!, '/');
  }
  if (RegExp(
    r'^https://[a-z0-9][a-z0-9-]*\.[a-z0-9][a-z0-9-]*\.ts\.net/?$',
  ).hasMatch(text)) {
    return Uri.parse(text).replace(path: '/');
  }
  return null;
}

bool allowed(Uri base, String url) {
  final uri = Uri.tryParse(url);
  return uri != null &&
      uri.scheme == base.scheme &&
      uri.host == base.host &&
      uri.port == base.port &&
      uri.userInfo.isEmpty &&
      !uri.hasQuery &&
      !uri.hasFragment &&
      RegExp(r'^/[a-z0-9_-]*$').hasMatch(uri.path);
}

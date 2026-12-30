import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';
import 'endpoint.dart';

class Remote extends StatefulWidget {
  const Remote(this.base, this.edit, {super.key});
  final Uri base;
  final VoidCallback edit;
  @override
  State<Remote> createState() => _RemoteState();
}

class _RemoteState extends State<Remote> {
  static const screen = MethodChannel('remotelive/screen');
  final web = WebViewController();
  bool game = false, offline = false, loading = true;
  Timer? timeout;

  @override
  void initState() {
    super.initState();
    init();
  }

  Future<void> init() async {
    await web.setBackgroundColor(const Color(0xff0c1022));
    await web.setJavaScriptMode(JavaScriptMode.unrestricted);
    await (web.platform as AndroidWebViewController)
        .setMediaPlaybackRequiresUserGesture(false);
    await web.addJavaScriptChannel(
      'ScreenShape',
      onMessageReceived: (message) {
        if (mounted && game && !offline) {
          SystemChrome.setPreferredOrientations(
            message.message == 'wide'
                ? [
                    DeviceOrientation.landscapeLeft,
                    DeviceOrientation.landscapeRight,
                  ]
                : [DeviceOrientation.portraitUp],
          );
        }
      },
    );
    await web.setNavigationDelegate(
      NavigationDelegate(
        onNavigationRequest: (r) => r.isMainFrame && allowed(widget.base, r.url)
            ? NavigationDecision.navigate
            : NavigationDecision.prevent,
        onPageStarted: (url) {
          if (!mounted || !allowed(widget.base, url)) return;
          final playing = Uri.parse(url).path != '/';
          setState(() {
            game = playing;
            loading = true;
          });
          watch();
          display(playing);
        },
        onWebResourceError: (e) {
          if (e.isForMainFrame == true) fail();
        },
        onHttpError: (e) {
          if (!{'/route', '/status'}.contains(e.request?.uri.path)) fail();
        },
        onPageFinished: (url) async {
          if (!mounted || offline || !allowed(widget.base, url)) return;
          timeout?.cancel();
          setState(() => loading = false);
          // Use the actual stream dimensions, including future games.
          if (game) {
            await web.runJavaScript("""
 (() => {
 document.querySelector('#expand')?.style.setProperty('display','none','important');
 const canvas=document.querySelector('canvas'),video=document.querySelector('video');
 if(!canvas)return;
 let last='';
 function update(){
 const frame=video && !video.hidden && video.videoWidth ? video : canvas;
 const w=frame.videoWidth||frame.width,h=frame.videoHeight||frame.height;
 if(!w||!h||frame.hidden)return;
 const shape=w>h?'wide':'tall';
 if(shape!==last){last=shape;ScreenShape.postMessage(shape);}
 }
 new MutationObserver(update).observe(canvas,{attributes:true,attributeFilter:['width','height','hidden']});
 video?.addEventListener('resize',update);
 update();
 })();
 """);
          }
        },
      ),
    );
    if (mounted) menu();
  }

  void display(bool playing) {
    screen.invokeMethod<void>('awake', playing);
    SystemChrome.setEnabledSystemUIMode(
      playing ? SystemUiMode.immersiveSticky : SystemUiMode.edgeToEdge,
    );
    if (!playing) SystemChrome.setPreferredOrientations([]);
  }

  void watch() {
    timeout?.cancel();
    timeout = Timer(const Duration(seconds: 15), fail);
  }

  void fail() {
    if (!mounted || offline) return;
    timeout?.cancel();
    display(false);
    setState(() {
      offline = true;
      loading = false;
    });
  }

  void menu() {
    display(false);
    setState(() {
      offline = false;
      loading = true;
      game = false;
    });
    watch();
    web.loadRequest(widget.base);
  }

  @override
  void dispose() {
    timeout?.cancel();
    display(false);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !game,
    onPopInvokedWithResult: (popped, result) {
      if (!popped && game) menu();
    },
    child: Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: Stack(
                fit: StackFit.expand,
                children: [
                  WebViewWidget(controller: web),
                  if (loading)
                    const ColoredBox(
                      color: Color(0xff0c1022),
                      child: Center(child: CircularProgressIndicator()),
                    ),
                  if (offline)
                    ColoredBox(
                      color: const Color(0xff0c1022),
                      child: Center(
                        child: SingleChildScrollView(
                          padding: const EdgeInsets.all(28),
                          child: Column(
                            children: [
                              const Icon(
                                Icons.wifi_off_rounded,
                                size: 46,
                                color: Color(0xff70f6cc),
                              ),
                              const SizedBox(height: 18),
                              const Text(
                                'Geen verbinding',
                                style: TextStyle(
                                  fontSize: 26,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                              const SizedBox(height: 12),
                              const Text(
                                'Staat je pc aan en draait RemoteLive? Controleer ook Tailscale en het adres.',
                                textAlign: TextAlign.center,
                              ),
                              const SizedBox(height: 22),
                              FilledButton(
                                onPressed: menu,
                                child: const Text('Opnieuw verbinden'),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            ),
            if (!game || offline)
              TextButton.icon(
                onPressed: widget.edit,
                icon: const Icon(Icons.tune, size: 18),
                label: const Text('Verbinding wijzigen'),
              ),
          ],
        ),
      ),
    ),
  );
}

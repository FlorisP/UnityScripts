package nl.florisp.remotelive

import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(engine: FlutterEngine) {
        super.configureFlutterEngine(engine)
        MethodChannel(engine.dartExecutor.binaryMessenger, "remotelive/screen")
            .setMethodCallHandler { call, result ->
                if (call.method == "vpn") {
                    val cm = getSystemService(ConnectivityManager::class.java)
                    val network = cm.activeNetwork
                    val vpn = cm.getNetworkCapabilities(network)
                        ?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true
                    val links = cm.getLinkProperties(network)
                    result.success(if (vpn && links != null) {
                        mapOf("local" to links.linkAddresses.map { it.address.hostAddress },
                            "domains" to links.domains.orEmpty())
                    } else null)
                } else if (call.method != "awake") {
                    result.notImplemented()
                } else {
                    if (call.arguments == true) window.addFlags(FLAG_KEEP_SCREEN_ON)
                    else window.clearFlags(FLAG_KEEP_SCREEN_ON)
                    result.success(null)
                }
            }
    }
}

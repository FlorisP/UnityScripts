using UnityEngine;
#if UNITY_IOS && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

public class HapticsSystem : MonoBehaviour
{
    public bool hapticsEnabled = true;

    static HapticsSystem _instance;
    public static HapticsSystem Instance => _instance = _instance != null ? _instance : FindFirstObjectByType<HapticsSystem>();

    public static bool HapticsEnabled_
    {
        get => Instance.hapticsEnabled;
        set
        {
            var instance = Instance;
            instance.hapticsEnabled = value;
            if (!value)
                instance.StopContinuous();
        }
    }

    public static void PlayTick_() => Instance.Transient(0.02f);
    public static void PlayUI_() => Instance.Transient(0.05f);
    public static void PlaySoft_() => Instance.Transient(0.30f);
    public static void PlayLight_() => Instance.Transient(0.40f);
    public static void PlayMedium_() => Instance.Transient(0.55f);
    public static void PlayRigid_() => Instance.Transient(0.70f);
    public static void PlayHeavy_() => Instance.Transient(0.85f);

    public static void StartContinuous_(float intensity, float duration = 2f) =>
        Instance.StartContinuous(intensity, duration);

    public static void StopContinuous_() => Instance.StopContinuous();

    double continuousUntil;

    void Transient(float intensity)
    {
        if (!hapticsEnabled || !isActiveAndEnabled)
            return;

#if UNITY_IOS && !UNITY_EDITOR
        UnityScriptsHapticPulse(intensity);
#elif UNITY_ANDROID && !UNITY_EDITOR
        // Android has one vibration channel. Keep the current continuous effect.
        if (Time.realtimeSinceStartupAsDouble >= continuousUntil)
            Vibrate(Mathf.RoundToInt(Mathf.Lerp(10f, 35f, intensity)), intensity);
#endif
    }

    void StartContinuous(float intensity, float duration)
    {
        if (!hapticsEnabled || !isActiveAndEnabled)
            return;

        if (float.IsNaN(intensity) || float.IsNaN(duration) || float.IsInfinity(duration))
            return;

        intensity = Mathf.Clamp01(intensity);
        if (intensity <= 0f || duration <= 0f)
        {
            StopContinuous();
            return;
        }

        double now = Time.realtimeSinceStartupAsDouble;
        bool updating = now < continuousUntil;
#if UNITY_IOS && !UNITY_EDITOR
        if (updating && UnityScriptsHapticUpdate(intensity) != 0)
            return;

        // Core Haptics continuous events are limited to 30 seconds.
        duration = Mathf.Min(duration, 30f);
        continuousUntil = UnityScriptsHapticStart(intensity, duration) != 0 ? now + duration : 0;
#elif UNITY_ANDROID && !UNITY_EDITOR
        double remaining = updating ? continuousUntil - now : duration;
        long milliseconds = System.Math.Max(1L, (long)(System.Math.Min(remaining, int.MaxValue / 1000d) * 1000d));
        continuousUntil = Vibrate(milliseconds, intensity) ? now + milliseconds / 1000d : 0;
#endif
    }

    void StopContinuous()
    {
        if (continuousUntil == 0)
            return;

#if UNITY_IOS && !UNITY_EDITOR
        UnityScriptsHapticStop();
#elif UNITY_ANDROID && !UNITY_EDITOR
        if (Time.realtimeSinceStartupAsDouble < continuousUntil)
            vibrator?.Call("cancel");
#endif
        continuousUntil = 0;
    }

    void OnApplicationPause(bool pause)
    {
        if (pause)
            StopContinuous();
    }

    void OnDisable()
    {
        StopContinuous();
#if UNITY_ANDROID && !UNITY_EDITOR
        vibrator?.Dispose();
        vibrator = null;
#endif
    }

#if UNITY_IOS && !UNITY_EDITOR
    [DllImport("__Internal")] static extern void UnityScriptsHapticPulse(float intensity);
    [DllImport("__Internal")] static extern int UnityScriptsHapticStart(float intensity, float duration);
    [DllImport("__Internal")] static extern int UnityScriptsHapticUpdate(float intensity);
    [DllImport("__Internal")] static extern void UnityScriptsHapticStop();
#elif UNITY_ANDROID && !UNITY_EDITOR
    AndroidJavaObject vibrator;
    int sdkVersion;

    bool Vibrate(long milliseconds, float intensity)
    {
        if (vibrator == null)
        {
            using var version = new AndroidJavaClass("android.os.Build$VERSION");
            sdkVersion = version.GetStatic<int>("SDK_INT");
            using var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer");
            using var activity = player.GetStatic<AndroidJavaObject>("currentActivity");
            if (activity == null)
                return false;

            vibrator = activity.Call<AndroidJavaObject>("getSystemService", "vibrator");
        }

        if (vibrator == null || !vibrator.Call<bool>("hasVibrator"))
            return false;

        if (sdkVersion < 26)
        {
            vibrator.Call("vibrate", milliseconds);
            return true;
        }

        using var effects = new AndroidJavaClass("android.os.VibrationEffect");
        int amplitude = Mathf.Clamp(Mathf.RoundToInt(intensity * 255f), 1, 255);
        using var effect = effects.CallStatic<AndroidJavaObject>("createOneShot", milliseconds, amplitude);
        vibrator.Call("vibrate", effect);
        return true;
    }
#endif
}
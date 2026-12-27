using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading.Tasks;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

// Editor only. The local bridge exists only during a user-started playtest session.
[InitializeOnLoad]
static partial class TouchStream
{
    const string Session = "Library/BobLive/session.txt";

    static TcpClient client;
    static NetworkStream stream;
    static Touchscreen screen;
    static readonly bool Landscape = Array.IndexOf(Environment.GetCommandLineArgs(), "-remoteLandscape") >= 0;
    static readonly int width = Landscape ? 960 : 544, height = Landscape ? 544 : 960;
    static Camera source;
    static UnityEngine.SceneManagement.Scene currentScene;
    static double refreshAt;
    static bool streaming, verifyTouch;
    static int generation;
    static RenderTexture full, scaled;
    static Task sending;
    static bool reading, wasBackground;
    static double retryAt;
    static readonly byte[] packet = new byte[6];
    static byte[] pixels;
    static readonly Vector2?[] touches = new Vector2?[11];

    static TouchStream()
    {
        EditorApplication.update += Connect;
        EditorApplication.playModeStateChanged += state =>
        {
            if (state == PlayModeStateChange.ExitingPlayMode) Disconnect();
        };
        AssemblyReloadEvents.beforeAssemblyReload += Disconnect;
    }

    static void Connect()
    {
        if (!Application.isPlaying || !EditorApplication.isPlayingOrWillChangePlaymode ||
            client != null || EditorApplication.timeSinceStartup < retryAt) return;
        retryAt = EditorApplication.timeSinceStartup + 2;
        if (!File.Exists(Session)) return;
        try
        {
            var info = File.ReadAllLines(Session);
            if (info.Length != 2 || !int.TryParse(info[0], out int port)) return;
            client = new TcpClient { NoDelay = true };
            client.Connect(IPAddress.Loopback, port);
            stream = client.GetStream();
            var key = System.Text.Encoding.ASCII.GetBytes(info[1]);
            stream.Write(key, 0, key.Length);
            ShaderUtil.allowAsyncCompilation = false;
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            InputSystem.settings.updateMode = InputSettings.UpdateMode.ProcessEventsInDynamicUpdate;
            screen = InputSystem.AddDevice<Touchscreen>("RemoteLive");
            InputSystem.onBeforeUpdate += Receive;
            InputSystem.onAfterUpdate += VerifyTouch;
        }
        catch (Exception) { Disconnect(); }
    }

    static void Receive()
    {
        if (InputState.currentUpdateType != InputUpdateType.Dynamic) return;
        try
        {
            if (client.Client.Poll(0, SelectMode.SelectRead) && client.Available == 0)
            {
                Disconnect();
                return;
            }
            while (client.Available >= packet.Length)
            {
                for (int i = 0; i < packet.Length;)
                {
                    int count = stream.Read(packet, i, packet.Length - i);
                    if (count == 0) throw new EndOfStreamException();
                    i += count;
                }
                int phase = packet[0], id = packet[1];
                if (phase == 0) End();
                else if (phase == 5 && !streaming)
                {
                    wasBackground = Application.runInBackground;
                    Application.runInBackground = true;
                    InputBasics.StreamSize = new Vector2Int(width, height);
                    streaming = true;
                    Debug.Log("RemoteLive touch stream starting");
                    Capture(++generation);
                }
                else if (streaming && id > 0 && id < touches.Length && phase >= 1 && phase <= 4)
                {
                    var pos = new Vector2(BitConverter.ToUInt16(packet, 2) / 65535f * (width - 1),
                        BitConverter.ToUInt16(packet, 4) / 65535f * (height - 1));
                    if (phase == 1) verifyTouch = true;
                    Touch(id, pos, phase == 1 ? TouchPhase.Began : phase == 2 ? TouchPhase.Moved :
                        phase == 3 ? TouchPhase.Ended : TouchPhase.Canceled);
                    // A fast tap can arrive in one packet burst. Deliver release on the next frame.
                    if (phase == 1) break;
                }
            }
        }
        catch (Exception e) { Debug.LogException(e); Disconnect(); }
    }

    static void VerifyTouch()
    {
        if (verifyTouch && screen.primaryTouch.press.isPressed)
        {
            Debug.Log("RemoteLive touch down in Input System");
            verifyTouch = false;
        }
    }

    static void Touch(int id, Vector2 pos, TouchPhase phase)
    {
        InputSystem.QueueStateEvent(screen, new TouchState { touchId = id, phase = phase, position = pos });
        touches[id] = phase == TouchPhase.Began || phase == TouchPhase.Moved ? pos : null;
    }

    // A project can refit gameplay bounds computed before the batch camera was sized.
    static partial void FitScene(Camera camera);
    static partial void PrepareOverlay(Canvas canvas);

    static async void Capture(int owner)
    {
        double next = 0;
        try
        {
            while (owner == generation)
            {
                await Awaitable.NextFrameAsync();
                if (owner != generation) return;
                if (sending?.IsFaulted == true) { Disconnect(); return; }
                if (reading || sending?.IsCompleted == false || Time.realtimeSinceStartupAsDouble < next) continue;
                next = Time.realtimeSinceStartupAsDouble + 1.0 / 65;

                var camera = Camera.main;
                if (!camera)
                    foreach (var candidate in Camera.allCameras)
                        if (!candidate.targetTexture || candidate == source) { camera = candidate; break; }
                if (!camera) continue;
                if (full == null)
                {
                    full = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32);
                    scaled = new RenderTexture(width, height, 0, RenderTextureFormat.ARGB32);
                    pixels = new byte[8 + width * height * 4];
                    BitConverter.GetBytes(width).CopyTo(pixels, 0);
                    BitConverter.GetBytes(height).CopyTo(pixels, 4);
                }
                var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
                if (camera != source || scene != currentScene || Time.realtimeSinceStartupAsDouble >= refreshAt)
                {
                    bool resized = camera != source || scene != currentScene;
                    if (source && source != camera && source.targetTexture == full) source.targetTexture = null;
                    source = camera;
                    currentScene = scene;
                    refreshAt = Time.realtimeSinceStartupAsDouble + 1;
                    camera.targetTexture = full;
                    camera.aspect = (float)width / height;
                    foreach (var hud in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Include))
                    {
                        if (!hud.isRootCanvas || hud.renderMode == RenderMode.WorldSpace) continue;
                        if (hud.worldCamera == camera && hud.renderMode == RenderMode.ScreenSpaceCamera) continue;
                        bool wasOverlay = hud.renderMode == RenderMode.ScreenSpaceOverlay;
                        hud.renderMode = RenderMode.ScreenSpaceCamera;
                        hud.worldCamera = camera;
                        hud.planeDistance = camera.nearClipPlane + 0.1f;
                        if (wasOverlay) PrepareOverlay(hud);
                    }
                    if (resized)
                    {
                        Canvas.ForceUpdateCanvases();
                        FitScene(camera);
                    }
                }
                camera.Render();
                Graphics.Blit(full, scaled, new Vector2(1, -1), Vector2.up);
                reading = true;
                AsyncGPUReadback.Request(scaled, 0, TextureFormat.RGBA32, result =>
                {
                    reading = false;
                    if (result.hasError || owner != generation) return;
                    var bytes = result.GetData<byte>();
                    Unity.Collections.NativeArray<byte>.Copy(bytes, 0, pixels, 8, bytes.Length);
                    sending = stream.WriteAsync(pixels, 0, pixels.Length);
                });
            }
        }
        catch (Exception e) { Debug.LogException(e); Disconnect(); }
    }

    static void ReleaseFrames()
    {
        if (source && source.targetTexture == full) source.targetTexture = null;
        source = null;
        if (full != null) UnityEngine.Object.DestroyImmediate(full);
        if (scaled != null) UnityEngine.Object.DestroyImmediate(scaled);
        pixels = null;
    }

    static void End()
    {
        if (!streaming) return;
        InputBasics.StreamSize = default;
        streaming = false;
        generation++;
        for (int i = 1; i < touches.Length; i++)
            if (touches[i] is Vector2 p) Touch(i, p, TouchPhase.Canceled);
        Application.runInBackground = wasBackground;
        if (reading) AsyncGPUReadback.WaitAllRequests();
        ReleaseFrames();
        sending = null;
    }

    static void Disconnect()
    {
        InputSystem.onBeforeUpdate -= Receive;
        InputSystem.onAfterUpdate -= VerifyTouch;
        End();
        if (screen != null && screen.added) InputSystem.RemoveDevice(screen);
        screen = null;
        client?.Dispose();
        client = null;
        stream = null;
    }
}

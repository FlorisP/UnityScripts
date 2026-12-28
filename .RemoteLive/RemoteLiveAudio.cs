#if UNITY_EDITOR
using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using Unity.Collections;
using UnityEditor;
using UnityEngine;

// Injected only into RemoteLive's isolated test copy. No microphone or desktop capture.
public sealed class RemoteLiveAudio : MonoBehaviour
{
    static RemoteLiveAudio tap;
    static TcpClient client;
    static NetworkStream stream;
    static readonly byte[] packet = new byte[8 + 16384 * 2];
    static int frame = -1;
    static bool recording, logged;
    static volatile bool active;
    static double retryAt, deadline;

    // The mixer runs independently of Time.timeScale. Never do network I/O on this thread.
    readonly short[] pending = new short[8192];
    int used;
    volatile bool bypass;

    void OnAudioFilterRead(float[] data, int channels)
    {
        if (bypass) return;
        if (active)
        {
            lock (pending)
            {
                if (used + data.Length / channels > pending.Length) used = 0;
                for (int i = 0; i < data.Length && used < pending.Length; i += channels)
                    pending[used++] = Pcm(channels == 1 ? data[i] : (data[i] + data[i+1]) * 0.5f);
            }
        }
        Array.Clear(data, 0, data.Length);
    }

    static short Pcm(float value) => (short)(Math.Clamp(value, -1f, 1f) * 32767);

    public static void SetActive(bool value, string session)
    {
        if (value && !active) deadline = EditorApplication.timeSinceStartup + 1.5;
        active = value;
        if (!value || EditorApplication.timeSinceStartup < retryAt) return;
        try
        {
            if (!tap && !recording)
            {
                var listener = FindAnyObjectByType<AudioListener>();
                if (listener && listener.enabled)
                {
                    tap = listener.gameObject.AddComponent<RemoteLiveAudio>();
                    tap.hideFlags = HideFlags.HideAndDontSave;
                    deadline = EditorApplication.timeSinceStartup + 1.5;
                }
            }
            if (client != null) return;
            var info = File.ReadAllLines(session);
            client = new TcpClient { NoDelay = true, SendTimeout = 30 };
            client.Connect(IPAddress.Loopback, int.Parse(info[0]));
            stream = client.GetStream();
            var auth = System.Text.Encoding.ASCII.GetBytes("A" + info[1]);
            stream.Write(auth, 0, auth.Length);
            EditorApplication.update += Pump;
            AssemblyReloadEvents.beforeAssemblyReload += Stop;
            EditorApplication.quitting += Stop;
        }
        catch (Exception e) { Retry(e); }
    }

    static void Pump()
    {
        if (!Application.isPlaying) { Stop(); return; }
        if (frame == Time.frameCount) return;
        frame = Time.frameCount;
        try
        {
            int count = 0;
            if (tap && !recording)
            {
                lock (tap.pending)
                {
                    count = tap.used;
                    if (active) Buffer.BlockCopy(tap.pending, 0, packet, 8, count * 2);
                    tap.used = 0;
                }
                if (count > 0) deadline = EditorApplication.timeSinceStartup + 1.5;
            }
            // Batch hosts without a running audio device have no mixer callback.
            if (active && !recording && EditorApplication.timeSinceStartup > deadline)
            {
                if (tap) tap.bypass = true;
                recording = AudioRenderer.Start();
                if (!recording) throw new InvalidOperationException("Unity audio capture unavailable");
                Debug.Log("RemoteLive audio using offline renderer");
            }
            if (recording)
            {
                count = AudioRenderer.GetSampleCountForCaptureFrame();
                int channels = (int)AudioSettings.speakerMode;
                if (channels != 1 && channels != 2) throw new NotSupportedException("Expected mono or stereo");
                using var samples = new NativeArray<float>(count * channels, Allocator.Temp, NativeArrayOptions.UninitializedMemory);
                // Even an empty block must be rendered to advance Unity's capture clock.
                if (!AudioRenderer.Render(samples) || !active || count > 16384) return;
                for (int i = 0; i < count; i++)
                {
                    short pcm = Pcm(channels == 1 ? samples[i] : (samples[2*i] + samples[2*i+1]) * 0.5f);
                    packet[8 + 2*i] = (byte)pcm;
                    packet[9 + 2*i] = (byte)(pcm >> 8);
                }
            }
            if (!active || count == 0) return;
            if (!logged)
                Debug.Log($"RemoteLive audio first block: {count} frames at {AudioSettings.outputSampleRate} Hz");
            logged = true;
            BitConverter.TryWriteBytes(packet.AsSpan(0, 4), count);
            BitConverter.TryWriteBytes(packet.AsSpan(4, 4), AudioSettings.outputSampleRate);
            stream.Write(packet, 0, 8 + count * 2);
        }
        catch (Exception e) { Retry(e); }
    }

    static void Retry(Exception e)
    {
        Debug.LogWarning("RemoteLive audio: " + e.GetType().Name);
        Stop();
        retryAt = EditorApplication.timeSinceStartup + 5;
    }

    static void Stop()
    {
        EditorApplication.update -= Pump;
        AssemblyReloadEvents.beforeAssemblyReload -= Stop;
        EditorApplication.quitting -= Stop;
        if (recording) AudioRenderer.Stop();
        recording = false;
        if (tap) Destroy(tap);
        tap = null;
        client?.Dispose();
        client = null;
        stream = null;
    }
}
#endif

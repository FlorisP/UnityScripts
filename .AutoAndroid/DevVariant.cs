using System;
using System.IO;
using UnityEditor;
using UnityEditor.Android;
using UnityEditor.Build;
using UnityEngine;

// Copied into the isolated APK project only. Never change the Live project or its textures.
public sealed class DevVariant : IPostGenerateGradleAndroidProject
{
    public static void Configure(string liveId)
    {
        var target = NamedBuildTarget.Android;
        if (PlayerSettings.GetApplicationIdentifier(target) != liveId || liveId.EndsWith(".dev"))
            throw new BuildFailedException("Onverwachte Live-ID");
        PlayerSettings.SetApplicationIdentifier(target, liveId.ToLowerInvariant() + ".dev");
        PlayerSettings.Android.useCustomKeystore = false;
    }

    public int callbackOrder => 1000;

    public void OnPostGenerateGradleAndroidProject(string path)
    {
        var res = Path.Combine(path, "../launcher/src/main/res");
        foreach (var file in new[] { "app_icon.png", "ic_launcher_foreground.png" })
        {
            var icons = Directory.GetFiles(res, file, SearchOption.AllDirectories);
            if (icons.Length == 0) throw new BuildFailedException("Ontbrekend icoon " + file);
            foreach (var icon in icons) Badge(icon, file != "app_icon.png");
        }
    }

    static readonly string[] Letters = {
        "11110 11111 10001",
        "10001 10000 10001",
        "10001 11110 10001",
        "10001 10000 01010",
        "11110 11111 00100"
    };

    static void Badge(string path, bool adaptive)
    {
        var image = new Texture2D(2, 2, TextureFormat.RGBA32, false);
        if (!image.LoadImage(File.ReadAllBytes(path))) throw new BuildFailedException(path);
        var pixels = image.GetPixels32();
        int w = image.width, h = image.height;
        float unit = w / (adaptive ? 44f : 29f);
        int cy = Mathf.RoundToInt(h * (adaptive ? .36f : .27f));
        for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
        {
            float dx = (x + .5f - w / 2f) / unit, dy = (y + .5f - cy) / unit;
            float edge = Mathf.Max(0, Mathf.Abs(dx) - 8);
            if (edge * edge + dy * dy > 16) continue;
            int col = Mathf.FloorToInt(dx + 8.5f), row = Mathf.FloorToInt(2.5f - dy);
            bool ink = col >= 0 && col < 17 && row >= 0 && row < 5 && Letters[row][col] == '1';
            pixels[y * w + x] = ink ? new Color32(23, 18, 30, 255) : new Color32(255, 158, 33, 255);
        }
        image.SetPixels32(pixels);
        File.WriteAllBytes(path, image.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(image);
    }
}

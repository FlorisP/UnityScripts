using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Compiled only in the isolated playtest project.
[InitializeOnLoad]
public static class BobLivePlayHost
{
    const string Shared = "../BobLive/phone-session.txt";
    const string Local = "Library/BobLive/session.txt";
    const string Flag = "BobLive.PlayHost";
    static double next;
    static int startFrame;
    static double sample;

    public static void Run()
    {
        Directory.CreateDirectory("Library/BobLive");
        File.Copy(Shared, Local, true);
        var args = System.Environment.GetCommandLineArgs();
        int index = System.Array.IndexOf(args, "-remoteLiveScene");
        if (index < 0 || index + 1 >= args.Length) throw new System.ArgumentException("Missing RemoteLive scene");
        var scene = EditorSceneManager.OpenScene(args[index + 1]);
        foreach (var root in scene.GetRootGameObjects())
            foreach (var child in root.GetComponentsInChildren<Transform>(true))
                if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(child.gameObject) > 0)
                    Debug.LogWarning("RemoteLive missing script on " + AnimationUtility.CalculateTransformPath(child, null));
        SessionState.SetBool(Flag, true);
        EditorApplication.delayCall += () => EditorApplication.EnterPlaymode();
    }

    static BobLivePlayHost()
    {
        if (SessionState.GetBool(Flag, false))
            EditorApplication.update += Check;
    }

    static void Check()
    {
        if (!Application.isPlaying || EditorApplication.timeSinceStartup < next) return;
        double now = EditorApplication.timeSinceStartup;
        next = now + 0.2;
        if (!File.Exists(Shared) || !File.Exists(Local) ||
            File.ReadAllText(Shared) != File.ReadAllText(Local) || File.Exists("../BobLive/idle"))
        {
            SessionState.SetBool(Flag, false);
            File.Delete(Local);
            EditorApplication.Exit(0);
            return;
        }
        if (EditorApplication.isPaused) EditorApplication.isPaused = false;
        bool active = File.Exists("../BobLive/state.txt") && File.ReadAllText("../BobLive/state.txt") == "playing";
        RemoteLiveAudio.SetActive(active, Local);
        int target = active ? 60 : 1;
        if (Application.targetFrameRate != target)
        {
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = target;
            startFrame = Time.frameCount;
            sample = now;
        }
        else if (sample > 0 && now - sample >= 5)
        {
            Debug.Log($"RemoteLive target {target}, measured {(Time.frameCount - startFrame) / (now - sample):F1} FPS");
            sample = 0;
        }
        Application.runInBackground = true;
    }
}

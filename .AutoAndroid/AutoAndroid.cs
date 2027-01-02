using System;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;

public static class AutoAndroid
{
    public static void Build()
    {
        var scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
        if (scenes.Length == 0) throw new Exception("Geen buildscènes");
        var target = NamedBuildTarget.Android;
        if (PlayerSettings.GetApplicationIdentifier(target) != Environment.GetEnvironmentVariable("AUTO_ID"))
            throw new Exception("Android-ID wijkt af van de registratie. Controleer ProjectSettings en Install.ps1.");
        PlayerSettings.Android.useCustomKeystore = false;
        PlayerSettings.Android.bundleVersionCode = int.Parse(Environment.GetEnvironmentVariable("AUTO_VERSION"));
        PlayerSettings.SetScriptingBackend(target, ScriptingImplementation.IL2CPP);
        PlayerSettings.SetIl2CppCompilerConfiguration(target, Il2CppCompilerConfiguration.Release);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        EditorUserBuildSettings.buildAppBundle = false;
        EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
        var report = BuildPipeline.BuildPlayer(scenes, Environment.GetEnvironmentVariable("AUTO_APK"),
            BuildTarget.Android, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded) throw new Exception(report.summary.result.ToString());
    }
}

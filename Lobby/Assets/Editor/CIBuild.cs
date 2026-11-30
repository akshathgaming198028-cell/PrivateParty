using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// CI entry point: builds the Boot scene as a Mono ARMv7 APK for the first tablet test.
public static class CIBuild
{
    const string ScenePath = "Assets/Scenes/Boot.unity";
    const string BuildDir = "Build";
    const string ApkName = "PrivateParty-Lobby.apk";

    public static void Build()
    {
        Directory.CreateDirectory("Assets/Scenes");
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        var camGo = new GameObject("Main Camera");
        var cam = camGo.AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = Color.black;
        camGo.tag = "MainCamera";

        var boot = new GameObject("Bootstrap");
        boot.AddComponent<Bootstrap>();
        EditorSceneManager.SaveScene(scene, ScenePath);

        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };

        PlayerSettings.productName = "Private Party";
        PlayerSettings.companyName = "PrivateParty";
        PlayerSettings.SplashScreen.show = false;
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        PlayerSettings.allowedAutorotateToLandscapeLeft = false;
        PlayerSettings.allowedAutorotateToLandscapeRight = false;
        PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;

        PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, "com.privateparty.lobby");
        PlayerSettings.Android.bundleVersionCode = ReadRunNumber();
        PlayerSettings.bundleVersion = "0.1." + PlayerSettings.Android.bundleVersionCode;
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.Mono2x);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel19;

        Directory.CreateDirectory(BuildDir);
        var report = BuildPipeline.BuildPlayer(
            new[] { ScenePath },
            Path.Combine(BuildDir, ApkName),
            BuildTarget.Android,
            BuildOptions.None);

        if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
        {
            throw new Exception("Build failed: " + report.summary.result);
        }
        Debug.Log("Built " + Path.Combine(BuildDir, ApkName));
    }

    static int ReadRunNumber()
    {
        var run = Environment.GetEnvironmentVariable("GITHUB_RUN_NUMBER");
        int n;
        return int.TryParse(run, out n) ? n : 1;
    }
}

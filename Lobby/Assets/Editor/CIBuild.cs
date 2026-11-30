using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// CI entry point. Unity 2019.4.41f2 (ResurfVegas image), Mono ARMv7 APK, landscape.
public static class CIBuild
{
    const string BootScene = "Assets/Scenes/Boot.unity";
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
        EditorSceneManager.SaveScene(scene, BootScene);

        // Boot loads the real scenes additively: FrontEnd (snow lobby) and PVP_WaitingIsland.
        EditorBuildSettings.scenes = new[]
        {
            new EditorBuildSettingsScene(BootScene, true),
            new EditorBuildSettingsScene("Assets/Scenes/Game/FrontEnd.unity", true),
            new EditorBuildSettingsScene("Assets/Scenes/Game/PVP_WaitingIsland.unity", true),
        };

        PlayerSettings.productName = "Private Party";
        PlayerSettings.companyName = "PrivateParty";
        PlayerSettings.SplashScreen.show = false;
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
        PlayerSettings.allowedAutorotateToPortrait = false;
        PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
        PlayerSettings.allowedAutorotateToLandscapeLeft = true;
        PlayerSettings.allowedAutorotateToLandscapeRight = true;

        PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, "com.privateparty.lobby");
        PlayerSettings.Android.bundleVersionCode = ReadRunNumber();
        PlayerSettings.bundleVersion = "0.2." + PlayerSettings.Android.bundleVersionCode;
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.Mono2x);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7;

        Directory.CreateDirectory(BuildDir);
        var report = BuildPipeline.BuildPlayer(
            new[] { BootScene, "Assets/Scenes/Game/FrontEnd.unity", "Assets/Scenes/Game/PVP_WaitingIsland.unity" },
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
        int n;
        return int.TryParse(Environment.GetEnvironmentVariable("GITHUB_RUN_NUMBER"), out n) ? n : 1;
    }
}

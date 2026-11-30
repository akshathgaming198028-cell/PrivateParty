using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// Offline flow on top of the ORIGINAL scenes from the zip:
// Loading -> FrontEnd (snow lobby, real 3D scene) -> login (guest) -> lobby
// -> exit dialog -> fake matchmaking (10 s) -> PVP_WaitingIsland (real scene, 45 s countdown).
// Menus are drawn with uGUI for now. The NGUI buttons/labels need the recovered code (later).
// No network calls anywhere.
public class Bootstrap : MonoBehaviour
{
    const string GuestKey = "pp_guest_id";
    const string FrontEndScene = "FrontEnd";
    const string IslandScene = "PVP_WaitingIsland";
    const float LoadingMin = 2.5f;
    const float MatchmakingSeconds = 10f;
    const float IslandSeconds = 45f;

    static readonly string[] Modes = { "Battle Royale", "Fate Royale", "Hook Brick", "Zombie Ground", "CS" };
    static readonly string[] FakeNames = { "Ace", "Nova", "Rex", "Luna", "Kite", "Ember", "Vex", "Mako", "Juno", "Pike" };

    Font font;
    AudioSource sfx;
    AudioSource bgm;
    Image background;
    GameObject loadingPanel, loginPanel, lobbyPanel, exitPanel, matchPanel, islandPanel;
    Text loadingText;
    Image loadingFill;
    Text lobbyInfo;
    Text modeText;
    Text matchText;
    Text matchPlayers;
    Text islandText;
    int modeIndex;
    string guestId;
    string loadedSceneName;

    void Start()
    {
        Screen.orientation = ScreenOrientation.AutoRotation;
        Application.runInBackground = false;
        font = Resources.Load<Font>("font/OpenSans-Regular");
        if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");

        sfx = gameObject.AddComponent<AudioSource>();
        bgm = gameObject.AddComponent<AudioSource>();
        bgm.loop = true;
        bgm.volume = 0.6f;

        BuildCanvas();
        ShowOnly(loadingPanel);
        StartCoroutine(RunFlow());
    }

    IEnumerator RunFlow()
    {
        // Load the real lobby scene additively while the loading bar runs.
        var load = SceneManager.LoadSceneAsync(FrontEndScene, LoadSceneMode.Additive);
        float t = 0f;
        while (t < LoadingMin || !load.isDone)
        {
            t += Time.deltaTime;
            float p = Mathf.Clamp01(Mathf.Min(t / LoadingMin, load.progress / 0.9f));
            if (loadingFill != null) loadingFill.fillAmount = p;
            if (loadingText != null) loadingText.text = "Loading " + Mathf.RoundToInt(p * 100f) + "%";
            yield return null;
        }
        loadedSceneName = FrontEndScene;
        DisableBootCameras();
        SetBackgroundVisible(false);
        PlayBgm("audio/bgm/BGM_UI_Lobby");
        ShowOnly(loginPanel);
    }

    void DisableBootCameras()
    {
        foreach (var cam in FindObjectsOfType<Camera>())
        {
            if (cam.gameObject.scene.name == "Boot") cam.enabled = false;
        }
    }

    void SetBackgroundVisible(bool on)
    {
        if (background != null) background.color = on ? new Color(0.05f, 0.07f, 0.12f, 1f) : Color.clear;
    }

    void BuildCanvas()
    {
        var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        canvasGo.transform.SetParent(transform, false);
        var canvas = canvasGo.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasGo.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = 0.5f;

        if (FindObjectOfType<EventSystem>() == null)
        {
            var es = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            es.transform.SetParent(transform, false);
        }

        background = CreatePanel(canvasGo.transform, "Background", new Color(0.05f, 0.07f, 0.12f, 1f)).GetComponent<Image>();
        loadingPanel = BuildLoading(canvasGo.transform);
        loginPanel = BuildLogin(canvasGo.transform);
        lobbyPanel = BuildLobby(canvasGo.transform);
        exitPanel = BuildExitDialog(canvasGo.transform);
        matchPanel = BuildMatchmaking(canvasGo.transform);
        islandPanel = BuildIsland(canvasGo.transform);
    }

    // ---- Screens ----

    GameObject BuildLoading(Transform parent)
    {
        var panel = CreatePanel(parent, "Loading", Color.clear);
        CreateText(panel.transform, "Private Party", 80, new Vector2(0, 300), TextAnchor.MiddleCenter);
        loadingText = CreateText(panel.transform, "Loading 0%", 36, new Vector2(0, -60), TextAnchor.MiddleCenter);

        var barBg = CreatePanel(panel.transform, "BarBg", new Color(1f, 1f, 1f, 0.15f));
        SetCenter(barBg, new Vector2(800, 26), new Vector2(0, -130));

        var fillGo = new GameObject("Fill", typeof(Image));
        fillGo.transform.SetParent(barBg.transform, false);
        loadingFill = fillGo.GetComponent<Image>();
        loadingFill.type = Image.Type.Filled;
        loadingFill.fillMethod = Image.FillMethod.Horizontal;
        loadingFill.color = new Color(1f, 0.8f, 0.2f, 1f);
        loadingFill.fillAmount = 0f;
        StretchFull(fillGo);
        return panel;
    }

    GameObject BuildLogin(Transform parent)
    {
        var panel = CreatePanel(parent, "Login", Color.clear);
        CreateText(panel.transform, "Private Party", 80, new Vector2(0, 300), TextAnchor.MiddleCenter);
        CreateText(panel.transform, "Offline. No account needed.", 34, new Vector2(0, 200), TextAnchor.MiddleCenter);
        CreateButton(panel.transform, "Play as Guest", new Vector2(0, -60), new Vector2(640, 130), () =>
        {
            EnsureGuest();
            PlaySfx("audio/ui/SFX_UI_Confirm");
            if (lobbyInfo != null) lobbyInfo.text = "Guest: " + guestId;
            ShowOnly(lobbyPanel);
        }, null);
        return panel;
    }

    GameObject BuildLobby(Transform parent)
    {
        var panel = CreatePanel(parent, "Lobby", Color.clear);
        lobbyInfo = CreateText(panel.transform, "", 30, new Vector2(0, 460), TextAnchor.MiddleCenter);

        modeText = CreateText(panel.transform, Modes[modeIndex], 44, new Vector2(0, -320), TextAnchor.MiddleCenter);
        CreateButton(panel.transform, "<", new Vector2(-380, -320), new Vector2(120, 120), () => CycleMode(-1), null);
        CreateButton(panel.transform, ">", new Vector2(380, -320), new Vector2(120, 120), () => CycleMode(1), null);

        CreateButton(panel.transform, "Match", new Vector2(0, -470), new Vector2(640, 150), StartMatchmaking, null);
        CreateButton(panel.transform, "Exit", new Vector2(0, -650), new Vector2(360, 110), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Button_Exit");
            ShowExitDialog(true);
        }, null);
        return panel;
    }

    GameObject BuildExitDialog(Transform parent)
    {
        var panel = CreatePanel(parent, "ExitDialog", new Color(0f, 0f, 0f, 0.7f));
        var box = CreatePanel(panel.transform, "Box", new Color(0.12f, 0.14f, 0.2f, 1f));
        SetCenter(box, new Vector2(760, 420), Vector2.zero);
        CreateText(box.transform, "Quit Private Party?", 50, new Vector2(0, 90), TextAnchor.MiddleCenter);
        CreateButton(box.transform, "Yes", new Vector2(-180, -120), new Vector2(280, 120), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Confirm");
            Application.Quit();
        }, null);
        CreateButton(box.transform, "No", new Vector2(180, -120), new Vector2(280, 120), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Cancle");
            ShowExitDialog(false);
        }, null);
        panel.SetActive(false);
        return panel;
    }

    GameObject BuildMatchmaking(Transform parent)
    {
        var panel = CreatePanel(parent, "Matchmaking", Color.clear);
        CreateText(panel.transform, "Finding players...", 52, new Vector2(0, 420), TextAnchor.MiddleCenter);
        matchText = CreateText(panel.transform, "", 36, new Vector2(0, 330), TextAnchor.MiddleCenter);
        matchPlayers = CreateText(panel.transform, "", 34, new Vector2(0, -60), TextAnchor.UpperCenter);
        matchPlayers.rectTransform.sizeDelta = new Vector2(900, 700);
        CreateButton(panel.transform, "Cancel", new Vector2(0, -470), new Vector2(360, 110), CancelMatchmaking, null);
        return panel;
    }

    GameObject BuildIsland(Transform parent)
    {
        var panel = CreatePanel(parent, "Island", Color.clear);
        islandText = CreateText(panel.transform, "", 40, new Vector2(0, 360), TextAnchor.MiddleCenter);
        islandText.rectTransform.sizeDelta = new Vector2(1000, 300);
        CreateButton(panel.transform, "Back to Lobby", new Vector2(0, -470), new Vector2(560, 120), BackToLobby, null);
        return panel;
    }

    // ---- Flow ----

    void EnsureGuest()
    {
        try
        {
            guestId = PlayerPrefs.GetString(GuestKey, "");
            if (string.IsNullOrEmpty(guestId))
            {
                guestId = "guest-" + Random.Range(100000, 999999);
                PlayerPrefs.SetString(GuestKey, guestId);
                PlayerPrefs.Save();
            }
        }
        catch (System.Exception e)
        {
            Debug.LogWarning("Guest storage unavailable: " + e.Message);
            guestId = "guest-session";
        }
    }

    void ShowExitDialog(bool on)
    {
        if (exitPanel != null) exitPanel.SetActive(on);
    }

    void CycleMode(int step)
    {
        PlaySfx("audio/ui/SFX_UI_ChooseObject");
        modeIndex = (modeIndex + step + Modes.Length) % Modes.Length;
        if (modeText != null) modeText.text = Modes[modeIndex];
    }

    void StartMatchmaking()
    {
        PlaySfx("audio/ui/SFX_UI_Button_Match");
        ShowOnly(matchPanel);
        StopAllCoroutines();
        StartCoroutine(MatchmakingRoutine());
    }

    IEnumerator MatchmakingRoutine()
    {
        var rng = new System.Random();
        int fakeCount = rng.Next(5, 11);
        float t = 0f;
        while (t < MatchmakingSeconds)
        {
            t += Time.deltaTime;
            int shown = Mathf.Min(fakeCount, Mathf.FloorToInt(t / (MatchmakingSeconds / fakeCount)));
            if (matchText != null) matchText.text = Modes[modeIndex] + "  " + Mathf.Max(0, Mathf.CeilToInt(MatchmakingSeconds - t)) + "s";
            if (matchPlayers != null) matchPlayers.text = BuildPlayerList(guestId, shown);
            yield return null;
        }
        yield return StartCoroutine(LoadIsland());
    }

    IEnumerator LoadIsland()
    {
        var load = SceneManager.LoadSceneAsync(IslandScene, LoadSceneMode.Additive);
        while (!load.isDone) yield return null;
        if (loadedSceneName != null) SceneManager.UnloadSceneAsync(loadedSceneName);
        loadedSceneName = IslandScene;
        SetBackgroundVisible(false);
        DisableBootCameras();
        PlayBgm(null);
        ShowOnly(islandPanel);
        yield return StartCoroutine(IslandCountdown());
    }

    IEnumerator IslandCountdown()
    {
        float t = IslandSeconds;
        while (t > 0f)
        {
            t -= Time.deltaTime;
            if (islandText != null)
            {
                islandText.text = Modes[modeIndex] + "\nMatch starts in " + Mathf.CeilToInt(Mathf.Max(0f, t)) + "s";
            }
            yield return null;
        }
        if (islandText != null) islandText.text = Modes[modeIndex] + "\n\nMatch start is not in this build yet.";
    }

    void BackToLobby()
    {
        PlaySfx("audio/ui/SFX_UI_Button_Hall");
        StopAllCoroutines();
        StartCoroutine(ReloadLobby());
    }

    IEnumerator ReloadLobby()
    {
        var load = SceneManager.LoadSceneAsync(FrontEndScene, LoadSceneMode.Additive);
        while (!load.isDone) yield return null;
        if (loadedSceneName != null) SceneManager.UnloadSceneAsync(loadedSceneName);
        loadedSceneName = FrontEndScene;
        SetBackgroundVisible(false);
        DisableBootCameras();
        PlayBgm("audio/bgm/BGM_UI_Lobby");
        ShowOnly(lobbyPanel);
    }

    void CancelMatchmaking()
    {
        PlaySfx("audio/ui/SFX_UI_Cancle");
        StopAllCoroutines();
        ShowOnly(lobbyPanel);
    }

    string BuildPlayerList(string me, int fakeShown)
    {
        var sb = new System.Text.StringBuilder();
        sb.AppendLine("You: " + (me ?? "guest"));
        for (int i = 0; i < fakeShown; i++)
        {
            sb.AppendLine(FakeNames[i % FakeNames.Length] + " (joined)");
        }
        return sb.ToString();
    }

    // ---- Audio ----

    void PlaySfx(string path)
    {
        if (string.IsNullOrEmpty(path)) return;
        var clip = LoadClip(path);
        if (clip != null && sfx != null) sfx.PlayOneShot(clip);
    }

    void PlayBgm(string path)
    {
        if (bgm == null) return;
        if (string.IsNullOrEmpty(path))
        {
            bgm.Stop();
            return;
        }
        var clip = LoadClip(path);
        if (clip == null) return;
        bgm.clip = clip;
        bgm.Play();
    }

    AudioClip LoadClip(string path)
    {
        try
        {
            return Resources.Load<AudioClip>(path);
        }
        catch (System.Exception e)
        {
            Debug.LogWarning("Audio load failed for " + path + ": " + e.Message);
            return null;
        }
    }

    // ---- UI helpers ----

    void ShowOnly(GameObject target)
    {
        foreach (var p in new[] { loadingPanel, loginPanel, lobbyPanel, matchPanel, islandPanel })
        {
            if (p != null) p.SetActive(p == target);
        }
        if (exitPanel != null && target == lobbyPanel) exitPanel.SetActive(false);
    }

    GameObject CreatePanel(Transform parent, string name, Color color)
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(Image));
        go.transform.SetParent(parent, false);
        StretchFull(go);
        var img = go.GetComponent<Image>();
        img.color = color;
        img.raycastTarget = color.a > 0f;
        return go;
    }

    static void StretchFull(GameObject go)
    {
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = Vector2.zero;
        rt.anchorMax = Vector2.one;
        rt.offsetMin = Vector2.zero;
        rt.offsetMax = Vector2.zero;
    }

    static void SetCenter(GameObject go, Vector2 size, Vector2 pos)
    {
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
        rt.sizeDelta = size;
        rt.anchoredPosition = pos;
    }

    Text CreateText(Transform parent, string value, int size, Vector2 pos, TextAnchor align)
    {
        var go = new GameObject("Text", typeof(RectTransform), typeof(Text));
        go.transform.SetParent(parent, false);
        var text = go.GetComponent<Text>();
        text.font = font;
        text.fontSize = size;
        text.color = Color.white;
        text.text = value;
        text.alignment = align;
        text.horizontalOverflow = HorizontalWrapMode.Wrap;
        text.verticalOverflow = VerticalWrapMode.Overflow;
        SetCenter(go, new Vector2(1000, 200), pos);
        return text;
    }

    void CreateButton(Transform parent, string label, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick, string sound)
    {
        var go = new GameObject(label + "Button", typeof(RectTransform), typeof(Image), typeof(Button));
        go.transform.SetParent(parent, false);
        go.GetComponent<Image>().color = new Color(0.95f, 0.75f, 0.2f, 1f);
        SetCenter(go, size, pos);

        var labelText = CreateText(go.transform, label, 38, Vector2.zero, TextAnchor.MiddleCenter);
        labelText.color = new Color(0.1f, 0.1f, 0.1f, 1f);
        labelText.rectTransform.sizeDelta = size;

        go.GetComponent<Button>().onClick.AddListener(() =>
        {
            if (sound != null) PlaySfx(sound);
            if (onClick != null) onClick();
        });
    }
}

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// Offline-only flow: Loading -> Login (guest) -> Lobby -> fake matchmaking (10 s) -> waiting island (45 s).
// Everything is built in code so the scene file stays tiny. No network calls anywhere.
public class Bootstrap : MonoBehaviour
{
    const string GuestKey = "pp_guest_id";
    const float LoadingSeconds = 2.5f;
    const float MatchmakingSeconds = 10f;
    const float IslandSeconds = 45f;

    static readonly string[] Modes = { "Battle Royale", "Fate Royale", "Hook Brick", "Zombie Ground", "CS" };
    static readonly string[] FakeNames = { "Ace", "Nova", "Rex", "Luna", "Kite", "Ember", "Vex", "Mako", "Juno", "Pike" };

    Font font;
    AudioSource sfx;
    AudioSource bgm;
    GameObject loadingPanel;
    GameObject loginPanel;
    GameObject lobbyPanel;
    GameObject matchPanel;
    GameObject islandPanel;
    Text loadingText;
    Image loadingFill;
    Text lobbyInfo;
    Text modeText;
    Text matchText;
    Text matchPlayers;
    Text islandText;
    int modeIndex;
    string guestId;

    void Start()
    {
        Screen.orientation = ScreenOrientation.Portrait;
        Application.runInBackground = false;
        font = Resources.GetBuiltinResource<Font>("Arial.ttf");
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
        float t = 0f;
        while (t < LoadingSeconds)
        {
            t += Time.deltaTime;
            float p = Mathf.Clamp01(t / LoadingSeconds);
            if (loadingFill != null) loadingFill.fillAmount = p;
            if (loadingText != null) loadingText.text = "Loading " + Mathf.RoundToInt(p * 100f) + "%";
            yield return null;
        }
        ShowOnly(loginPanel);
    }

    void BuildCanvas()
    {
        var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        canvasGo.transform.SetParent(transform, false);
        var canvas = canvasGo.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasGo.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1080, 1920);
        scaler.matchWidthOrHeight = 0.5f;

        if (FindObjectOfType<EventSystem>() == null)
        {
            var es = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            es.transform.SetParent(transform, false);
        }

        var background = CreatePanel(canvasGo.transform, "Background", new Color(0.05f, 0.07f, 0.12f, 1f));

        loadingPanel = BuildLoading(canvasGo.transform);
        loginPanel = BuildLogin(canvasGo.transform);
        lobbyPanel = BuildLobby(canvasGo.transform);
        matchPanel = BuildMatchmaking(canvasGo.transform);
        islandPanel = BuildIsland(canvasGo.transform);
        background.transform.SetAsFirstSibling();
    }

    // ---- Screens ----

    GameObject BuildLoading(Transform parent)
    {
        var panel = CreatePanel(parent, "Loading", Color.clear);
        var title = CreateText(panel.transform, "Private Party", 72, new Vector2(0, 260));
        title.alignment = TextAnchor.MiddleCenter;
        loadingText = CreateText(panel.transform, "Loading 0%", 36, new Vector2(0, -60));
        loadingText.alignment = TextAnchor.MiddleCenter;

        var barBg = CreatePanel(panel.transform, "BarBg", new Color(1f, 1f, 1f, 0.15f));
        var barRt = barBg.GetComponent<RectTransform>();
        barRt.anchorMin = new Vector2(0.5f, 0.5f);
        barRt.anchorMax = new Vector2(0.5f, 0.5f);
        barRt.sizeDelta = new Vector2(600, 24);
        barRt.anchoredPosition = new Vector2(0, -120);

        var fillGo = new GameObject("Fill", typeof(Image));
        fillGo.transform.SetParent(barBg.transform, false);
        loadingFill = fillGo.GetComponent<Image>();
        loadingFill.type = Image.Type.Filled;
        loadingFill.fillMethod = Image.FillMethod.Horizontal;
        loadingFill.color = new Color(1f, 0.8f, 0.2f, 1f);
        loadingFill.fillAmount = 0f;
        var fillRt = fillGo.GetComponent<RectTransform>();
        fillRt.anchorMin = Vector2.zero;
        fillRt.anchorMax = Vector2.one;
        fillRt.offsetMin = Vector2.zero;
        fillRt.offsetMax = Vector2.zero;
        return panel;
    }

    GameObject BuildLogin(Transform parent)
    {
        var panel = CreatePanel(parent, "Login", Color.clear);
        var title = CreateText(panel.transform, "Private Party", 72, new Vector2(0, 260));
        title.alignment = TextAnchor.MiddleCenter;
        var sub = CreateText(panel.transform, "Offline. No account needed.", 32, new Vector2(0, 170));
        sub.alignment = TextAnchor.MiddleCenter;
        CreateButton(panel.transform, "Play as Guest", new Vector2(0, -60), new Vector2(560, 120), () =>
        {
            EnsureGuest();
            PlaySfx("audio/ui/SFX_UI_Confirm");
            RefreshLobbyInfo();
            ShowOnly(lobbyPanel);
            PlayBgm("audio/bgm/BGM_UI_Lobby");
        }, null);
        return panel;
    }

    GameObject BuildLobby(Transform parent)
    {
        var panel = CreatePanel(parent, "Lobby", Color.clear);
        var title = CreateText(panel.transform, "Lobby", 56, new Vector2(0, 700));
        title.alignment = TextAnchor.MiddleCenter;
        lobbyInfo = CreateText(panel.transform, "", 30, new Vector2(0, 620));
        lobbyInfo.alignment = TextAnchor.MiddleCenter;

        // Adam placeholder until the character is added in the next build.
        var adam = CreatePanel(panel.transform, "AdamPlaceholder", new Color(1f, 1f, 1f, 0.08f));
        var adamRt = adam.GetComponent<RectTransform>();
        adamRt.anchorMin = adamRt.anchorMax = new Vector2(0.5f, 0.5f);
        adamRt.sizeDelta = new Vector2(420, 620);
        adamRt.anchoredPosition = new Vector2(0, 120);
        var adamText = CreateText(adam.transform, "Adam", 40, Vector2.zero);
        adamText.alignment = TextAnchor.MiddleCenter;

        modeText = CreateText(panel.transform, Modes[modeIndex], 44, new Vector2(0, -330));
        modeText.alignment = TextAnchor.MiddleCenter;
        CreateButton(panel.transform, "<", new Vector2(-300, -330), new Vector2(110, 110), () => CycleMode(-1), null);
        CreateButton(panel.transform, ">", new Vector2(300, -330), new Vector2(110, 110), () => CycleMode(1), null);

        CreateButton(panel.transform, "Match", new Vector2(0, -520), new Vector2(560, 150), StartMatchmaking, null);
        CreateButton(panel.transform, "Exit", new Vector2(0, -700), new Vector2(360, 110), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Button_Exit");
            Application.Quit();
        }, null);
        return panel;
    }

    GameObject BuildMatchmaking(Transform parent)
    {
        var panel = CreatePanel(parent, "Matchmaking", Color.clear);
        var title = CreateText(panel.transform, "Finding players...", 52, new Vector2(0, 500));
        title.alignment = TextAnchor.MiddleCenter;
        matchText = CreateText(panel.transform, "", 36, new Vector2(0, 380));
        matchText.alignment = TextAnchor.MiddleCenter;
        matchPlayers = CreateText(panel.transform, "", 34, new Vector2(0, 0));
        matchPlayers.alignment = TextAnchor.UpperCenter;
        matchPlayers.rectTransform.sizeDelta = new Vector2(900, 800);
        CreateButton(panel.transform, "Cancel", new Vector2(0, -700), new Vector2(360, 110), CancelMatchmaking, null);
        return panel;
    }

    GameObject BuildIsland(Transform parent)
    {
        var panel = CreatePanel(parent, "Island", Color.clear);
        var title = CreateText(panel.transform, "Waiting Island", 56, new Vector2(0, 500));
        title.alignment = TextAnchor.MiddleCenter;
        islandText = CreateText(panel.transform, "", 40, new Vector2(0, 0));
        islandText.alignment = TextAnchor.MiddleCenter;
        CreateButton(panel.transform, "Back to Lobby", new Vector2(0, -700), new Vector2(560, 120), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Button_Hall");
            ShowOnly(lobbyPanel);
        }, null);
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

    void RefreshLobbyInfo()
    {
        if (lobbyInfo != null) lobbyInfo.text = "Guest: " + (guestId ?? "guest");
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
        StartCoroutine(IslandRoutine());
    }

    IEnumerator IslandRoutine()
    {
        ShowOnly(islandPanel);
        PlayBgm(null);
        float t = IslandSeconds;
        while (t > 0f)
        {
            t -= Time.deltaTime;
            if (islandText != null)
            {
                islandText.text = Modes[modeIndex] + "\nMatch starts in " + Mathf.CeilToInt(Mathf.Max(0f, t)) + "s\n\n(Map and plane come in a later build)";
            }
            yield return null;
        }
        if (islandText != null) islandText.text = Modes[modeIndex] + "\n\nMap is not in this build yet.";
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
    }

    GameObject CreatePanel(Transform parent, string name, Color color)
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(Image));
        go.transform.SetParent(parent, false);
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = Vector2.zero;
        rt.anchorMax = Vector2.one;
        rt.offsetMin = Vector2.zero;
        rt.offsetMax = Vector2.zero;
        go.GetComponent<Image>().color = color;
        go.GetComponent<Image>().raycastTarget = color.a > 0f;
        return go;
    }

    Text CreateText(Transform parent, string value, int size, Vector2 pos)
    {
        var go = new GameObject("Text", typeof(RectTransform), typeof(Text));
        go.transform.SetParent(parent, false);
        var text = go.GetComponent<Text>();
        text.font = font;
        text.fontSize = size;
        text.color = Color.white;
        text.text = value;
        text.horizontalOverflow = HorizontalWrapMode.Wrap;
        text.verticalOverflow = VerticalWrapMode.Overflow;
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
        rt.sizeDelta = new Vector2(900, 200);
        rt.anchoredPosition = pos;
        return text;
    }

    void CreateButton(Transform parent, string label, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick, string sound)
    {
        var go = new GameObject(label + "Button", typeof(RectTransform), typeof(Image), typeof(Button));
        go.transform.SetParent(parent, false);
        var img = go.GetComponent<Image>();
        img.color = new Color(0.95f, 0.75f, 0.2f, 1f);
        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
        rt.sizeDelta = size;
        rt.anchoredPosition = pos;

        var labelText = CreateText(go.transform, label, 38, Vector2.zero);
        labelText.color = new Color(0.1f, 0.1f, 0.1f, 1f);
        labelText.alignment = TextAnchor.MiddleCenter;
        labelText.rectTransform.sizeDelta = size;

        var button = go.GetComponent<Button>();
        button.onClick.AddListener(() =>
        {
            if (sound != null) PlaySfx(sound);
            if (onClick != null) onClick();
        });
    }
}

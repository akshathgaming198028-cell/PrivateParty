using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// Base lobby only (offline).
// Login (guest) -> Lobby: the original snow lobby picture (ui/background/Lobby_snowBG from the zip)
// full screen, with our menu buttons on top. Matchmaking and the waiting island are out for now.
public class Bootstrap : MonoBehaviour
{
    const string GuestKey = "pp_guest_id";
    const string LobbyBackground = "ui/background/Lobby_snowBG";
    const string LobbyBgm = "audio/bgm/BGM_UI_Lobby";

    static readonly string[] Modes = { "Battle Royale", "Fate Royale", "Hook Brick", "Zombie Ground", "CS" };

    Font font;
    AudioSource sfx;
    AudioSource bgm;
    GameObject loginPanel;
    GameObject lobbyPanel;
    GameObject exitPanel;
    Text guestText;
    Text modeText;
    int modeIndex;
    string guestId;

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
        ShowLogin();
    }

    void BuildCanvas()
    {
        var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
        canvasGo.transform.SetParent(transform, false);
        canvasGo.GetComponent<Canvas>().renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = canvasGo.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = 0.5f;

        if (FindObjectOfType<EventSystem>() == null)
        {
            var es = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            es.transform.SetParent(transform, false);
        }

        // Full-screen lobby background picture from the original project.
        var bg = CreatePanel(canvasGo.transform, "LobbyBackground", Color.black);
        var bgImage = bg.GetComponent<Image>();
        var tex = Resources.Load<Texture2D>(LobbyBackground);
        if (tex != null)
        {
            bgImage.sprite = Sprite.Create(tex, new Rect(0, 0, tex.width, tex.height), new Vector2(0.5f, 0.5f));
            bgImage.color = Color.white;
            bgImage.preserveAspect = false;
        }
        else
        {
            Debug.LogWarning("Lobby background not found: " + LobbyBackground);
        }

        loginPanel = BuildLogin(canvasGo.transform);
        lobbyPanel = BuildLobby(canvasGo.transform);
        exitPanel = BuildExitDialog(canvasGo.transform);
    }

    GameObject BuildLogin(Transform parent)
    {
        var panel = CreatePanel(parent, "Login", new Color(0f, 0f, 0f, 0.45f));
        CreateText(panel.transform, "Private Party", 80, new Vector2(0, 300), TextAnchor.MiddleCenter);
        CreateText(panel.transform, "Offline. No account needed.", 34, new Vector2(0, 200), TextAnchor.MiddleCenter);
        CreateButton(panel.transform, "Play as Guest", new Vector2(0, -60), new Vector2(640, 130), () =>
        {
            EnsureGuest();
            PlaySfx("audio/ui/SFX_UI_Confirm");
            guestText.text = "Guest: " + guestId;
            ShowLobby();
        });
        return panel;
    }

    GameObject BuildLobby(Transform parent)
    {
        var panel = CreatePanel(parent, "Lobby", Color.clear);
        guestText = CreateText(panel.transform, "", 30, new Vector2(0, 460), TextAnchor.MiddleCenter);

        modeText = CreateText(panel.transform, Modes[modeIndex], 44, new Vector2(0, -320), TextAnchor.MiddleCenter);
        CreateButton(panel.transform, "<", new Vector2(-380, -320), new Vector2(120, 120), () => CycleMode(-1));
        CreateButton(panel.transform, ">", new Vector2(380, -320), new Vector2(120, 120), () => CycleMode(1));

        CreateButton(panel.transform, "Exit", new Vector2(0, -520), new Vector2(360, 110), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Button_Exit");
            exitPanel.SetActive(true);
        });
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
        });
        CreateButton(box.transform, "No", new Vector2(180, -120), new Vector2(280, 120), () =>
        {
            PlaySfx("audio/ui/SFX_UI_Cancle");
            exitPanel.SetActive(false);
        });
        panel.SetActive(false);
        return panel;
    }

    void ShowLogin()
    {
        loginPanel.SetActive(true);
        lobbyPanel.SetActive(false);
        exitPanel.SetActive(false);
    }

    void ShowLobby()
    {
        loginPanel.SetActive(false);
        lobbyPanel.SetActive(true);
        PlayBgm(LobbyBgm);
    }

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

    void CycleMode(int step)
    {
        PlaySfx("audio/ui/SFX_UI_ChooseObject");
        modeIndex = (modeIndex + step + Modes.Length) % Modes.Length;
        modeText.text = Modes[modeIndex];
    }

    void PlaySfx(string path)
    {
        var clip = LoadClip(path);
        if (clip != null) sfx.PlayOneShot(clip);
    }

    void PlayBgm(string path)
    {
        var clip = LoadClip(path);
        if (clip == null) return;
        bgm.clip = clip;
        bgm.Play();
    }

    AudioClip LoadClip(string path)
    {
        try { return Resources.Load<AudioClip>(path); }
        catch (System.Exception e)
        {
            Debug.LogWarning("Audio load failed for " + path + ": " + e.Message);
            return null;
        }
    }

    // ---- UI helpers ----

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

    void CreateButton(Transform parent, string label, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick)
    {
        var go = new GameObject(label + "Button", typeof(RectTransform), typeof(Image), typeof(Button));
        go.transform.SetParent(parent, false);
        go.GetComponent<Image>().color = new Color(0.95f, 0.75f, 0.2f, 1f);
        SetCenter(go, size, pos);

        var labelText = CreateText(go.transform, label, 38, Vector2.zero, TextAnchor.MiddleCenter);
        labelText.color = new Color(0.1f, 0.1f, 0.1f, 1f);
        labelText.rectTransform.sizeDelta = size;

        go.GetComponent<Button>().onClick.AddListener(onClick);
    }
}

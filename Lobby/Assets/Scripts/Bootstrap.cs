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

    Font bodyFont;
    Font titleFont;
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
        bodyFont = Resources.Load<Font>("font/CgFuturaMaxiBd");
        titleFont = Resources.Load<Font>("font/AGENCYB");
        if (bodyFont == null) bodyFont = Resources.GetBuiltinResource<Font>("Arial.ttf");
        if (titleFont == null) titleFont = bodyFont;

        sfx = gameObject.AddComponent<AudioSource>();
        bgm = gameObject.AddComponent<AudioSource>();
        bgm.loop = true;
        bgm.volume = 0.6f;

        BuildWorld();
        BuildCanvas();
        ShowLogin();
    }

    // ---- World: original lobby picture as a backdrop, plus the male lobby character (static meshes) ----

    const float CamFov = 40f;
    const float BackdropDistance = 10f;
    static readonly string[] CharacterMeshes =
    {
        "male_cos_no1_head_001",
        "male_lobby_undershirt_001",
        "male_lobby_short_001",
    };

    void BuildWorld()
    {
        var cam = Camera.main;
        if (cam == null) cam = FindObjectOfType<Camera>();
        if (cam != null)
        {
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.black;
            cam.fieldOfView = CamFov;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;
            cam.transform.position = new Vector3(0f, 1.0f, -4.2f);
            cam.transform.rotation = Quaternion.identity;
        }

        BuildBackdrop(cam);
        BuildCharacter();
    }

    void BuildBackdrop(Camera cam)
    {
        var tex = Resources.Load<Texture2D>("ui/background/Lobby_snowBG");
        var quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
        quad.name = "LobbyBackdrop";
        Destroy(quad.GetComponent<Collider>());
        var mat = new Material(Shader.Find("Unlit/Texture") ?? Shader.Find("Unlit/Color"));
        if (tex != null) mat.mainTexture = tex; else Debug.LogWarning("Lobby background missing");
        quad.GetComponent<Renderer>().sharedMaterial = mat;

        float aspect = cam != null ? cam.aspect : 16f / 9f;
        float height = 2f * BackdropDistance * Mathf.Tan(CamFov * 0.5f * Mathf.Deg2Rad);
        float width = height * Mathf.Max(aspect, 2f);
        quad.transform.position = new Vector3(0f, 1.0f, BackdropDistance - 4.2f);
        quad.transform.localScale = new Vector3(width, height, 1f);
    }

    void BuildCharacter()
    {
        var root = new GameObject("LobbyCharacter");
        foreach (var name in CharacterMeshes)
        {
            var mesh = Resources.Load<Mesh>("char/" + name);
            if (mesh == null)
            {
                Debug.LogWarning("Character mesh missing: " + name);
                continue;
            }
            var part = new GameObject(name);
            part.transform.SetParent(root.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = part.AddComponent<MeshRenderer>();
            var mat = new Material(Shader.Find("Mobile/Diffuse") ?? Shader.Find("Diffuse"));
            var diffuse = Resources.Load<Texture2D>("char/tex/" + name + "_D");
            if (diffuse == null) diffuse = Resources.Load<Texture2D>("char/tex/" + name + "_d");
            if (diffuse != null) mat.mainTexture = diffuse;
            else mat.color = new Color(0.7f, 0.7f, 0.75f, 1f);
            mr.sharedMaterial = mat;
        }
        root.transform.position = new Vector3(0f, 0f, 0f);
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

        loginPanel = BuildLogin(canvasGo.transform);
        lobbyPanel = BuildLobby(canvasGo.transform);
        exitPanel = BuildExitDialog(canvasGo.transform);
    }

    GameObject BuildLogin(Transform parent)
    {
        var panel = CreatePanel(parent, "Login", new Color(0f, 0f, 0f, 0.45f));
        CreateText(panel.transform, "Private Party", 80, new Vector2(0, 300), TextAnchor.MiddleCenter, true);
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
        CreateText(box.transform, "Quit Private Party?", 50, new Vector2(0, 90), TextAnchor.MiddleCenter, true);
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

    Text CreateText(Transform parent, string value, int size, Vector2 pos, TextAnchor align, bool title = false)
    {
        var go = new GameObject("Text", typeof(RectTransform), typeof(Text));
        go.transform.SetParent(parent, false);
        var text = go.GetComponent<Text>();
        text.font = title ? titleFont : bodyFont;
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

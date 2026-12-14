using System.IO;
using System.Collections.Generic;
using Unity.AI.Navigation;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Game > Build Test Level: builds Assets/Scenes/HorrorLevel.unity from design/levels/test_level.json
// (tile grid: '#' wall, S stone, W wood, C carpet, M metal floors, P player start, B monster start).
public static class BuildTestLevel
{
    [System.Serializable] class LevelData { public float cell; public string[] rows; }
    const float WallH = 3f;

    [MenuItem("Game/Build Test Level")]
    public static void Build()
    {
        var data = JsonUtility.FromJson<LevelData>(File.ReadAllText(Path.Combine(Application.dataPath, "../design/levels/test_level.json")));
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        float c = data.cell; int H = data.rows.Length, W = data.rows[0].Length;

        var root = new GameObject("Level"); var grid = root.AddComponent<LevelGrid>(); grid.rows = data.rows; grid.cell = c;
        var mats = new System.Collections.Generic.Dictionary<char, Material>();
        mats['S'] = Mat("Floor_Stone", new Color(0.22f, 0.22f, 0.23f), 0.35f, 0f); mats['W'] = Mat("Floor_Wood", new Color(0.26f, 0.15f, 0.08f), 0.25f, 0f);
        mats['C'] = Mat("Floor_Carpet", new Color(0.22f, 0.05f, 0.06f), 0.05f, 0f); mats['M'] = Mat("Floor_Metal", new Color(0.18f, 0.2f, 0.22f), 0.7f, 0.8f);
        var wall = Mat("Wall", new Color(0.3f, 0.28f, 0.24f), 0.1f, 0f); var ceil = Mat("Ceiling", new Color(0.1f, 0.1f, 0.1f), 0.05f, 0f);

        var parents = new System.Collections.Generic.Dictionary<char, Transform>();
        foreach (var kv in new[] { ('S', BloodSurface.Preset.Stone), ('W', BloodSurface.Preset.Wood), ('C', BloodSurface.Preset.Carpet), ('M', BloodSurface.Preset.Metal) })
        {
            var p = new GameObject("Floors_" + kv.Item1).transform; p.SetParent(root.transform);
            p.gameObject.AddComponent<BloodSurface>().ApplyPreset(kv.Item2); parents[kv.Item1] = p;
        }
        var walls = new GameObject("Walls").transform; walls.SetParent(root.transform);
        var ceilings = new GameObject("Ceilings").transform; ceilings.SetParent(root.transform);
        Vector3 player = Vector3.zero, monster = Vector3.zero; var ceilPos = new List<Vector3>();

        for (int z = 0; z < H; z++) for (int x = 0; x < W; x++)
        {
            char ch = data.rows[z][x]; var ctr = grid.CellCenter(x, z);
            if (ch == '#')
            {
                if (!NearWalkable(data.rows, x, z)) continue;
                Cube("Wall", walls, ctr + Vector3.up * WallH / 2f, new Vector3(c, WallH, c), wall);
                continue;
            }
            char fl = (ch == 'P' || ch == 'B') ? 'S' : ch; if (!parents.ContainsKey(fl)) fl = 'S';
            Cube("Floor", parents[fl], ctr + Vector3.down * 0.1f, new Vector3(c, 0.2f, c), mats[fl]);
            ceilPos.Add(ctr);
            if (ch == 'P') player = ctr; if (ch == 'B') monster = ctr;
        }

        // bake the NavMesh from floors + walls first (ceilings are added afterwards so no walkable surface forms up there)
        var surf = root.AddComponent<NavMeshSurface>(); surf.collectObjects = CollectObjects.Children; surf.useGeometry = UnityEngine.AI.NavMeshCollectGeometry.PhysicsColliders;
        surf.agentTypeID = 0; surf.BuildNavMesh();
        foreach (var ctr in ceilPos) Cube("Ceiling", ceilings, ctr + Vector3.up * (WallH + 0.1f), new Vector3(c, 0.2f, c), ceil);

        // dim, unsteady lights: a few per room/corridor so most of the level stays dark
        var lights = new GameObject("Lights").transform; lights.SetParent(root.transform);
        var rnd = new System.Random(7);
        for (int z = 1; z < H - 1; z += 4) for (int x = 1; x < W - 1; x += 5)
        {
            if (data.rows[z][x] == '#' || rnd.NextDouble() < 0.35) continue;
            var lg = new GameObject("Light"); lg.transform.SetParent(lights); lg.transform.position = grid.CellCenter(x, z) + Vector3.up * (WallH - 0.4f);
            var l = lg.AddComponent<Light>(); l.type = LightType.Point; l.range = 7f; l.shadows = LightShadows.None;
            l.color = rnd.NextDouble() < 0.5 ? new Color(1f, 0.75f, 0.45f) : new Color(0.8f, 0.2f, 0.15f);
            var f = lg.AddComponent<FlickerLight>(); f.baseIntensity = 1.2f + (float)rnd.NextDouble();
        }

        // player (camera becomes the player's eyes)
        var pl = new GameObject("Player"); pl.transform.position = player + Vector3.up * 0.05f; pl.transform.rotation = Quaternion.Euler(0, 90, 0);
        var cc = pl.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0, 0.9f, 0);
        var camGo = new GameObject("Main Camera"); camGo.tag = "MainCamera"; var cam = camGo.AddComponent<Camera>(); camGo.AddComponent<AudioListener>();
        cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.nearClipPlane = 0.05f; cam.farClipPlane = 60f; cam.fieldOfView = 70f;
        camGo.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = true;
        camGo.transform.SetParent(pl.transform); camGo.transform.localPosition = new Vector3(0, 1.6f, 0);
        pl.AddComponent<FirstPersonPlayer>(); pl.AddComponent<HeartbeatAudio>();

        // monster
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Bloodstrike.prefab");
        var m = (GameObject)PrefabUtility.InstantiatePrefab(prefab); m.name = "Bloodstrike"; m.transform.position = monster; m.transform.rotation = Quaternion.Euler(0, -90, 0);
        m.AddComponent<MonsterAI>();

        // mood: black ambient, dense fog, post-processing
        RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = new Color(0.02f, 0.02f, 0.025f);
        RenderSettings.fog = true; RenderSettings.fogMode = FogMode.ExponentialSquared; RenderSettings.fogDensity = 0.045f; RenderSettings.fogColor = new Color(0.02f, 0.015f, 0.015f);
        var vol = new GameObject("Global Volume").AddComponent<Volume>(); vol.isGlobal = true; vol.profile = MakeProfile();

        var amb = new GameObject("Ambience").AddComponent<AudioSource>(); amb.clip = Resources.Load<AudioClip>("Bloodstrike/ambience_drone"); amb.loop = true; amb.volume = 0.5f; amb.spatialBlend = 0f;
        if (amb.clip != null) amb.Play();

        EditorSceneManager.SaveScene(scene, "Assets/Scenes/HorrorLevel.unity");
        var list = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
        if (!list.Exists(x => x.path == "Assets/Scenes/HorrorLevel.unity")) { list.Add(new EditorBuildSettingsScene("Assets/Scenes/HorrorLevel.unity", true)); EditorBuildSettings.scenes = list.ToArray(); }
        Debug.Log("Built Assets/Scenes/HorrorLevel.unity");
    }

    static bool NearWalkable(string[] r, int x, int z)
    {
        for (int dz = -1; dz <= 1; dz++) for (int dx = -1; dx <= 1; dx++)
        { int a = x + dx, b = z + dz; if (b >= 0 && b < r.Length && a >= 0 && a < r[b].Length && r[b][a] != '#') return true; }
        return false;
    }

    static GameObject Cube(string n, Transform parent, Vector3 pos, Vector3 scale, Material m)
    {
        var g = GameObject.CreatePrimitive(PrimitiveType.Cube); g.name = n; g.transform.SetParent(parent); g.transform.position = pos; g.transform.localScale = scale;
        g.GetComponent<Renderer>().sharedMaterial = m; GameObjectUtility.SetStaticEditorFlags(g, StaticEditorFlags.BatchingStatic | StaticEditorFlags.ContributeGI); return g;
    }

    static Material Mat(string name, Color col, float smooth, float metal)
    {
        string p = "Assets/Art/Materials/" + name + ".mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(p);
        if (m == null) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, p); }
        var tex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/Level/" + name.Replace("Floor_", "").ToLower() + ".png");
        if (tex != null) { m.SetTexture("_BaseMap", tex); col = Color.Lerp(Color.white, col, 0.0f) * new Color(0.55f, 0.55f, 0.55f); }
        m.SetColor("_BaseColor", col); m.SetFloat("_Smoothness", smooth); m.SetFloat("_Metallic", metal); EditorUtility.SetDirty(m); return m;
    }

    static VolumeProfile MakeProfile()
    {
        string p = "Assets/Art/Materials/HorrorVolume.asset"; var prof = AssetDatabase.LoadAssetAtPath<VolumeProfile>(p);
        if (prof == null) { prof = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(prof, p); }
        prof.components.Clear();
        var v = prof.Add<Vignette>(); v.intensity.Override(0.42f); v.smoothness.Override(0.6f);
        var g = prof.Add<FilmGrain>(); g.type.Override(FilmGrainLookup.Thin2); g.intensity.Override(0.35f);
        var ca = prof.Add<ColorAdjustments>(); ca.saturation.Override(-28f); ca.postExposure.Override(-0.4f); ca.contrast.Override(15f);
        var b = prof.Add<Bloom>(); b.intensity.Override(0.5f); b.threshold.Override(1f);
        EditorUtility.SetDirty(prof); AssetDatabase.SaveAssets(); return prof;
    }
}

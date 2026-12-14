using System.Collections.Generic;
using UnityEngine;

// Pooled blood stains on the floor: drip splats, footprints, smears and the pool Bloodstrike spawns from.
// Stains are lit glossy quads (they catch highlights like the puddle), look up the BloodSurface under them,
// and age from bright wet red to dull dark brown. They never disappear; the oldest are only recycled once all slots are used.
[Unity.Scripting.LifecycleManagement.NoAutoStaticsCleanup]
public class BloodStains : MonoBehaviour
{
    const int Capacity = 900, BlobVariants = 4, TexSize = 96;
    const float DryTime = 150f;                       // seconds from fresh to fully dried (before the surface's dryRate)
    static readonly Color Fresh = new Color(0.55f, 0.012f, 0.02f), Dried = new Color(0.17f, 0.028f, 0.022f);
    static BloodStains inst;

    class Mark { public MeshRenderer r; public float born, alpha, target, rate, dry = 1f, gloss = 1f; public int variant; public bool settled; }

    Mark[] pool;
    Texture2D[] blobs;
    Material material;
    Mesh quad;
    MaterialPropertyBlock mpb;
    int next, scan;
    static readonly int BaseColor = Shader.PropertyToID("_BaseColor"), BaseMap = Shader.PropertyToID("_BaseMap"), Smoothness = Shader.PropertyToID("_Smoothness");

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void ResetStatics() => inst = null;

    public static BloodStains Get()
    {
        if (inst == null) { var go = new GameObject("BloodStains"); inst = go.AddComponent<BloodStains>(); }
        return inst;
    }

    /// <summary>Lay a stain on the floor at p. size = width in metres, stretch lengthens it along yaw, fadeIn seconds (0 = instant).</summary>
    public static void Stain(Vector3 p, float size, float alpha, float yaw = 0f, float stretch = 1f, float fadeIn = 0f)
        => Get().Place(p, size, alpha, yaw, stretch, fadeIn);

    void Awake()
    {
        inst = this;
        material = Resources.Load<Material>("BloodStain");
        if (material == null) { material = new Material(Shader.Find("Universal Render Pipeline/Lit")); Debug.LogWarning("Resources/BloodStain.mat missing; using a fallback."); }
        var prim = GameObject.CreatePrimitive(PrimitiveType.Quad); quad = prim.GetComponent<MeshFilter>().sharedMesh; Destroy(prim);
        mpb = new MaterialPropertyBlock();
        blobs = new Texture2D[BlobVariants];
        for (int v = 0; v < BlobVariants; v++) blobs[v] = MakeBlob(v);
        pool = new Mark[Capacity];
        for (int i = 0; i < Capacity; i++)
        {
            var go = new GameObject("Stain"); go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = quad;
            var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = material; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; r.enabled = false;
            pool[i] = new Mark { r = r, settled = true };
        }
    }

    void Place(Vector3 p, float size, float alpha, float yaw, float stretch, float fadeIn)
    {
        float y = p.y, vis = 1f, spread = 1f, gloss = 1f, dry = 1f;
        if (Physics.Raycast(p + Vector3.up * 0.6f, Vector3.down, out var hit, 2f, ~0, QueryTriggerInteraction.Ignore))
        {
            y = hit.point.y;
            var surf = hit.collider.GetComponentInParent<BloodSurface>();
            if (surf != null) { vis = surf.visibility; spread = surf.spread; gloss = surf.gloss; dry = surf.dryRate; }
        }
        var s = pool[next]; next = (next + 1) % Capacity;
        s.variant = Random.Range(0, BlobVariants); s.born = Time.time; s.dry = dry; s.gloss = gloss; s.settled = false;
        s.target = Mathf.Clamp01(alpha * vis); s.alpha = fadeIn > 0f ? 0f : s.target; s.rate = fadeIn > 0f ? s.target / fadeIn : 0f;
        var t = s.r.transform;
        t.SetPositionAndRotation(new Vector3(p.x, y + 0.004f + 0.00002f * (next % 100), p.z), Quaternion.Euler(90f, yaw, 0f));   // flat on the floor, long axis along yaw
        t.localScale = new Vector3(size * spread, size * spread * stretch, 1f);
        s.r.enabled = true; Refresh(s);
    }

    void Update()
    {
        if (pool == null) return;                       // script reload during Play clears non-serialized fields
        // fade-ins (e.g. the spawn pool) run every frame; ageing is spread over frames
        for (int i = 0; i < Capacity; i++)
        {
            var s = pool[i];
            if (s.rate > 0f && s.alpha < s.target) { s.alpha = Mathf.MoveTowards(s.alpha, s.target, s.rate * Time.deltaTime); Refresh(s); }
        }
        for (int n = 0; n < 60; n++)
        {
            scan = (scan + 1) % Capacity; var s = pool[scan];
            if (s.settled || !s.r.enabled) continue;
            Refresh(s);
            if ((Time.time - s.born) * s.dry >= DryTime) s.settled = true;
        }
    }

    // wet-to-dry: bright and glossy when fresh, then darker and duller
    void Refresh(Mark s)
    {
        float t = Mathf.Clamp01((Time.time - s.born) * s.dry / DryTime); t = t * t * (3f - 2f * t);
        Color c = Color.Lerp(Fresh, Dried, t); c.a = s.alpha;
        s.r.GetPropertyBlock(mpb);
        mpb.SetColor(BaseColor, c); mpb.SetTexture(BaseMap, blobs[s.variant]); mpb.SetFloat(Smoothness, Mathf.Lerp(0.95f, 0.3f, t) * Mathf.Min(1f, s.gloss));
        s.r.SetPropertyBlock(mpb);
    }

    // Irregular, soft-edged blob with a few satellite droplets, generated in code. Only alpha matters (colour is tinted per stain).
    static Texture2D MakeBlob(int seed)
    {
        var tex = new Texture2D(TexSize, TexSize, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp };
        var rnd = new System.Random(seed * 977 + 13);
        float p1 = (float)rnd.NextDouble() * 6.28f, p2 = (float)rnd.NextDouble() * 6.28f, p3 = (float)rnd.NextDouble() * 6.28f;
        var sat = new Vector3[4];
        for (int s = 0; s < sat.Length; s++) sat[s] = new Vector3((float)rnd.NextDouble() * 6.28f, 0.58f + (float)rnd.NextDouble() * 0.3f, 0.04f + (float)rnd.NextDouble() * 0.06f);
        var px = new Color32[TexSize * TexSize];
        for (int y = 0; y < TexSize; y++)
            for (int x = 0; x < TexSize; x++)
            {
                float u = (x + 0.5f) / TexSize * 2f - 1f, v = (y + 0.5f) / TexSize * 2f - 1f;
                float r = Mathf.Sqrt(u * u + v * v), th = Mathf.Atan2(v, u);
                float edge = 0.46f + 0.11f * Mathf.Sin(3f * th + p1) + 0.07f * Mathf.Sin(5f * th + p2) + 0.04f * Mathf.Sin(9f * th + p3);
                float a = Mathf.Clamp01((edge - r) / 0.07f);
                for (int s = 0; s < sat.Length; s++)
                {
                    float dx = u - Mathf.Cos(sat[s].x) * sat[s].y, dy = v - Mathf.Sin(sat[s].x) * sat[s].y;
                    a = Mathf.Max(a, Mathf.Clamp01((sat[s].z - Mathf.Sqrt(dx * dx + dy * dy)) / 0.02f));
                }
                float shade = 0.85f + 0.15f * Mathf.PerlinNoise(x * 0.12f + seed * 7f, y * 0.12f);
                px[y * TexSize + x] = new Color32((byte)(255 * shade), (byte)(255 * shade), (byte)(255 * shade), (byte)(255 * a));
            }
        tex.SetPixels32(px); tex.Apply(true);
        return tex;
    }
}

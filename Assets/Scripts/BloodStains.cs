using System.Collections.Generic;
using UnityEngine;

// Pooled blood stains painted on the floor: drip splats, footprints and the pool Bloodstrike spawns from.
// Stains never fade; the oldest are only recycled once all slots are used. Created on first use.
[Unity.Scripting.LifecycleManagement.NoAutoStaticsCleanup]
public class BloodStains : MonoBehaviour
{
    const int Capacity = 900, BlobVariants = 4, TexSize = 96;
    static BloodStains inst;

    SpriteRenderer[] pool;
    Sprite[] blobs;
    int next, order;
    readonly List<(SpriteRenderer r, float target, float rate)> fading = new List<(SpriteRenderer, float, float)>();

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void ResetStatics() => inst = null;      // survives disabled domain reload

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
        blobs = new Sprite[BlobVariants];
        for (int v = 0; v < BlobVariants; v++) blobs[v] = MakeBlob(v);
        pool = new SpriteRenderer[Capacity];
        for (int i = 0; i < Capacity; i++)
        {
            var go = new GameObject("Stain"); go.transform.SetParent(transform, false);
            var sr = go.AddComponent<SpriteRenderer>(); sr.enabled = false;
            pool[i] = sr;
        }
    }

    void Place(Vector3 p, float size, float alpha, float yaw, float stretch, float fadeIn)
    {
        var sr = pool[next]; next = (next + 1) % Capacity;
        sr.sprite = blobs[Random.Range(0, BlobVariants)];
        sr.transform.SetPositionAndRotation(new Vector3(p.x, p.y + 0.004f, p.z), Quaternion.Euler(90f, yaw, 0f));   // flat on the floor, long axis along yaw
        sr.transform.localScale = new Vector3(size, size * stretch, 1f);
        sr.sortingOrder = order = (order + 1) % 30000;
        sr.color = new Color(0.34f, 0f, 0.012f, fadeIn > 0f ? 0f : alpha);
        sr.enabled = true;
        if (fadeIn > 0f) fading.Add((sr, alpha, alpha / fadeIn));
    }

    void Update()
    {
        for (int i = fading.Count - 1; i >= 0; i--)
        {
            var (r, target, rate) = fading[i];
            var c = r.color; c.a = Mathf.MoveTowards(c.a, target, rate * Time.deltaTime); r.color = c;
            if (c.a >= target) fading.RemoveAt(i);
        }
    }

    // Irregular, soft-edged blob with a few satellite droplets, generated in code (no texture assets needed).
    static Sprite MakeBlob(int seed)
    {
        var tex = new Texture2D(TexSize, TexSize, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp };
        var rnd = new System.Random(seed * 977 + 13);
        float p1 = (float)rnd.NextDouble() * 6.28f, p2 = (float)rnd.NextDouble() * 6.28f, p3 = (float)rnd.NextDouble() * 6.28f;
        var sat = new Vector3[4];                                        // satellite droplets: angle, distance, radius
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
        return Sprite.Create(tex, new Rect(0, 0, TexSize, TexSize), new Vector2(0.5f, 0.5f), TexSize);
    }
}

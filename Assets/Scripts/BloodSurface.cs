using UnityEngine;

// Put on a floor / ground object to say how it takes blood. Stains look up the surface under them.
// No component = behaves like polished stone.
public class BloodSurface : MonoBehaviour
{
    public enum Preset { Stone, Wood, Carpet, Metal, Custom }

    [SerializeField] Preset preset = Preset.Stone;
    [Tooltip("How much of the blood shows (0 = soaks away).")] [Range(0f, 1f)] public float visibility = 0.9f;
    [Tooltip("Stain size multiplier (porous surfaces spread).")] public float spread = 1f;
    [Tooltip("Wetness shine multiplier.")] public float gloss = 1f;
    [Tooltip("Drying speed multiplier (carpet soaks and dulls fast).")] public float dryRate = 1f;

    public void ApplyPreset(Preset p) { preset = p; Apply(); }
    void OnValidate() => Apply();
    void Reset() => Apply();

    void Apply()
    {
        switch (preset)
        {
            case Preset.Stone:  visibility = 0.9f;  spread = 1f;    gloss = 1f;    dryRate = 1f;   break;
            case Preset.Wood:   visibility = 0.75f; spread = 1.1f;  gloss = 0.6f;  dryRate = 1.6f; break;
            case Preset.Carpet: visibility = 0.55f; spread = 1.35f; gloss = 0.1f;  dryRate = 3f;   break;
            case Preset.Metal:  visibility = 1f;    spread = 0.85f; gloss = 1.25f; dryRate = 0.6f; break;
        }
    }
}

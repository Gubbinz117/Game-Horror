using UnityEngine;

// Unsteady horror light: slow breathing, plus occasional rapid stutters and short blackouts.
[RequireComponent(typeof(Light))]
public class FlickerLight : MonoBehaviour
{
    public float baseIntensity = 1.5f;
    public float stutterChance = 0.15f;      // chance per second to start a stutter
    Light lt; float seed, stutterUntil, blackoutUntil;

    void Awake() { lt = GetComponent<Light>(); seed = Random.value * 100f; }

    void Update()
    {
        float t = Time.time;
        float v = 0.8f + 0.2f * Mathf.PerlinNoise(seed, t * 0.7f);
        if (t > stutterUntil && t > blackoutUntil && Random.value < stutterChance * Time.deltaTime)
        {
            if (Random.value < 0.3f) blackoutUntil = t + Random.Range(0.1f, 0.6f); else stutterUntil = t + Random.Range(0.2f, 0.8f);
        }
        if (t < stutterUntil) v *= Random.Range(0.1f, 1f);
        if (t < blackoutUntil) v = 0f;
        lt.intensity = baseIntensity * v;
    }
}

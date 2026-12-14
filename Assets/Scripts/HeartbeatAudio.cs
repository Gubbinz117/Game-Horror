using System.Collections.Generic;
using UnityEngine;

// Heartbeat that stays silent until the player first sees a monster, then follows the nearest monster's distance
// (louder + faster when close). If no monster has been seen for forgetAfter seconds it fades out and re-arms for the next sighting.
// Attach to the player. Clip: Resources/Heartbeat/heartbeat (one lub-dub).
public class HeartbeatAudio : MonoBehaviour
{
    public AudioClip clip;
    public float master = 0.9f, forgetAfter = 25f, fadeOut = 4f;
    public float seeRange = 25f, nearDist = 2f, farDist = 22f, minBpm = 55f, maxBpm = 150f, minLevel = 0.12f;

    AudioSource src; Camera cam; FirstPersonPlayer player;
    readonly List<MonsterAI> monsters = new List<MonsterAI>();
    bool armed; float lastSeenAt, gain, bpm, intensity, beatTimer, refreshAt;

    void Awake()
    {
        player = GetComponent<FirstPersonPlayer>();
        if (clip == null) clip = Resources.Load<AudioClip>("Heartbeat/heartbeat");
        src = gameObject.AddComponent<AudioSource>(); src.playOnAwake = false; src.spatialBlend = 0f; src.volume = 1f;
        bpm = minBpm;
    }

    void Update()
    {
        if (clip == null) return;
        if (cam == null) cam = player != null && player.cam != null ? player.cam : Camera.main;
        if (Time.time >= refreshAt) { refreshAt = Time.time + 2f; monsters.Clear(); monsters.AddRange(FindObjectsByType<MonsterAI>(FindObjectsSortMode.None)); }

        bool dead = player != null && player.Dead;
        if (!dead && SeesAnyMonster()) { if (!armed) { armed = true; gain = Mathf.Max(gain, 0.05f); beatTimer = 60f / bpm; } lastSeenAt = Time.time; }
        if (!armed) return;

        bool forgotten = dead || Time.time - lastSeenAt > forgetAfter;
        gain = Mathf.MoveTowards(gain, forgotten ? 0f : 1f, Time.deltaTime / (forgotten ? fadeOut : 0.6f));
        if (forgotten && gain <= 0.001f) { armed = false; gain = 0f; bpm = minBpm; return; }   // silent again; the next sighting re-arms

        float nearest = float.MaxValue;
        foreach (var m in monsters) if (m != null && m.gameObject.activeInHierarchy) nearest = Mathf.Min(nearest, Vector3.Distance(transform.position, m.transform.position));
        intensity = nearest == float.MaxValue ? 0f : 1f - Mathf.InverseLerp(nearDist, farDist, nearest);
        bpm = Mathf.MoveTowards(bpm, Mathf.Lerp(minBpm, maxBpm, intensity), 40f * Time.deltaTime);

        beatTimer += Time.deltaTime;
        if (beatTimer >= 60f / bpm) { beatTimer = 0f; src.PlayOneShot(clip, Mathf.Lerp(minLevel, 1f, intensity) * master * gain); }
    }

    bool SeesAnyMonster()
    {
        if (cam == null) return false;
        Vector3 eye = cam.transform.position;
        foreach (var m in monsters)
        {
            if (m == null || !m.gameObject.activeInHierarchy) continue;
            Vector3 p = m.transform.position + Vector3.up * 1.2f;
            if ((p - eye).sqrMagnitude > seeRange * seeRange) continue;
            Vector3 v = cam.WorldToViewportPoint(p);
            if (v.z <= 0f || v.x < 0f || v.x > 1f || v.y < 0f || v.y > 1f) continue;
            if (!Physics.Linecast(eye, p, out RaycastHit hit, ~0, QueryTriggerInteraction.Ignore) || hit.transform.IsChildOf(m.transform)) return true;
        }
        return false;
    }

    public bool Armed => armed;          // for tests
    public float Gain => gain;
    public float Bpm => bpm;
}

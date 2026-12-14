using UnityEngine;

// Plays Bloodstrike's sounds: wet steps on toe landings, breathing loop, random drips, and one-shots when
// the Animator enters Attack/Roar/Hit/Death/Spawn. Clips are loaded from Resources/Bloodstrike (Assets/Resources/Bloodstrike).
[RequireComponent(typeof(Animator))]
public class BloodstrikeAudio : MonoBehaviour
{
    [Range(0f, 1f)] public float volume = 0.8f;
    Animator anim; AudioSource loop, shot; System.Collections.Generic.List<Transform> toes = new System.Collections.Generic.List<Transform>();
    System.Collections.Generic.List<bool> landed = new System.Collections.Generic.List<bool>(); int lastState; float nextDrip;
    AudioClip[] steps, drips; AudioClip roar, hit, swing, spawn, death;
    static readonly int Atk = Animator.StringToHash("Attack"), Roa = Animator.StringToHash("Roar"), Hit = Animator.StringToHash("Hit"),
        Die = Animator.StringToHash("Death"), Spa = Animator.StringToHash("Spawn");

    AudioClip[] Load(string p, int n) { var a = new AudioClip[n]; for (int i = 0; i < n; i++) a[i] = Resources.Load<AudioClip>("Bloodstrike/" + p + i); return a; }
    void Awake()
    {
        anim = GetComponent<Animator>();
        steps = Load("step_wet_", 4); drips = Load("drip_", 4);
        roar = Resources.Load<AudioClip>("Bloodstrike/roar"); hit = Resources.Load<AudioClip>("Bloodstrike/hit");
        swing = Resources.Load<AudioClip>("Bloodstrike/attack_swing"); spawn = Resources.Load<AudioClip>("Bloodstrike/spawn"); death = Resources.Load<AudioClip>("Bloodstrike/death");
        shot = gameObject.AddComponent<AudioSource>(); shot.spatialBlend = 0.8f; shot.playOnAwake = false;
        loop = gameObject.AddComponent<AudioSource>(); loop.spatialBlend = 0.8f; loop.loop = true; loop.volume = 0.35f * volume;
        loop.clip = Resources.Load<AudioClip>("Bloodstrike/breath_loop"); loop.Play();
        foreach (var t in GetComponentsInChildren<Transform>()) if (t.name.StartsWith("Toe")) { toes.Add(t); landed.Add(false); }
        nextDrip = Time.time + Random.Range(0.5f, 2f);
    }
    void Play(AudioClip c, float v, float pitchVar = 0.08f) { if (c == null) return; shot.pitch = 1f + Random.Range(-pitchVar, pitchVar); shot.PlayOneShot(c, v * volume); }
    void Update()
    {
        var st = anim.GetCurrentAnimatorStateInfo(0); int h = st.shortNameHash;
        if (h != lastState)
        {
            lastState = h;
            if (h == Atk) Play(swing, 0.9f); else if (h == Roa) Play(roar, 1f, 0.03f); else if (h == Hit) Play(hit, 0.9f);
            else if (h == Die) Play(death, 1f, 0.02f); else if (h == Spa) Play(spawn, 1f, 0.02f);
        }
        loop.volume = Mathf.MoveTowards(loop.volume, (h == Die ? 0f : 0.35f) * volume, Time.deltaTime);
        for (int i = 0; i < toes.Count; i++) landed[i] = Step(toes[i], landed[i]);
        if (Time.time > nextDrip && h != Die && h != Spa) { Play(drips[Random.Range(0, drips.Length)], 0.25f, 0.2f); nextDrip = Time.time + Random.Range(0.6f, 2.5f); }
    }
    bool Step(Transform toe, bool wasDown)
    {
        bool down = toe.position.y - transform.position.y < 0.09f;
        if (down && !wasDown && anim.GetFloat("Speed") + Mathf.Abs(anim.GetFloat("Turn")) > 0.1f) Play(steps[Random.Range(0, steps.Length)], 0.8f, 0.12f);
        return down;
    }
}

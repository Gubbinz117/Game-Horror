using UnityEngine;

// Drives the "Drip_*" particle emitters placed at the lowest points of Bloodstrike's body.
// He makes blood continuously: heavy while the blob drains off him at the end of Spawn, then a steady random drip forever.
[RequireComponent(typeof(Animator))]
public class BloodDrips : MonoBehaviour
{
    [SerializeField] float steadyWetness = 0.4f;   // continuous blood production after the spawn drain (1 = the heavy spawn drain)
    [SerializeField] float footprintAlpha = 0.85f; // TODO: make this depend on the floor material later

    Animator animator;
    ParticleSystem[] emitters;
    float[] baseRate, seed;
    float wet;

    // blood trail: a full-strength footprint every step; the pool he spawned from stays behind as a stain
    Transform[] toes;
    bool[] toeDown;
    Vector3 lastPos, lastSmear;
    float nextSmearGap = 0.22f;
    Transform fleshBlob;                      // the flesh piece dragging underneath him
    bool poolMade;

    void Awake()
    {
        animator = GetComponent<Animator>();
        var found = new System.Collections.Generic.List<ParticleSystem>();
        foreach (var ps in GetComponentsInChildren<ParticleSystem>(true))
            if (ps.name.StartsWith("Drip_")) found.Add(ps);
        emitters = found.ToArray();
        baseRate = new float[emitters.Length]; seed = new float[emitters.Length];
        for (int i = 0; i < emitters.Length; i++)
        {
            baseRate[i] = emitters[i].emission.rateOverTimeMultiplier;
            seed[i] = Random.value * 100f;
            if (!emitters[i].isPlaying) emitters[i].Play();
            var col = emitters[i].collision; col.sendCollisionMessages = true;          // so landing drops can stain the floor
            if (emitters[i].GetComponent<DripStainer>() == null) emitters[i].gameObject.AddComponent<DripStainer>();
        }
        var tl = new System.Collections.Generic.List<Transform>();
        foreach (var t in GetComponentsInChildren<Transform>()) if (t.name == "ToeA" || t.name == "ToeB") tl.Add(t);
        toes = tl.ToArray(); toeDown = new bool[toes.Length];
        foreach (var t in GetComponentsInChildren<Transform>()) if (t.name == "Blob") fleshBlob = t;
        lastPos = transform.position;
    }

    void Update()
    {
        var st = animator.GetCurrentAnimatorStateInfo(0);
        if (st.IsName("Spawn")) wet = Mathf.Clamp01((st.normalizedTime - 0.58f) / 0.1f);     // blood starts running off him as the blob drains
        else if (st.IsName("Death")) wet = 0f;
        else wet = Mathf.MoveTowards(wet, steadyWetness, Time.deltaTime / 4f);          // settles to a steady flow, never dries out

        for (int i = 0; i < emitters.Length; i++)
        {
            // each point pulses on its own noise so drips come at random, uneven moments
            float pulse = Mathf.PerlinNoise(Time.time * 0.45f, seed[i]);
            var em = emitters[i].emission;
            em.rateOverTimeMultiplier = baseRate[i] * wet * Mathf.Lerp(0.1f, 1.8f, pulse * pulse);
        }

        UpdateTrail(st);
    }

    void UpdateTrail(AnimatorStateInfo st)
    {
        Vector3 p = transform.position;

        // the pool he spawned from stays behind as a permanent stain once the puddle mesh has drained away
        if (!poolMade && st.IsName("Spawn") && st.normalizedTime > 0.88f)
        {
            poolMade = true;
            BloodStains.Stain(new Vector3(p.x, 0f, p.z), 3.5f, 0.92f, Random.Range(0f, 360f), 1f, 1.5f);
        }

        float moved = Vector3.Distance(p, lastPos); lastPos = p;

        // the flesh piece underneath drags along the floor and smears blood: uneven spacing, width, strength and wobble
        if (poolMade && fleshBlob != null)
        {
            Vector3 b = fleshBlob.position; Vector3 delta = b - lastSmear; delta.y = 0f;
            if (delta.magnitude > nextSmearGap)
            {
                float yaw = Mathf.Atan2(delta.x, delta.z) * Mathf.Rad2Deg + Random.Range(-14f, 14f);
                Vector3 side = Vector3.Cross(Vector3.up, delta.normalized);
                float r = Random.value;
                if (r > 0.12f)                                                              // sometimes it skips: the trail breaks up
                {
                    float clump = r > 0.85f ? Random.Range(1.4f, 2.0f) : 1f;               // now and then a heavier drag
                    Vector3 at = b + side * Random.Range(-0.07f, 0.07f);
                    BloodStains.Stain(new Vector3(at.x, p.y, at.z), Random.Range(0.14f, 0.4f) * clump, Random.Range(0.35f, 0.85f), yaw, Random.Range(1.4f, 3.2f));
                    if (Random.value < 0.35f)                                               // flecks flung off to the side
                    {
                        Vector3 fl = b + side * Random.Range(-0.35f, 0.35f) + delta.normalized * Random.Range(-0.15f, 0.15f);
                        BloodStains.Stain(new Vector3(fl.x, p.y, fl.z), Random.Range(0.03f, 0.09f), Random.Range(0.5f, 0.9f), Random.Range(0f, 360f), Random.Range(0.8f, 1.5f));
                    }
                }
                lastSmear = b; nextSmearGap = Random.Range(0.1f, 0.42f);
            }
        }
        else if (fleshBlob != null) lastSmear = fleshBlob.position;

        // a footprint each time a foot lands: never quite the same twice
        for (int i = 0; i < toes.Length; i++)
        {
            bool down = toes[i].position.y - p.y < 0.05f;
            if (down && !toeDown[i] && poolMade && moved > 0.0005f && Random.value > 0.12f)
            {
                var at = toes[i].position + transform.forward * Random.Range(0.05f, 0.16f) + transform.right * Random.Range(-0.05f, 0.05f);
                float w = Random.Range(0.17f, 0.3f);
                BloodStains.Stain(new Vector3(at.x, p.y, at.z), w, footprintAlpha * Random.Range(0.45f, 1.1f), transform.eulerAngles.y + Random.Range(-16f, 16f), Random.Range(1.2f, 1.9f));
                if (Random.value < 0.2f)                                                    // a slip: a small drag mark behind the print
                    BloodStains.Stain(new Vector3(at.x, p.y, at.z) - transform.forward * 0.1f, w * 0.6f, 0.5f, transform.eulerAngles.y + Random.Range(-25f, 25f), Random.Range(2f, 3f));
            }
            toeDown[i] = down;
        }
    }
}

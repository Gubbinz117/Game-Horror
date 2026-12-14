using UnityEngine;

// Two heads, two minds. The left head tracks the target (default: the main camera / player) when it is in range;
// the right head scans on its own and only now and then glances at the target.
// Applied in LateUpdate on top of the animation, faded out during Spawn / Death and softened during attacks.
[RequireComponent(typeof(Animator))]
public class HeadLook : MonoBehaviour
{
    [SerializeField] Transform target;
    [SerializeField] float range = 14f;
    [SerializeField] float maxYaw = 60f;

    Animator animator;
    Transform headL, neckL, headR, neckR, neck1L, neck1R;
    int peekHead; float peekSide, peekUntil, peekAmt;
    float yawL, yawR, pitchR, weight = 1f;
    float glanceUntil, nextGlance;
    float seedA, seedB;

    void Awake()
    {
        animator = GetComponent<Animator>();
        foreach (var t in GetComponentsInChildren<Transform>())
        {
            if (t.name == "HeadL") headL = t; else if (t.name == "NeckL2") neckL = t;
            else if (t.name == "HeadR") headR = t; else if (t.name == "NeckR2") neckR = t;
            else if (t.name == "NeckL1") neck1L = t; else if (t.name == "NeckR1") neck1R = t;
        }
        seedA = Random.value * 50f; seedB = Random.value * 50f;
        nextGlance = Time.time + Random.Range(3f, 7f);
    }

    void LateUpdate()
    {
        if (headL == null || headR == null) return;
        if (target == null && Camera.main != null) target = Camera.main.transform;

        var st = animator.GetCurrentAnimatorStateInfo(0);
        float goal = (st.IsName("Spawn") || st.IsName("Death")) ? 0f : (st.IsName("Attack") || st.IsName("Roar") || st.IsName("Hit")) ? 0.25f : 1f;
        weight = Mathf.MoveTowards(weight, goal, 2f * Time.deltaTime);

        float toTarget = 0f; bool inRange = false;
        if (target != null)
        {
            Vector3 d = target.position - transform.position; d.y = 0f;
            inRange = d.magnitude < range && d.sqrMagnitude > 0.01f;
            if (inRange) toTarget = Mathf.Clamp(Vector3.SignedAngle(transform.forward, d, Vector3.up), -maxYaw, maxYaw);
        }

        // left head: locks on to the target, with a little restless wobble
        float wantL = inRange ? toTarget : 20f * (Mathf.PerlinNoise(Time.time * 0.25f, seedA) * 2f - 1f);
        wantL += 4f * Mathf.Sin(Time.time * 1.7f);
        yawL = Mathf.Lerp(yawL, wantL, 1f - Mathf.Exp(-4f * Time.deltaTime));

        // right head: slow independent scanning, with an occasional glance at the target
        if (Time.time > nextGlance && inRange) { glanceUntil = Time.time + Random.Range(0.8f, 1.8f); nextGlance = Time.time + Random.Range(4f, 9f); }
        bool glancing = Time.time < glanceUntil;
        float wantR = glancing ? toTarget : 50f * (Mathf.PerlinNoise(Time.time * 0.18f, seedB) * 2f - 1f);
        yawR = Mathf.Lerp(yawR, wantR, 1f - Exp(glancing ? 6f : 1.5f));
        pitchR = Mathf.Lerp(pitchR, 14f * (Mathf.PerlinNoise(Time.time * 0.3f, seedB + 9f) * 2f - 1f), 1f - Exp(2f));

        // peek: the chosen head leans out round the corner (roll about his forward axis) while the other keeps doing its own thing
        peekAmt = Mathf.MoveTowards(peekAmt, Time.time < peekUntil ? 1f : 0f, Time.deltaTime / 0.7f);
        float ease = peekAmt * peekAmt * (3f - 2f * peekAmt);
        float pyL = yawL * weight, pyR = yawR * weight;
        if (peekHead == 0) pyL = Mathf.Lerp(pyL, peekSide * 35f, ease); else pyR = Mathf.Lerp(pyR, peekSide * 35f, ease);
        if (ease > 0.001f)
        {
            Transform n1 = peekHead == 0 ? neck1L : neck1R, n2 = peekHead == 0 ? neckL : neckR;
            float lean = -peekSide * ease;                                   // +angle about forward tips the top toward his left, so negate for a right lean
            if (n1 != null) n1.rotation = Quaternion.AngleAxis(lean * 34f, transform.forward) * n1.rotation;
            if (n2 != null) n2.rotation = Quaternion.AngleAxis(lean * 18f, transform.forward) * n2.rotation;
        }
        Apply(neckL, headL, pyL, 0f);
        Apply(neckR, headR, pyR, pitchR * weight);
    }

    /// <summary>Lean one head (0 = left, 1 = right) out sideways past a corner and look round it. side +1 = to his right.</summary>
    public void Peek(int head, float side, float seconds) { peekHead = head; peekSide = side; peekUntil = Time.time + seconds; }
    public void StopPeek() { peekUntil = 0f; }

    static float Exp(float rate) => Mathf.Exp(-rate * Time.deltaTime);

    // turn about the world's up axis: the neck takes 40%, the head the remaining 60%
    void Apply(Transform neck, Transform head, float yaw, float pitch)
    {
        if (neck != null) neck.rotation = Quaternion.AngleAxis(yaw * 0.4f, Vector3.up) * neck.rotation;
        head.rotation = Quaternion.AngleAxis(yaw * 0.6f, Vector3.up) * Quaternion.AngleAxis(pitch, transform.right) * head.rotation;
    }
}

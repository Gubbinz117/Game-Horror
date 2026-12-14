using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

// Bloodstrike's brain: he doesn't announce himself.
//   Wander  - ambles between random rooms, pausing now and then.
//   Stalk   - once he notices you he walks (never runs, never roars), creeping along the path to you and stopping at every
//             corner to peer round it with ONE head (the other keeps scanning) before he steps out.
//   Chase   - only when you are close (or he is nearly on you) does he roar once, then sprint and attack.
//   Search  - lost you: walks to where he last saw you, then goes back to wandering.
// Path-finding uses the baked NavMesh; movement/turning matches the Walk/Run/Turn clips so the planted feet don't slide.
[RequireComponent(typeof(Animator))]
public class MonsterAI : MonoBehaviour
{
    public bool aiEnabled = true;
    [Header("Senses")] public float sightRange = 14f, sightHalfAngle = 85f, hearRange = 7f;
    [Header("Reveal")] public float revealRange = 6f, pounceRange = 3.5f, grabRange = 1.8f;
    [Header("Locomotion")] public float turnDegPerSec = 80f;
    public float walkMps = 0.4167f, runMps = 1.34f;       // ground speeds that match this monster's Walk / Run clips
    const float Ease = 6f;

    enum State { Wander, Idle, Stalk, Peek, Roaring, Chase, Search }
    State state = State.Wander;
    Animator anim; HeadLook heads; FirstPersonPlayer player;
    List<Vector3> path = new List<Vector3>();
    float speed, stateTimer, repathAt, attackReadyAt, hitAt = -1f, lostSightAt, nextPeekAllowed;
    Vector3 lastKnown, lastPeekCorner = new Vector3(9999, 0, 9999);
    public string Current => state.ToString();

    void Awake() { anim = GetComponent<Animator>(); heads = GetComponent<HeadLook>(); }

    bool Free()
    {
        var s = anim.GetCurrentAnimatorStateInfo(0);
        return s.IsName("Locomotion") || s.IsName("WalkBack") || s.IsName("TurnL") || s.IsName("TurnR");
    }

    // ---------- senses ----------
    Vector3 PlayerEye => player.cam != null ? player.cam.transform.position : player.transform.position + Vector3.up * 1.6f;
    float Dist => Vector3.Distance(Flat(transform.position), Flat(player.transform.position));
    static Vector3 Flat(Vector3 v) { v.y = 0; return v; }

    bool LineOfSight()
    {
        Vector3 from = transform.position + Vector3.up * 1.7f, to = PlayerEye;
        RaycastHit h;
        if (!Physics.Linecast(from, to, out h, ~0, QueryTriggerInteraction.Ignore)) return true;
        return h.collider.transform.IsChildOf(player.transform);
    }
    bool Sees()
    {
        if (Dist > sightRange) return false;
        Vector3 d = Flat(player.transform.position - transform.position);
        if (Vector3.Angle(transform.forward, d) > sightHalfAngle && Dist > 2.5f) return false;
        return LineOfSight();
    }
    bool Hears() => (player.Sprinting && Dist < hearRange) || Dist < 2.5f;

    // ---------- movement ----------
    void Stop() { speed = Mathf.MoveTowards(speed, 0f, Ease * Time.deltaTime); anim.SetFloat("Speed", speed); anim.SetFloat("Turn", Mathf.MoveTowards(anim.GetFloat("Turn"), 0f, 8f * Time.deltaTime)); }

    // walk the current path at the given Speed value (1 = walk, 2.5 = run); true when the path is finished
    bool Follow(float speedValue)
    {
        while (path.Count > 0 && Flat(path[0] - transform.position).magnitude < 0.5f) path.RemoveAt(0);
        if (path.Count == 0) { Stop(); return true; }
        if (!Free()) { Stop(); return false; }
        Vector3 d = Flat(path[0] - transform.position);
        float ang = Vector3.SignedAngle(transform.forward, d, Vector3.up);
        float rot = Mathf.Clamp(ang, -turnDegPerSec * Time.deltaTime, turnDegPerSec * Time.deltaTime);
        transform.Rotate(0f, rot, 0f, Space.World);
        bool pivot = Mathf.Abs(ang) > 35f;
        speed = Mathf.MoveTowards(speed, pivot ? 0f : speedValue, Ease * Time.deltaTime);
        anim.SetFloat("Speed", speed);
        anim.SetFloat("Turn", Mathf.MoveTowards(anim.GetFloat("Turn"), pivot ? Mathf.Sign(ang) : 0f, 8f * Time.deltaTime));
        if (!pivot && speed > 0.05f)
        {
            float mps = speed <= 1f ? speed * walkMps : Mathf.Lerp(walkMps, runMps, (speed - 1f) / 1.5f);
            transform.position += transform.forward * (mps * Time.deltaTime);
        }
        return false;
    }

    bool Repath(Vector3 to)
    {
        NavMeshHit a, b;
        if (!NavMesh.SamplePosition(transform.position, out a, 2f, NavMesh.AllAreas) || !NavMesh.SamplePosition(to, out b, 2f, NavMesh.AllAreas)) return false;
        var np = new NavMeshPath();
        if (!NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, np) || np.status == NavMeshPathStatus.PathInvalid) return false;
        path.Clear(); for (int i = 1; i < np.corners.Length; i++) path.Add(np.corners[i]);
        return true;
    }

    void Enter(State s, float timer = 0f) { state = s; stateTimer = timer; }

    // ---------- brain ----------
    void Update()
    {
        if (player == null) player = FirstPersonPlayer.Instance;
        if (!aiEnabled || player == null) return;
        if (player.Dead) { Stop(); return; }

        // flashlight dread grows as he gets close and while he's hunting
        float prox = Mathf.Clamp01(1f - Dist / 18f);
        player.fear = (state == State.Chase || state == State.Roaring) ? Mathf.Max(0.7f, prox) : (state == State.Stalk || state == State.Peek) ? Mathf.Max(0.35f, prox * 0.8f) : prox * 0.5f;

        var cur = anim.GetCurrentAnimatorStateInfo(0);
        if (cur.IsName("Spawn") || cur.IsName("Death")) { Stop(); return; }
        if (hitAt > 0f && Time.time >= hitAt) { hitAt = -1f; if (Dist < grabRange + 0.8f) player.Hurt(34f); }

        bool sees = Sees();
        if (sees) { lastKnown = player.transform.position; lostSightAt = Time.time; }

        switch (state)
        {
            case State.Wander:
                if (sees || Hears()) { Enter(State.Stalk); repathAt = 0f; break; }
                if (path.Count == 0 && !PickDestination()) { Enter(State.Idle, 2f); break; }
                if (Follow(1f)) Enter(State.Idle, Random.Range(2f, 5f));
                break;

            case State.Idle:
                Stop(); stateTimer -= Time.deltaTime;
                if (sees || Hears()) { Enter(State.Stalk); repathAt = 0f; }
                else if (stateTimer <= 0f) { path.Clear(); Enter(State.Wander); }
                break;

            case State.Stalk:
                if (CloseEnoughToReveal(sees)) { StartReveal(); break; }
                if (Time.time > repathAt) { Repath(sees ? player.transform.position : lastKnown); repathAt = Time.time + 0.7f; }
                if (!sees && Time.time - lostSightAt > 8f && Dist > 12f) { Enter(State.Search); Repath(lastKnown); break; }
                if (TryPeekAtCorner()) break;
                Follow(1f);                                    // always a slow, deliberate walk
                break;

            case State.Peek:
                Stop(); stateTimer -= Time.deltaTime;
                if (CloseEnoughToReveal(sees)) { StartReveal(); break; }
                if (stateTimer <= 0f) { nextPeekAllowed = Time.time + 1f; Enter(State.Stalk); repathAt = 0f; }
                break;

            case State.Roaring:
                Stop(); stateTimer -= Time.deltaTime;
                if (stateTimer <= 0f) { Enter(State.Chase); repathAt = 0f; }
                break;

            case State.Chase:
                UpdateChase(sees);
                break;

            case State.Search:
                if (sees || Hears()) { Enter(State.Stalk); repathAt = 0f; break; }
                if (Follow(1f)) Enter(State.Idle, 3f);
                break;
        }
    }

    bool PickDestination()
    {
        if (LevelGrid.Instance == null) return false;
        for (int i = 0; i < 12; i++)
        {
            Vector3 t = LevelGrid.Instance.RandomWalkable();
            if (Flat(t - transform.position).magnitude > 8f && Repath(t)) return true;
        }
        return false;
    }

    bool CloseEnoughToReveal(bool sees) => (sees && Dist < revealRange) || Dist < pounceRange;

    void StartReveal()
    {
        path.Clear(); anim.SetTrigger("Roar"); Enter(State.Roaring, 2.6f);
        if (heads != null) heads.StopPeek();
    }

    // at a bend in the path he stops, leans ONE head out past the corner for a look, then carries on round it
    bool TryPeekAtCorner()
    {
        if (Time.time < nextPeekAllowed || path.Count < 2 || !Free()) return false;
        Vector3 corner = path[0];
        if (Flat(corner - transform.position).magnitude > 1.3f) return false;
        if (Flat(corner - lastPeekCorner).magnitude < 1.5f) return false;
        Vector3 inDir = Flat(corner - transform.position).normalized, outDir = Flat(path[1] - corner).normalized;
        if (Vector3.Angle(inDir, outDir) < 25f) return false;
        float side = Mathf.Sign(Vector3.SignedAngle(inDir, outDir, Vector3.up));     // +1: the bend goes right
        lastPeekCorner = corner;
        if (heads != null) heads.Peek(Random.value < 0.5f ? 0 : 1, side, 2.4f);
        Enter(State.Peek, Random.Range(2.0f, 3.2f));
        return true;
    }

    void UpdateChase(bool sees)
    {
        if (Time.time - lostSightAt > 5f && Dist > 4f) { Enter(State.Search); Repath(lastKnown); return; }
        if (Dist < grabRange)
        {
            Vector3 d = Flat(player.transform.position - transform.position);
            float ang = Vector3.SignedAngle(transform.forward, d, Vector3.up);
            transform.Rotate(0f, Mathf.Clamp(ang, -turnDegPerSec * 1.5f * Time.deltaTime, turnDegPerSec * 1.5f * Time.deltaTime), 0f, Space.World);
            Stop();
            if (Mathf.Abs(ang) < 40f && Time.time >= attackReadyAt && Free()) { anim.SetTrigger("Attack"); hitAt = Time.time + 0.9f; attackReadyAt = Time.time + 2.8f; }
            return;
        }
        if (Time.time > repathAt) { Repath(sees ? player.transform.position : lastKnown); repathAt = Time.time + 0.4f; }
        Follow(2.5f);
    }
}

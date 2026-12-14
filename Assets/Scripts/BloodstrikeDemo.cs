using UnityEngine;
using UnityEngine.InputSystem;

// Test harness for the Bloodstrike Animator (new Input System).
// WASD move (relative to the camera), Shift run, Space attack, R roar, H hit, K toggle death/spawn.
[RequireComponent(typeof(Animator))]
public class BloodstrikeDemo : MonoBehaviour
{
    // Ground speeds that match the Walk / Run clips (planted feet don't slide).
    const float Ease = 6f, WalkMps = 0.4167f, RunMps = 1.34f;
    const float TurnDegPerSec = 150f;           // heavy, deliberate turning
    const float CameraFollow = 4f;

    Animator animator;
    Camera cam;
    Vector3 camOffset;
    float speed;
    bool dead;

    void Awake() => animator = GetComponent<Animator>();

    void Start()
    {
        cam = Camera.main;
        if (cam != null) camOffset = cam.transform.position - transform.position;
    }

    void Update()
    {
        var kb = Keyboard.current;
        if (kb == null) return;

        // Can he move right now? Only in Locomotion (not while spawning, dying, attacking, roaring or being hit).
        var st = animator.GetCurrentAnimatorStateInfo(0);
        bool free = !dead && st.IsName("Locomotion");

        // WASD -> direction on the ground, relative to the camera.
        Vector2 input = Vector2.zero;
        if (kb.wKey.isPressed) input.y += 1f;
        if (kb.sKey.isPressed) input.y -= 1f;
        if (kb.dKey.isPressed) input.x += 1f;
        if (kb.aKey.isPressed) input.x -= 1f;
        input = Vector2.ClampMagnitude(input, 1f);

        Vector3 dir = Vector3.zero;
        if (input.sqrMagnitude > 0.01f)
        {
            Vector3 f = cam != null ? cam.transform.forward : Vector3.forward;
            Vector3 r = cam != null ? cam.transform.right : Vector3.right;
            f.y = 0f; r.y = 0f; f.Normalize(); r.Normalize();
            dir = (f * input.y + r * input.x).normalized;
        }

        float target = (free && dir != Vector3.zero) ? (kb.leftShiftKey.isPressed ? 2.5f : 1f) : 0f;

        // Turn to face the way he wants to go; only walk once he is roughly facing it.
        float facing = 1f;
        if (free && dir != Vector3.zero)
        {
            var want = Quaternion.LookRotation(dir, Vector3.up);
            transform.rotation = Quaternion.RotateTowards(transform.rotation, want, TurnDegPerSec * Time.deltaTime);
            float angle = Vector3.Angle(transform.forward, dir);
            facing = Mathf.Clamp01(1f - (angle - 25f) / 80f);       // 1 when within 25 degrees, 0 beyond 105
            target *= facing > 0.05f ? 1f : 0f;
        }

        speed = Mathf.MoveTowards(speed, target, Ease * Time.deltaTime);
        animator.SetFloat("Speed", speed);

        if (kb.spaceKey.wasPressedThisFrame) animator.SetTrigger("Attack");
        if (kb.rKey.wasPressedThisFrame) animator.SetTrigger("Roar");
        if (kb.hKey.wasPressedThisFrame) animator.SetTrigger("Hit");
        if (kb.kKey.wasPressedThisFrame) { dead = !dead; animator.SetBool("Dead", dead); }

        if (free && speed > 0.05f)
        {
            float mps = speed <= 1f ? speed * WalkMps : Mathf.Lerp(WalkMps, RunMps, (speed - 1f) / 1.5f);
            transform.Translate(Vector3.forward * (mps * facing * Time.deltaTime), Space.Self);
        }
    }

    void LateUpdate()
    {
        if (cam == null) return;
        cam.transform.position = Vector3.Lerp(cam.transform.position, transform.position + camOffset, CameraFollow * Time.deltaTime);
    }

    void OnGUI() =>
        GUI.Label(new Rect(10, 10, 640, 24), "WASD move | Shift run | Space attack | R roar | H hit | K die/revive");
}

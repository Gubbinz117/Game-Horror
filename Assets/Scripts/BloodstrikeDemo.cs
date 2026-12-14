using UnityEngine;
using UnityEngine.InputSystem;

// Test harness for the Bloodstrike Animator (new Input System). Entity-oriented ("tank") controls:
//   W walk forward (the way HE faces) | S back up | A / D turn left / right | Shift run
//   Space attack | R roar | H hit | K die / revive
[RequireComponent(typeof(Animator))]
public class BloodstrikeDemo : MonoBehaviour
{
    // Ground speeds that match the Walk / Run clips (planted feet don't slide).
    const float Ease = 6f, WalkMps = 0.4167f, RunMps = 1.34f;
    const float TurnDegPerSec = 80f;            // matches the TurnL / TurnR pivot clips (feet shuffle around)
    const float CameraFollow = 4f;
    [SerializeField] bool followCamera = false;   // fixed camera by default so you can watch him walk up close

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
        bool free = !dead && (st.IsName("Locomotion") || st.IsName("WalkBack") || st.IsName("TurnL") || st.IsName("TurnR"));

        float turn = (kb.dKey.isPressed ? 1f : 0f) - (kb.aKey.isPressed ? 1f : 0f);
        float drive = (kb.wKey.isPressed ? 1f : 0f) - (kb.sKey.isPressed ? 1f : 0f);   // +1 forward, -1 backward
        if (!free) { turn = 0f; drive = 0f; }

        transform.Rotate(0f, turn * TurnDegPerSec * Time.deltaTime, 0f, Space.World);

        float target = drive > 0f ? (kb.leftShiftKey.isPressed ? 2.5f : 1f) : 0f;          // Speed only drives forward locomotion
        speed = Mathf.MoveTowards(speed, target, Ease * Time.deltaTime);
        animator.SetFloat("Speed", speed);
        animator.SetBool("Back", drive < 0f);             // S = the real back-step clip
        animator.SetFloat("Turn", Mathf.MoveTowards(animator.GetFloat("Turn"), turn, 8f * Time.deltaTime));   // A/D = pivot on the spot when standing still

        if (kb.spaceKey.wasPressedThisFrame) animator.SetTrigger("Attack");
        if (kb.rKey.wasPressedThisFrame) animator.SetTrigger("Roar");
        if (kb.hKey.wasPressedThisFrame) animator.SetTrigger("Hit");
        if (kb.kKey.wasPressedThisFrame) { dead = !dead; animator.SetBool("Dead", dead); }

        if (drive > 0f && speed > 0.05f)
        {
            float mps = speed <= 1f ? speed * WalkMps : Mathf.Lerp(WalkMps, RunMps, (speed - 1f) / 1.5f);
            transform.Translate(Vector3.forward * (mps * Time.deltaTime), Space.Self);
        }
        else if (drive < 0f && st.IsName("WalkBack"))
            transform.Translate(Vector3.back * (WalkMps * Time.deltaTime), Space.Self);
    }

    void LateUpdate()
    {
        if (cam == null || !followCamera) return;
        cam.transform.position = Vector3.Lerp(cam.transform.position, transform.position + camOffset, CameraFollow * Time.deltaTime);
    }

    void OnGUI() =>
        GUI.Label(new Rect(10, 10, 700, 24), "W forward | S back | A/D turn | Shift run | Space attack | R roar | H hit | K die/revive");
}

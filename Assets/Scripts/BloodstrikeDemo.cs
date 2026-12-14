using UnityEngine;
using UnityEngine.InputSystem;

// Test harness for the Bloodstrike Animator (new Input System).
// W walk, W+Shift run, Space attack, R roar, H hit, K toggle death.
[RequireComponent(typeof(Animator))]
public class BloodstrikeDemo : MonoBehaviour
{
    const float Ease = 6f, MetresPerSpeed = 1.2f;
    Animator animator;
    float speed;
    bool dead;

    void Awake() => animator = GetComponent<Animator>();

    void Update()
    {
        var kb = Keyboard.current;
        if (kb == null) return;

        float target = !kb.wKey.isPressed ? 0f : kb.leftShiftKey.isPressed ? 2.5f : 1f;
        if (dead) target = 0f;
        speed = Mathf.MoveTowards(speed, target, Ease * Time.deltaTime);
        animator.SetFloat("Speed", speed);

        if (kb.spaceKey.wasPressedThisFrame) animator.SetTrigger("Attack");
        if (kb.rKey.wasPressedThisFrame) animator.SetTrigger("Roar");
        if (kb.hKey.wasPressedThisFrame) animator.SetTrigger("Hit");
        if (kb.kKey.wasPressedThisFrame) { dead = !dead; animator.SetBool("Dead", dead); }

        if (speed > 0.05f && !dead)
            transform.Translate(Vector3.forward * (speed * MetresPerSpeed * Time.deltaTime), Space.World);
    }

    void OnGUI() =>
        GUI.Label(new Rect(10, 10, 520, 24), "W walk | W+Shift run | Space attack | R roar | H hit | K die/revive");
}

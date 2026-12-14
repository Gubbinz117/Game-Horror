using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

// First-person horror player: WASD, Shift sprint, mouse look, F flashlight (flickers when the monster is near), health.
[RequireComponent(typeof(CharacterController))]
public class FirstPersonPlayer : MonoBehaviour
{
    public static FirstPersonPlayer Instance;
    public Camera cam;
    public float walkSpeed = 1.8f, sprintSpeed = 3.2f, gravity = -20f, lookSensitivity = 0.1f;
    public float health = 100f;
    public float fear;                       // 0..1, written by MonsterAI
    public bool Dead { get; private set; }
    public bool Sprinting { get; private set; }
    public Vector3 Velocity { get; private set; }

    CharacterController cc; Light flashlight; bool lightOn = true;
    float pitch, vy, bobT;

    void Awake()
    {
        Instance = this; cc = GetComponent<CharacterController>();
        if (cam == null) cam = GetComponentInChildren<Camera>();
        if (cam == null) cam = Camera.main;
        var lg = new GameObject("Flashlight"); lg.transform.SetParent(cam.transform, false);
        flashlight = lg.AddComponent<Light>(); flashlight.type = LightType.Spot; flashlight.range = 16f; flashlight.spotAngle = 60f;
        flashlight.innerSpotAngle = 30f; flashlight.intensity = 6f; flashlight.shadows = LightShadows.Soft; flashlight.color = new Color(1f, 0.95f, 0.85f);
        Cursor.lockState = CursorLockMode.Locked;
    }

    void Update()
    {
        var kb = Keyboard.current; var ms = Mouse.current; if (kb == null || ms == null) return;
        if (Dead) { if (kb.rKey.wasPressedThisFrame) SceneManager.LoadScene(SceneManager.GetActiveScene().name); return; }

        if (kb.escapeKey.wasPressedThisFrame) Cursor.lockState = CursorLockMode.None;
        if (ms.leftButton.wasPressedThisFrame) Cursor.lockState = CursorLockMode.Locked;
        if (Cursor.lockState == CursorLockMode.Locked)
        {
            Vector2 d = ms.delta.ReadValue() * lookSensitivity;
            transform.Rotate(0f, d.x, 0f, Space.World);
            pitch = Mathf.Clamp(pitch - d.y, -80f, 80f);
        }

        float x = (kb.dKey.isPressed ? 1f : 0f) - (kb.aKey.isPressed ? 1f : 0f), z = (kb.wKey.isPressed ? 1f : 0f) - (kb.sKey.isPressed ? 1f : 0f);
        Vector3 wish = (transform.right * x + transform.forward * z); if (wish.sqrMagnitude > 1f) wish.Normalize();
        Sprinting = kb.leftShiftKey.isPressed && z > 0f;
        Vector3 v = wish * (Sprinting ? sprintSpeed : walkSpeed);
        vy = cc.isGrounded ? -1f : vy + gravity * Time.deltaTime;
        v.y = vy; cc.Move(v * Time.deltaTime); Velocity = new Vector3(v.x, 0f, v.z);

        bobT += Velocity.magnitude * Time.deltaTime * 2.2f;
        float bob = Velocity.sqrMagnitude > 0.01f ? Mathf.Sin(bobT * 2f) * 0.03f : 0f;
        cam.transform.localPosition = Vector3.Lerp(cam.transform.localPosition, new Vector3(0f, 1.6f + bob, 0f), 12f * Time.deltaTime);
        cam.transform.localRotation = Quaternion.Euler(pitch, 0f, 0f);

        if (kb.fKey.wasPressedThisFrame) lightOn = !lightOn;
        float k = 1f;
        if (fear > 0.3f && Random.value < fear * 0.5f) k = Random.Range(0.05f, 0.8f);      // dread: the beam stutters
        flashlight.enabled = lightOn; flashlight.intensity = 6f * k;
    }

    public void Hurt(float amount) { if (Dead) return; health = Mathf.Max(0f, health - amount); if (health <= 0f) { Dead = true; Cursor.lockState = CursorLockMode.None; } }

    static GUIStyle Style(TextAnchor a, int size) { var s = new GUIStyle(GUI.skin.label) { alignment = a, fontSize = size }; s.normal.textColor = new Color(0.8f, 0.05f, 0.05f); return s; }
    void OnGUI()
    {
        if (Dead)
        {
            GUI.Label(new Rect(0, Screen.height / 2 - 50, Screen.width, 60), "YOU DIED", Style(TextAnchor.MiddleCenter, 48));
            GUI.Label(new Rect(0, Screen.height / 2 + 10, Screen.width, 30), "Press R to restart", Style(TextAnchor.MiddleCenter, 20));
        }
        else if (health < 100f) GUI.Label(new Rect(14, Screen.height - 36, 200, 28), "Health " + Mathf.CeilToInt(health), Style(TextAnchor.MiddleLeft, 18));
    }
}

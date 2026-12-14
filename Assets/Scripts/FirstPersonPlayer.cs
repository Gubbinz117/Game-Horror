using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

[RequireComponent(typeof(CharacterController))]
public class FirstPersonPlayer : MonoBehaviour
{
    public static FirstPersonPlayer Instance { get; private set; }
    public Camera cam;
    public float walkSpeed = 1.8f;
    public float sprintSpeed = 3.2f;
    public float gravity = -20f;
    public float mouseSensitivity = 0.1f;
    public float headBobAmplitude = 0.03f;
    public float flashlightRange = 16f;
    public float flashlightSpotAngle = 60f;
    public float flashlightIntensity = 6f;
    public float flashlightFlickerIntensityMultiplier = 0.2f;
    public float flashlightFlickerFrequencyMultiplier = 1f;
    public float health = 100f;
    public float fear = 0f;
    public bool Dead { get; private set; }

    private CharacterController controller;
    private Vector3 moveDirection;
    private Vector3 velocity;
    private float yaw;
    private float pitch;
    private float headBob;
    private Light flashlight;
    private bool flashlightOn;

    private void Awake()
    {
        Instance = this;
        controller = GetComponent<CharacterController>();
        if (cam == null) cam = Camera.main;
        cam.transform.localPosition = new Vector3(0, 1.6f, 0);
        flashlight = cam.gameObject.AddComponent<Light>();
        flashlight.type = LightType.Spot;
        flashlight.range = flashlightRange;
        flashlight.spotAngle = flashlightSpotAngle;
        flashlight.intensity = flashlightIntensity;
        flashlight.shadows = LightShadows.Soft;
        flashlight.color = new Color(1, 0.95f, 0.85f);
        flashlightOn = true;
        Cursor.lockState = CursorLockMode.Locked;
    }

    private void Start()
    {
        cam.transform.localPosition = new Vector3(0, 1.6f, 0);
        Cursor.lockState = CursorLockMode.Locked;
    }

    private void Update()
    {
        if (Dead) return;

        if (Keyboard.current.escapeKey.wasPressedThisFrame)
        {
            Cursor.lockState = Cursor.lockState == CursorLockMode.Locked ? CursorLockMode.None : CursorLockMode.Locked;
        }

        if (Mouse.current.leftButton.wasPressedThisFrame)
        {
            Cursor.lockState = Cursor.lockState == CursorLockMode.Locked ? CursorLockMode.None : CursorLockMode.Locked;
        }

        float moveHorizontal = Keyboard.current.aKey.isPressed ? -1f : (Keyboard.current.dKey.isPressed ? 1f : 0f);
        float moveVertical = Keyboard.current.wKey.isPressed ? -1f : (Keyboard.current.sKey.isPressed ? 1f : 0f);
        moveDirection = transform.right * moveHorizontal + transform.forward * moveVertical;
        moveDirection.Normalize();

        if (Keyboard.current.leftShiftKey.isPressed)
        {
            velocity = moveDirection * sprintSpeed;
        }
        else
        {
            velocity = moveDirection * walkSpeed;
        }

        if (velocity.magnitude > 0)
        {
            headBob = Mathf.Sin(Time.time * 2) * headBobAmplitude;
            transform.localPosition = new Vector3(transform.localPosition.x, 1.6f + headBob, transform.localPosition.z);
        }
        else
        {
            transform.localPosition = new Vector3(transform.localPosition.x, 1.6f, transform.localPosition.z);
        }

        controller.Move(velocity * Time.deltaTime);

        if (controller.isGrounded)
        {
            velocity.y = 0;
        }
        else
        {
            velocity.y += gravity * Time.deltaTime;
        }

        if (flashlightOn)
        {
            if (fear > 0.3f)
            {
                flashlight.intensity *= Random.Range(0.2f, 1f);
            }
            else
            {
                flashlight.intensity = flashlightIntensity;
            }
        }

        if (Keyboard.current.fKey.wasPressedThisFrame)
        {
            flashlightOn = !flashlightOn;
            flashlight.enabled = flashlightOn;
        }
    }

    static GUIStyle RedStyle(TextAnchor a, int size)
    {
        var st = new GUIStyle(GUI.skin.label) { alignment = a, fontSize = size };
        st.normal.textColor = Color.red; return st;
    }

    private void OnGUI()
    {
        if (Dead)
        {
            GUI.Label(new Rect(Screen.width / 2 - 100, Screen.height / 2 - 20, 200, 40), "YOU DIED", RedStyle(TextAnchor.MiddleCenter, 24));
            GUI.Label(new Rect(Screen.width / 2 - 100, Screen.height / 2, 200, 20), "Press R to restart", RedStyle(TextAnchor.MiddleCenter, 18));
            if (Keyboard.current.rKey.wasPressedThisFrame)
            {
                SceneManager.LoadScene(SceneManager.GetActiveScene().name);
            }
        }

        if (health < 100)
        {
            GUI.Label(new Rect(10, Screen.height - 30, 100, 20), "Health: " + health, RedStyle(TextAnchor.UpperLeft, 18));
        }
    }

    public void Hurt(float amount)
    {
        health -= amount;
        if (health <= 0)
        {
            health = 0;
            Dead = true;
        }
    }
}

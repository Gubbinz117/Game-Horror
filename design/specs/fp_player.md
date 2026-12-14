File: Assets/Scripts/FirstPersonPlayer.cs
Purpose: first-person horror player controller (new Input System: using UnityEngine.InputSystem; Keyboard.current, Mouse.current).
[RequireComponent(typeof(CharacterController))] class FirstPersonPlayer : MonoBehaviour
- public static FirstPersonPlayer Instance (set in Awake). public Camera cam (find Camera.main in Start if null; parent it to this transform at local (0,1.6,0)).
- Move: WASD relative to facing, walk 1.8 m/s, Left Shift sprint 3.2 m/s, gravity -20. Public property bool Sprinting and Vector3 Velocity.
- Mouse look: delta * 0.1 degrees; yaw rotates this transform, pitch (clamped -80..80) rotates cam local. Lock cursor on Start; Esc unlocks, left click locks again.
- Slight head bob while walking (sin of distance travelled, 0.03 m vertical).
- Flashlight: a spot Light child of cam created in Awake (range 16, spotAngle 60, intensity 6, soft shadows, colour (1,0.95,0.85)), F toggles it. Public float fear (0..1) set by others: when fear>0.3 the flashlight intensity flickers randomly (multiply by Random.Range(0.2,1) some frames, more often as fear rises).
- Health: public float health = 100; public void Hurt(float amount); when it reaches 0 set Dead = true, disable movement; in OnGUI draw a big centred red text "YOU DIED" and a smaller "Press R to restart"; pressing R reloads the active scene (UnityEngine.SceneManagement).
- OnGUI: also draw a small red health number bottom-left only when health < 100.

using UnityEngine;
using UnityEngine.InputSystem;

namespace Lionex.Reality
{
    /// <summary>
    /// Desktop walkthrough: WASD to walk (Shift to go faster), hold right mouse to look.
    /// Eye height 1.6 m with gravity, so the walkthrough stays at human scale.
    /// Reads devices directly from the Input System, so no input-action asset is needed.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class FirstPersonController : MonoBehaviour
    {
        public float WalkSpeed = 1.6f;
        public float RunSpeed = 3.2f;
        public float LookSensitivity = 0.12f;
        public float EyeHeight = 1.6f;

        public Camera Eye { get; private set; }
        public bool InputEnabled { get; set; } = true;

        CharacterController _body;
        float _pitch;
        float _verticalVelocity;

        void Awake()
        {
            _body = GetComponent<CharacterController>();
            _body.height = EyeHeight + 0.1f;
            _body.radius = 0.25f;
            _body.center = new Vector3(0, _body.height / 2f, 0);
            Eye = GetComponentInChildren<Camera>();
            if (Eye == null)
            {
                Eye = new GameObject("Eye").AddComponent<Camera>();
                Eye.transform.SetParent(transform, false);
                Eye.gameObject.tag = "MainCamera";
                Eye.gameObject.AddComponent<AudioListener>();
            }
            Eye.transform.localPosition = new Vector3(0, EyeHeight, 0);
            Eye.nearClipPlane = 0.05f;
        }

        public void Teleport(Vector3 feetPosition, float yawDegrees)
        {
            _body.enabled = false;
            transform.SetPositionAndRotation(feetPosition, Quaternion.Euler(0, yawDegrees, 0));
            _body.enabled = true;
            _pitch = 0;
            Eye.transform.localRotation = Quaternion.identity;
        }

        void Update()
        {
            var keyboard = Keyboard.current;
            var mouse = Mouse.current;
            if (!InputEnabled || keyboard == null) return;

            if (mouse != null && mouse.rightButton.isPressed)
            {
                var delta = mouse.delta.ReadValue() * LookSensitivity;
                transform.Rotate(0, delta.x, 0, Space.World);
                _pitch = Mathf.Clamp(_pitch - delta.y, -85f, 85f);
                Eye.transform.localRotation = Quaternion.Euler(_pitch, 0, 0);
            }

            var input = Vector2.zero;
            if (keyboard.wKey.isPressed) input.y += 1;
            if (keyboard.sKey.isPressed) input.y -= 1;
            if (keyboard.dKey.isPressed) input.x += 1;
            if (keyboard.aKey.isPressed) input.x -= 1;
            var speed = keyboard.leftShiftKey.isPressed ? RunSpeed : WalkSpeed;
            var move = (transform.forward * input.y + transform.right * input.x).normalized * speed;

            _verticalVelocity = _body.isGrounded ? -0.5f : _verticalVelocity - 9.81f * Time.deltaTime;
            move.y = _verticalVelocity;
            _body.Move(move * Time.deltaTime);

            // Safety net: never fall forever if the floor is missing.
            if (transform.position.y < -20f) Teleport(Vector3.zero, transform.eulerAngles.y);
        }
    }
}

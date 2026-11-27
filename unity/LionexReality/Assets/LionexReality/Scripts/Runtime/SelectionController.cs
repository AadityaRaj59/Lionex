using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Lionex.Reality
{
    /// <summary>
    /// Desktop editing: click to select furniture, drag it across the floor, R / Shift+R to
    /// rotate 15°, Delete to remove. Changes are previewed locally while dragging and
    /// committed as ONE transform operation on release; the server's answer is then shown.
    /// </summary>
    public sealed class SelectionController : MonoBehaviour
    {
        public Camera Eye;
        public SceneBuilder Builder;
        public Func<bool> PointerOverUi = () => false;

        /// <summary>Raised when an edit should be committed (op batch built by the handle).</summary>
        public event Action<SceneObjectHandle, string> TransformFinished;
        public event Action<SceneObjectHandle> DeleteRequested;
        public event Action<SceneObjectHandle> SelectionChanged;

        public SceneObjectHandle Selected { get; private set; }

        bool _dragging;
        Vector3 _dragOffset;
        LineRenderer _outline;

        void Update()
        {
            var mouse = Mouse.current;
            var keyboard = Keyboard.current;
            if (mouse == null || keyboard == null || Eye == null || Builder == null) return;

            if (mouse.leftButton.wasPressedThisFrame && !PointerOverUi())
            {
                var ray = Eye.ScreenPointToRay(mouse.position.ReadValue());
                if (Physics.Raycast(ray, out var hit, 100f) && hit.collider.GetComponentInParent<SceneObjectHandle>() is SceneObjectHandle handle)
                {
                    Select(handle);
                    if (!handle.Data.Locked && FloorPoint(ray, out var p))
                    {
                        _dragging = true;
                        _dragOffset = handle.transform.position - p;
                    }
                }
                else
                {
                    Select(null);
                }
            }

            if (_dragging && Selected != null)
            {
                var ray = Eye.ScreenPointToRay(mouse.position.ReadValue());
                if (FloorPoint(ray, out var p))
                {
                    var target = p + _dragOffset;
                    Selected.transform.position = new Vector3(target.x, Selected.transform.position.y, target.z);
                }
                if (mouse.leftButton.wasReleasedThisFrame)
                {
                    _dragging = false;
                    TransformFinished?.Invoke(Selected, $"Moved {Selected.Data.Name} (Unity)");
                }
            }

            if (Selected != null && !Selected.Data.Locked && !_dragging)
            {
                if (keyboard.rKey.wasPressedThisFrame)
                {
                    var step = keyboard.leftShiftKey.isPressed ? -15f : 15f;
                    Selected.transform.Rotate(0, step, 0, Space.World);
                    TransformFinished?.Invoke(Selected, $"Rotated {Selected.Data.Name} (Unity)");
                }
                if (keyboard.deleteKey.wasPressedThisFrame || keyboard.backspaceKey.wasPressedThisFrame)
                    DeleteRequested?.Invoke(Selected);
            }
            if (keyboard.escapeKey.wasPressedThisFrame) Select(null);
            UpdateOutline();
        }

        bool FloorPoint(Ray ray, out Vector3 point)
        {
            var plane = new Plane(Vector3.up, Vector3.zero);
            if (plane.Raycast(ray, out var distance) && distance < 100f)
            {
                point = ray.GetPoint(distance);
                return true;
            }
            point = default;
            return false;
        }

        public void Select(SceneObjectHandle handle)
        {
            if (Selected == handle) return;
            Selected = handle;
            _dragging = false;
            SelectionChanged?.Invoke(handle);
        }

        /// <summary>Re-select by id after a rebuild (handles are recreated each revision).</summary>
        public void Reselect(string objectId)
        {
            Selected = null;
            if (objectId != null && Builder.Handles.TryGetValue(objectId, out var handle)) Selected = handle;
            SelectionChanged?.Invoke(Selected);
        }

        void UpdateOutline()
        {
            if (_outline == null)
            {
                _outline = new GameObject("Selection outline").AddComponent<LineRenderer>();
                _outline.positionCount = 5;
                _outline.loop = false;
                _outline.widthMultiplier = 0.02f;
                var unlit = Resources.Load<Material>("RealityUnlit"); // created by the setup menu; survives build stripping
                _outline.material = unlit != null ? new Material(unlit) : new Material(Shader.Find("Sprites/Default"));
                _outline.startColor = _outline.endColor = new Color(0.85f, 0.7f, 0.42f);
            }
            _outline.enabled = Selected != null;
            if (Selected == null) return;
            var b = Selected.LocalBounds;
            var t = Selected.transform;
            var y = 0.01f;
            var corners = new[]
            {
                new Vector3(b.min.x, y, b.min.z), new Vector3(b.max.x, y, b.min.z),
                new Vector3(b.max.x, y, b.max.z), new Vector3(b.min.x, y, b.max.z), new Vector3(b.min.x, y, b.min.z),
            };
            for (var i = 0; i < corners.Length; i++)
            {
                var world = t.TransformPoint(new Vector3(corners[i].x, 0, corners[i].z));
                _outline.SetPosition(i, new Vector3(world.x, y, world.z));
            }
        }
    }
}

using System.Collections.Generic;
using Lionex.Reality.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Lionex.Reality
{
    /// <summary>
    /// Creates and caches URP Lit materials from scene material definitions.
    /// Falls back to the Built-in Standard shader if URP is not active.
    /// </summary>
    public sealed class MaterialFactory
    {
        readonly Dictionary<string, Material> _cache = new Dictionary<string, Material>();
        readonly Shader _lit;
        readonly Material _template;
        readonly bool _isUrp;
        Material _default;

        public MaterialFactory()
        {
            // The template (created by "Lionex Reality ▸ Configure Project") keeps the
            // URP Lit shader and its variants in player builds; Shader.Find alone may be stripped.
            _template = Resources.Load<Material>("RealityLit");
            _lit = _template != null ? _template.shader : Shader.Find("Universal Render Pipeline/Lit");
            _isUrp = _lit != null && _lit.name.StartsWith("Universal Render Pipeline");
            if (_lit == null) _lit = Shader.Find("Standard");
        }

        public Material Default => _default ?? (_default = Create("default", new Color(0.74f, 0.74f, 0.74f), 0.7f, 0f, false));

        public Material Get(MaterialDef def)
        {
            if (def == null) return Default;
            var key = $"{def.Id}|{def.R:0.###}|{def.G:0.###}|{def.B:0.###}|{def.Roughness:0.##}|{def.Metalness:0.##}";
            if (_cache.TryGetValue(key, out var material)) return material;
            material = Create(def.Name, UnityConversions.ToColor(def, def.IsTransparent ? 0.55f : 1f),
                              (float)def.Roughness, (float)def.Metalness, def.IsTransparent);
            _cache[key] = material;
            return material;
        }

        Material Create(string name, Color color, float roughness, float metalness, bool transparent)
        {
            var material = _template != null ? new Material(_template) : new Material(_lit);
            material.name = name;
            if (_isUrp)
            {
                material.SetColor("_BaseColor", color);
                material.SetFloat("_Smoothness", 1f - roughness);
                material.SetFloat("_Metallic", metalness);
                if (transparent)
                {
                    material.SetFloat("_Surface", 1f); // Transparent
                    material.SetFloat("_Blend", 0f);   // Alpha
                    material.SetOverrideTag("RenderType", "Transparent");
                    material.SetInt("_SrcBlend", (int)BlendMode.SrcAlpha);
                    material.SetInt("_DstBlend", (int)BlendMode.OneMinusSrcAlpha);
                    material.SetInt("_ZWrite", 0);
                    material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                    material.renderQueue = (int)RenderQueue.Transparent;
                }
            }
            else
            {
                material.color = color;
                material.SetFloat("_Glossiness", 1f - roughness);
                material.SetFloat("_Metallic", metalness);
            }
            return material;
        }

        public void Clear()
        {
            foreach (var m in _cache.Values) Object.Destroy(m);
            _cache.Clear();
        }
    }
}

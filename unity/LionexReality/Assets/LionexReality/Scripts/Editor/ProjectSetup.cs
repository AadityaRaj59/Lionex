using System.IO;
using System.Linq;
using Lionex.Reality.VR;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Lionex.Reality.EditorTools
{
    /// <summary>
    /// One-click project configuration, so the repository only needs to hold scripts and
    /// the package manifest (no hand-written scene or settings YAML).
    /// Safe to run repeatedly: existing assets are reused, never overwritten.
    /// </summary>
    public static class ProjectSetup
    {
        const string Root = "Assets/LionexReality";
        const string Settings = Root + "/Settings";
        const string Resources = Root + "/Resources";
        const string ScenePath = Root + "/Scenes/Main.unity";

        [MenuItem("Lionex Reality/Configure Project")]
        public static void ConfigureProject()
        {
            Directory.CreateDirectory(Settings);
            Directory.CreateDirectory(Resources);
            Directory.CreateDirectory(Path.GetDirectoryName(ScenePath));

            var pipeline = EnsurePipeline();
            GraphicsSettings.defaultRenderPipeline = pipeline;
            var activeLevel = QualitySettings.GetQualityLevel();
            for (var level = 0; level < QualitySettings.names.Length; level++)
            {
                QualitySettings.SetQualityLevel(level, false);
                QualitySettings.renderPipeline = pipeline;
            }
            QualitySettings.SetQualityLevel(activeLevel, false);

            EnsureMaterial("RealityLit", "Universal Render Pipeline/Lit");
            EnsureMaterial("RealityUnlit", "Universal Render Pipeline/Unlit");
            EnsureLayer(SceneBuilder.FloorLayerName);

            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.productName = "Lionex Reality";
            PlayerSettings.companyName = "Lionex";

            EnsureScene();
            AssetDatabase.SaveAssets();
            Debug.Log("Lionex Reality: project configured (URP, materials, layer, Main scene, build settings).");
        }

        [MenuItem("Lionex Reality/Configure VR")]
        public static void ConfigureVr()
        {
            Directory.CreateDirectory(Resources);
            var guid = AssetDatabase.FindAssets("\"XR Origin (XR Rig)\" t:Prefab").FirstOrDefault();
            if (guid == null)
            {
                EditorUtility.DisplayDialog("Lionex Reality",
                    "Import the 'Starter Assets' sample of the XR Interaction Toolkit first " +
                    "(Window ▸ Package Manager ▸ XR Interaction Toolkit ▸ Samples), then run this again.", "OK");
                return;
            }
            var path = Resources + "/RealityVrConfig.asset";
            var config = AssetDatabase.LoadAssetAtPath<RealityVrConfig>(path);
            if (config == null)
            {
                config = ScriptableObject.CreateInstance<RealityVrConfig>();
                AssetDatabase.CreateAsset(config, path);
            }
            config.XrRigPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
            EditorUtility.SetDirty(config);
            AssetDatabase.SaveAssets();
            Debug.Log($"Lionex Reality: VR rig set to {AssetDatabase.GUIDToAssetPath(guid)}. " +
                      "Enable OpenXR and your headset's interaction profile in Project Settings ▸ XR Plug-in Management.");
        }

        static UniversalRenderPipelineAsset EnsurePipeline()
        {
            var assetPath = Settings + "/RealityURP.asset";
            var existing = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(assetPath);
            if (existing != null) return existing;
            var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
            AssetDatabase.CreateAsset(renderer, Settings + "/RealityURP_Renderer.asset");
            var pipeline = UniversalRenderPipelineAsset.Create(renderer);
            pipeline.supportsHDR = true;
            pipeline.msaaSampleCount = 4;
            pipeline.shadowDistance = 30f;
            AssetDatabase.CreateAsset(pipeline, assetPath);
            return pipeline;
        }

        static void EnsureMaterial(string name, string shaderName)
        {
            var path = $"{Resources}/{name}.mat";
            if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) return;
            var shader = Shader.Find(shaderName);
            if (shader == null)
            {
                Debug.LogError($"Lionex Reality: shader '{shaderName}' not found. Is URP installed?");
                return;
            }
            AssetDatabase.CreateAsset(new Material(shader) { name = name }, path);
        }

        static void EnsureLayer(string layerName)
        {
            var tagManager = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            var layers = tagManager.FindProperty("layers");
            for (var i = 8; i < layers.arraySize; i++)
                if (layers.GetArrayElementAtIndex(i).stringValue == layerName) return;
            for (var i = 8; i < layers.arraySize; i++)
            {
                var slot = layers.GetArrayElementAtIndex(i);
                if (!string.IsNullOrEmpty(slot.stringValue)) continue;
                slot.stringValue = layerName;
                tagManager.ApplyModifiedProperties();
                return;
            }
            Debug.LogWarning("Lionex Reality: no free user layer for " + layerName);
        }

        static void EnsureScene()
        {
            if (!File.Exists(ScenePath))
            {
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                new GameObject("Lionex Reality").AddComponent<RealityApp>();
                EditorSceneManager.SaveScene(scene, ScenePath);
            }
            var scenes = EditorBuildSettings.scenes.ToList();
            if (scenes.All(s => s.path != ScenePath))
            {
                scenes.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
                EditorBuildSettings.scenes = scenes.ToArray();
            }
        }
    }
}

using System;
using System.Reflection;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Voyage.Tests.Editor
{
    public sealed class MaterialPersistenceTests
    {
        const string FallbackPath = "Assets/TerrainSystem/Source/TerrainFallbackMaterial.mat";

        static void ApplyPalette(MeshRenderer renderer)
        {
            Type.GetType("Voyage.TerrainSystem.TerrainTileRuntime, Assembly-CSharp", true)
                .GetMethod("ApplyTerrainPalette", BindingFlags.NonPublic | BindingFlags.Static)
                .Invoke(null, new object[] { renderer });
        }

        [Test]
        public void EditModePalettePreservesAuthoredMaterial()
        {
            var root = new GameObject("Material persistence regression");
            try
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>("Assets/Resources/Prefabs/ExplorerPlayer.mat");
                Assert.That(material, Is.Not.Null);
                var renderer = root.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                ApplyPalette(renderer);
                Assert.That(renderer.sharedMaterial, Is.SameAs(material));
            }
            finally { Object.DestroyImmediate(root); }
        }

        [Test]
        public void MissingAndTransientTerrainMaterialsSurvivePrefabSerialization()
        {
            string path = "Assets/__MaterialPersistence_" + Guid.NewGuid().ToString("N") + ".prefab";
            var root = new GameObject("Terrain material regression");
            var transient = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            try
            {
                var renderer = root.AddComponent<MeshRenderer>();
                renderer.sharedMaterials = new Material[] { null, transient };
                ApplyPalette(renderer);
                var expected = AssetDatabase.LoadAssetAtPath<Material>(FallbackPath);
                Assert.That(expected, Is.Not.Null);
                foreach (var material in renderer.sharedMaterials)
                {
                    Assert.That(material, Is.SameAs(expected));
                    Assert.That(EditorUtility.IsPersistent(material), Is.True);
                }
                PrefabUtility.SaveAsPrefabAsset(root, path);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                var restored = AssetDatabase.LoadAssetAtPath<GameObject>(path).GetComponent<MeshRenderer>();
                Assert.That(restored.sharedMaterials.Length, Is.EqualTo(2));
                foreach (var material in restored.sharedMaterials)
                    Assert.That(AssetDatabase.GetAssetPath(material), Is.EqualTo(FallbackPath));
            }
            finally
            {
                Object.DestroyImmediate(root);
                Object.DestroyImmediate(transient);
                AssetDatabase.DeleteAsset(path);
            }
        }

        [Test]
        public void SceneConversionPreservesTransientMaterialPropertiesAndSharing()
        {
            var root = new GameObject("MaterialRegression_" + Guid.NewGuid().ToString("N"));
            var transient = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            string savedPath = null;
            try
            {
                Color expected = new Color(.13f, .28f, .47f, 1f);
                transient.SetColor("_BaseColor", expected);
                var first = root.AddComponent<MeshRenderer>();
                var child = new GameObject("Shared material child");
                child.transform.SetParent(root.transform);
                var second = child.AddComponent<MeshRenderer>();
                first.sharedMaterial = second.sharedMaterial = transient;
                var persist = Type.GetType("PrefabBootstrap, Assembly-CSharp-Editor", true)
                    .GetMethod("PersistMaterials", BindingFlags.NonPublic | BindingFlags.Static);
                persist.Invoke(null, new object[] { root });
                savedPath = AssetDatabase.GetAssetPath(first.sharedMaterial);
                Assert.That(savedPath, Is.Not.Empty);
                Assert.That(second.sharedMaterial, Is.SameAs(first.sharedMaterial));
                AssetDatabase.SaveAssets();
                AssetDatabase.ImportAsset(savedPath, ImportAssetOptions.ForceSynchronousImport);
                var restored = AssetDatabase.LoadAssetAtPath<Material>(savedPath);
                Assert.That(Vector4.Distance(restored.GetColor("_BaseColor"), expected), Is.LessThan(0.000001f));
                persist.Invoke(null, new object[] { root });
                Assert.That(AssetDatabase.GetAssetPath(first.sharedMaterial), Is.EqualTo(savedPath));
            }
            finally
            {
                Object.DestroyImmediate(root);
                Object.DestroyImmediate(transient);
                if (!string.IsNullOrEmpty(savedPath)) AssetDatabase.DeleteAsset(savedPath);
            }
        }

        [Test]
        public void PhoneMetalShaderCompilesAndSupportsTheActiveRenderer()
        {
            var shader = AssetDatabase.LoadAssetAtPath<Shader>("Assets/Resources/PhonePause/BrushedMetal.shader");
            Assert.That(shader, Is.Not.Null);
            var material = new Material(shader);
            try
            {
                Assert.That(material.SetPass(0), Is.True);
                Assert.That(shader.isSupported, Is.True);
                Assert.That(ShaderUtil.ShaderHasError(shader), Is.False);
            }
            finally { Object.DestroyImmediate(material); }
        }
    }
}

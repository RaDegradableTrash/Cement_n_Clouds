using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Voyage.Exploration;
using Object=UnityEngine.Object;

public static class PlayerCharacterInstaller
{
    const string Folder="Assets/Characters/Player/";
    const string Prefab="Assets/Resources/Prefabs/ExplorerPlayer.prefab";
    [MenuItem("Tools/Player Character/Install Player Only")]
    public static void Install()
    {
        if(EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode first.");
        var imported=AssetDatabase.LoadAssetAtPath<GameObject>(PlayerCharacterImport.ModelPath);
        var clips=AssetDatabase.LoadAllAssetsAtPath(PlayerCharacterImport.ModelPath).OfType<AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToDictionary(c=>c.name);
        var clothes=imported.GetComponentsInChildren<SkinnedMeshRenderer>(true).Single(r=>r.name=="Clothes");
        if(clothes.sharedMesh.blendShapeCount==0) throw new InvalidOperationException("Clothing shape key was not exported.");
        var root=PrefabUtility.LoadPrefabContents(Prefab);
        try {
            var old=root.GetComponentInChildren<Animator>();
            var controller=old.runtimeAnimatorController;
            if(controller is AnimatorOverrideController previous) controller=previous.runtimeAnimatorController;
            var overrides=new AnimatorOverrideController(controller);
            var pairs=new List<KeyValuePair<AnimationClip,AnimationClip>>();
            overrides.GetOverrides(pairs);
            for(int i=0;i<pairs.Count;i++) {
                string name=pairs[i].Key.name;
                string mapped=name.StartsWith("VOY_")?name.Substring(4):name;
                if(!clips.TryGetValue(mapped,out var replacement)) throw new InvalidOperationException("Missing player clip: "+name);
                pairs[i]=new KeyValuePair<AnimationClip,AnimationClip>(pairs[i].Key,replacement);
            }
            overrides.ApplyOverrides(pairs);
            string controllerPath=Folder+"PlayerLocomotion.overrideController";
            var saved=AssetDatabase.LoadAssetAtPath<AnimatorOverrideController>(controllerPath);
            if(saved==null) {AssetDatabase.CreateAsset(overrides,controllerPath); saved=overrides;}
            else {EditorUtility.CopySerialized(overrides,saved);Object.DestroyImmediate(overrides);}
            var model=(GameObject)PrefabUtility.InstantiatePrefab(imported,root.transform);
            model.name="Player visual";
            var skins=model.GetComponentsInChildren<SkinnedMeshRenderer>();
            var bind=new Dictionary<Transform,Matrix4x4>();
            foreach(var skin in skins) for(int i=0;i<skin.bones.Length;i++)
                if(!bind.ContainsKey(skin.bones[i])) bind.Add(skin.bones[i],skin.transform.localToWorldMatrix*skin.sharedMesh.bindposes[i].inverse);
            int Depth(Transform t){int n=0;while(t.parent){n++;t=t.parent;}return n;}
            foreach(var pair in bind.OrderBy(p=>Depth(p.Key))) {
                var m=pair.Key.parent.worldToLocalMatrix*pair.Value;
                pair.Key.SetLocalPositionAndRotation(m.GetColumn(3),m.rotation);pair.Key.localScale=m.lossyScale;
            }
            var bones=model.GetComponentsInChildren<Transform>();
            var foot=bones.Single(t=>t.name=="Foot.R");var toe=bones.Single(t=>t.name=="Toe.R");
            var forward=Vector3.ProjectOnPlane(toe.position-foot.position,Vector3.up);
            if(forward.sqrMagnitude<1e-8f) throw new InvalidOperationException("Invalid foot direction.");
            model.transform.rotation=Quaternion.FromToRotation(forward.normalized,Vector3.forward)*model.transform.rotation;
            PlayerSurfaceImport.Apply(model);
            Bounds bounds=BoundsOf(skins);
            model.transform.localScale*=root.GetComponent<CharacterController>().height/bounds.size.y;
            bounds=BoundsOf(skins);model.transform.position-=new Vector3(bounds.center.x,bounds.min.y,bounds.center.z);
            foreach(var skin in skins) {
                string key=skin.name.StartsWith("Hair")?skin.name:skin.name=="Clothes"?"Clothes":"Skin";
                string path=Folder+key+".mat";
                var material=AssetDatabase.LoadAssetAtPath<Material>(path);
                // Refreshing the rig must preserve the player's reviewed materials.
                if(material!=null) {
                    skin.sharedMaterials=skin.sharedMaterials.Select(_=>material).ToArray();
                    continue;
                }
                var shader=Shader.Find(key.StartsWith("Hair")?"Character/Player Hair Gradient":key=="Skin"?"Voyage/Character/Layered":"Universal Render Pipeline/Lit");
                if(shader==null)throw new InvalidOperationException("Missing shader.");
                if(material==null){material=new Material(shader);AssetDatabase.CreateAsset(material,path);}
                material.shader=shader;
                if(key.StartsWith("Hair")) {
                    material.SetColor("_TopColor",new Color(.24f,.49f,.66f));material.SetColor("_BottomColor",new Color(.025f,.12f,.23f));
                    Vector3 axis=skin.transform.localToWorldMatrix.transpose.MultiplyVector(Vector3.up).normalized;
                    var heights=skin.sharedMesh.vertices.Select(v=>Vector3.Dot(v,axis)).ToArray();
                    material.SetVector("_GradientAxis",axis);material.SetFloat("_MinHeight",heights.Min());material.SetFloat("_MaxHeight",heights.Max());
                } else {
                    Color tint=key=="Clothes"?new Color(.075f,.085f,.105f):new Color(.98f,.92f,.89f);
                    material.SetColor("_BaseColor",tint);material.SetColor("_Color",tint);
                    material.SetFloat("_Smoothness",.12f);
                    if(key=="Skin") {
                        material.SetFloat("_PlayerSkinLighting",1);
                        material.EnableKeyword("_PLAYER_SKIN_LIGHTING");
                    }
                }
                EditorUtility.SetDirty(material);skin.sharedMaterials=skin.sharedMaterials.Select(_=>material).ToArray();
            }
            var animator=model.GetComponent<Animator>();animator.runtimeAnimatorController=saved;animator.applyRootMotion=false;
            root.GetComponent<CharacterLocomotionAnimator>().animator=animator;
            root.GetComponent<CharacterGrounding>().animator=animator;
            Object.DestroyImmediate(old.gameObject);
            PrefabUtility.SaveAsPrefabAsset(root,Prefab);
            AssetDatabase.SaveAssets();
            File.WriteAllText("Logs/PlayerCharacterInstalled.txt",$"Player only. Overrides={pairs.Count}. Meshes={skins.Length}. Height={BoundsOf(skins).size.y}. NPC untouched.\n");
            Selection.activeObject=AssetDatabase.LoadAssetAtPath<GameObject>(Prefab);
            Debug.Log("Player character installed; NPC was not modified.");
        } finally {PrefabUtility.UnloadPrefabContents(root);}
    }
    public static Bounds BoundsOf(SkinnedMeshRenderer[] skins) {
        Bounds b=default;bool first=true;
        foreach(var skin in skins)foreach(var v in skin.sharedMesh.vertices){var p=skin.transform.TransformPoint(v);if(first){b=new Bounds(p,Vector3.zero);first=false;}else b.Encapsulate(p);}return b;
    }
}

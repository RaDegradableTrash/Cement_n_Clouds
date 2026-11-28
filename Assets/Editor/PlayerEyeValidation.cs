using System;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using Voyage.Exploration;
using Object = UnityEngine.Object;

public static class PlayerEyeValidation
{
    public static void Validate()
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab");
        var player = Object.Instantiate(prefab);
        var cameraObject = new GameObject("Eye validation camera");
        try
        {
            var control = player.GetComponent<PlayerEyeController>();
            Require(control != null, "Player eye controller missing");
            var importedModel=AssetDatabase.LoadAssetAtPath<GameObject>(UpdatedPlayerCharacterImport.ModelPath);
            foreach(var hair in player.GetComponentsInChildren<SkinnedMeshRenderer>().Where(r=>r.name.StartsWith("Hair")))
            {
                var authored=importedModel.GetComponentsInChildren<SkinnedMeshRenderer>().Single(r=>r.name==hair.name);
                Require(hair.sharedMesh.vertices.SequenceEqual(authored.sharedMesh.vertices), "Outdated hair mesh: "+hair.name);
            }
            control.targetCamera = cameraObject.AddComponent<Camera>();
            control.blinkInterval = new Vector2(.5f, .5f);
            var flags = BindingFlags.Instance | BindingFlags.NonPublic;
            typeof(PlayerEyeController).GetMethod("Awake", flags).Invoke(control, null);
            var step = typeof(PlayerEyeController).GetMethod("Advance", flags);
            var animator = player.GetComponentInChildren<Animator>();
            var clips = animator.runtimeAnimatorController.animationClips;
            var walk = clips.First(c => c.name == "Walk");
            var idle = clips.First(c => c.name == "Idle");
            var run = clips.First(c => c.name == "Run");
            foreach (var clip in clips)
                Require(!AnimationUtility.GetCurveBindings(clip).Any(b =>
                    new[] { "EyeLeft", "EyeRight", "UpperLidLine", "Eyebrows" }.Contains(b.path.Split('/').Last())),
                    "Body animation still controls face: " + clip.name);
            int tick = 0;
            void Tick(float angle, float elevation = 0)
            {
                // Restart locomotion every 5 frames, well before any authored blink frame.
                var clip = (tick / 5) % 3 == 0 ? walk : (tick / 5) % 3 == 1 ? idle : run;
                clip.SampleAnimation(animator.gameObject, (tick % 5) / 60f);
                cameraObject.transform.position = control.head.position +
                    (Quaternion.AngleAxis(angle, player.transform.up) * player.transform.forward * Mathf.Cos(elevation*Mathf.Deg2Rad)
                    + player.transform.up * Mathf.Sin(elevation*Mathf.Deg2Rad)) * 5;
                step.Invoke(control, new object[] { 1f / 60 });
                foreach (var target in control.blinkTargets)
                {
                    Require(target.index >= 0, "Missing blink shape: " + target.shapeName);
                    float weight = target.renderer.GetBlendShapeWeight(target.index);
                    Require(weight >= 0 && weight <= 100, "Invalid blink weight");
                }
                tick++;
            }
            for (int i = 0; i < 20; i++) Tick(0);
            Require(!control.IsTracking && control.PendingTracking, "Tracking enabled before blink completed");
            for (int i = 0; i < 40; i++) Tick(0);
            Require(control.IsTracking && control.CompletedBlinks == 1, "Tracking did not enable after independent blink");
            int before = control.CompletedBlinks;
            Tick(100);
            Require(control.IsTracking && !control.PendingTracking, "Tracking disabled before blink");
            for (int i = 0; i < 60; i++) Tick(100);
            Require(!control.IsTracking && control.CompletedBlinks > before, "Tracking did not disable after blink");
            for (int i = 0; i < 180; i++) Tick(20);
            Require(control.IsTracking && control.CompletedBlinks >= 5, "Locomotion restarts starved blinking");
            Require(control.eyes.All(e => Quaternion.Angle(e.restRotation, e.pivot.localRotation) < .001f), "Eye sockets rotated");
            Require(control.eyes.All(e => Vector3.Distance(e.restPosition, e.pivot.localPosition) < .00001f), "Eye sockets translated");
            Require(control.eyes.All(e => e.renderer != null && e.gazeShapes.All(i=>i>=0)), "Translation shapes missing");
            while (control.BlinkWeight > 0) Tick(20);
            Require(control.eyes.All(e => e.renderer.GetBlendShapeWeight(e.gazeShapes[0]) > 1), "Iris never moved toward camera");
            var views = new[] { new Vector2(20,0), new Vector2(-20,0), new Vector2(0,20), new Vector2(0,-20) };
            for(int direction=0; direction<views.Length; direction++)
            {
                var view=views[direction];
                for(int frame=0; frame<100; frame++) Tick(view.x,view.y);
                while(control.BlinkWeight>0) Tick(view.x,view.y);
                Require(control.IsTracking, "Lost tracking inside the viewing cone");
                Require(control.eyes.All(e=>e.renderer.GetBlendShapeWeight(e.gazeShapes[direction])>10),
                    "Iris failed to follow camera direction " + direction);
                Require(control.eyes.All(e=>Quaternion.Angle(e.restRotation,e.pivot.localRotation)<.001f), "Rotation returned");
            }
            foreach(var eye in control.eyes)
            {
                var mesh=eye.renderer.sharedMesh;
                Require(eye.socketRadius.x>eye.socketRadius.y*1.2f,"Socket is not a horizontal oval");
                var moving=Enumerable.Range(0,mesh.vertexCount).ToArray();
                var basis=mesh.vertices;
                var originalMesh=AssetDatabase.LoadAssetAtPath<Mesh>("Assets/PlayerCharacter/"+eye.renderer.name+"Gaze.asset");
                Require(basis.SequenceEqual(originalMesh.vertices), "Authored eye geometry changed");
                Require(eye.renderer.sharedMaterials.All(m=>m.GetColor("_BaseColor").b>m.GetColor("_BaseColor").r*1.5f), "Eye material lost its blue color");
                var authoredEye=importedModel.GetComponentsInChildren<SkinnedMeshRenderer>().Single(r=>r.name==eye.renderer.name);
                for(int slot=0;slot<eye.renderer.sharedMaterials.Length;slot++)
                {
                    var importedMaterial=authoredEye.sharedMaterials[slot];
                    var expected=importedMaterial.HasProperty("_BaseColor")?importedMaterial.GetColor("_BaseColor"):importedMaterial.color;
                    Require(eye.renderer.sharedMaterials[slot].GetColor("_BaseColor")==expected, "Eye color differs from latest export");
                }
                // Eye vertices are rigidly skinned to the gaze pivot. After sampling
                // locomotion, mesh-local positions must use its bind pose, not the
                // animated pivot inverse (which would omit skin deformation).
                Require(eye.renderer.bones.Length==1 && eye.renderer.bones[0]==eye.pivot,"Eye head attachment changed");
                var toSocket=mesh.bindposes[0];
                var directions=eye.gazeShapes.Select(index=>
                { var delta=new Vector3[mesh.vertexCount]; mesh.GetBlendShapeFrameVertices(index,0,delta,null,null); return delta; }).ToArray();
                for(int angle=0;angle<360;angle+=5)
                {
                    float x=Mathf.Cos(angle*Mathf.Deg2Rad),y=Mathf.Sin(angle*Mathf.Deg2Rad);
                    foreach(int vertex in moving)
                    {
                        Vector2 p=toSocket.MultiplyPoint3x4(basis[vertex]+directions[x>=0?0:1][vertex]*Mathf.Abs(x)+
                            directions[y>=0?2:3][vertex]*Mathf.Abs(y));
                        p-=eye.socketCenter;
                        Require(p.x*p.x/(eye.socketRadius.x*eye.socketRadius.x)+p.y*p.y/(eye.socketRadius.y*eye.socketRadius.y)<1,
                            "Iris escaped eyelid socket");
                    }
                }
                foreach(int shape in eye.gazeShapes)
                {
                    var delta=new Vector3[mesh.vertexCount];
                    mesh.GetBlendShapeFrameVertices(shape,0,delta,null,null);
                    Require(delta[0].sqrMagnitude>1e-10f && delta.All(v=>(v-delta[0]).sqrMagnitude<1e-12f), "Eye layers do not translate together");
                }
            }
            Debug.Log("PLAYER_EYE_VALIDATION_OK: repeated locomotion restarts, independent blinks, delayed cone toggles, bounded gaze");
        }
        finally { Object.DestroyImmediate(player); Object.DestroyImmediate(cameraObject); }
    }

    static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
}

using System.Linq;
using UnityEditor;
using UnityEngine;

public class PlayerCharacterPreview : EditorWindow
{
    static double exitDeadline;
    [MenuItem("Tools/Player Character/Review In Game - Front Daylight")]
    static void FrontDaylight()
    {
        var session = Voyage.Exploration.ExplorationSession.Instance;
        if (!EditorApplication.isPlaying || session == null || !session.OnFoot || session.Explorer.ControlLocked) return;
        var follow = Object.FindAnyObjectByType<FollowCamera>();
        if (follow != null) follow.SetDismountView(true, session.Explorer.transform.eulerAngles.y + 180);
        var day = Object.FindAnyObjectByType<Voyage.Lighting.DayNightSystem>();
        if (day != null) { day.timeScale = 0; day.SetTime(12); }
    }
    [MenuItem("Tools/Player Character/Review In Game - Stop and Exit")]
    static void ReviewInGame()
    {
        if (!EditorApplication.isPlaying) { Debug.LogWarning("Start Play mode before reviewing the player in game."); return; }
        exitDeadline = EditorApplication.timeSinceStartup + 10;
        EditorApplication.update -= StopAndExit;
        EditorApplication.update += StopAndExit;
    }
    static void StopAndExit()
    {
        var session = Voyage.Exploration.ExplorationSession.Instance;
        if (!EditorApplication.isPlaying || EditorApplication.timeSinceStartup > exitDeadline || (session != null && session.OnFoot))
        {
            EditorApplication.update -= StopAndExit;
            return;
        }
        var car = DrivingCore.Instance != null ? DrivingCore.Instance.Player : null;
        var body = car != null ? car.GetComponent<Rigidbody>() : null;
        if (body != null && !body.isKinematic) { body.linearVelocity = Vector3.zero; body.angularVelocity = Vector3.zero; }
        if (session != null && session.ExitVehicle())
        {
            EditorApplication.update -= StopAndExit;
            Selection.activeGameObject = session.Explorer.gameObject;
            Debug.Log("Player review: exited through the normal dismount path. Runtime changes only.");
        }
    }
    PreviewRenderUtility preview;
    GameObject root, model;
    AnimationClip[] clips;
    int action;
    float time, yaw=20;
    bool playing;
    bool unlitCheck;
    bool frontFacesOnly;
    bool normalCheck;
    Material normalMaterial;
    bool gradientCheck;
    Material[][] gradientMaterials;
    bool hairShadows=true;
    UnityEngine.Rendering.ShadowCastingMode[] originalShadowModes;
    Renderer[] renderers;
    Material[][] originalMaterials;
    Material[] checkMaterials;
    double last;
    [MenuItem("Tools/Player Character/Review Player Animation")]
    static void Open(){GetWindow<PlayerCharacterPreview>("Player Review").Show();}
    void OnEnable(){EditorApplication.update+=Tick;}
    void OnDisable(){EditorApplication.update-=Tick;preview?.Cleanup();preview=null;if(checkMaterials!=null)foreach(var m in checkMaterials)DestroyImmediate(m);if(normalMaterial!=null)DestroyImmediate(normalMaterial);if(gradientMaterials!=null)foreach(var row in gradientMaterials)foreach(var m in row)DestroyImmediate(m);}
    void Tick(){double now=EditorApplication.timeSinceStartup;if(playing && clips!=null){time+=(float)(now-last);if(time>clips[action].length)time=0;Repaint();}last=now;}
    void Load(){
        preview=new PreviewRenderUtility();
        root=(GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/Prefabs/ExplorerPlayer.prefab"));
        foreach(var behaviour in root.GetComponentsInChildren<MonoBehaviour>()) behaviour.enabled=false;
        foreach(var collider in root.GetComponentsInChildren<Collider>())collider.enabled=false;
        var animator=root.GetComponentInChildren<Animator>();animator.enabled=false;model=animator.gameObject;
        preview.AddSingleGO(root);
        renderers=root.GetComponentsInChildren<Renderer>();
        originalShadowModes=renderers.Select(r=>r.shadowCastingMode).ToArray();
        originalMaterials=renderers.Select(r=>r.sharedMaterials).ToArray();
        checkMaterials=renderers.Select(r=>{
            var m=new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            m.SetColor("_BaseColor",r.name=="Hair_Front"?new Color(.3f,.75f,.9f):r.name=="Hair_Back"?new Color(.25f,.45f,.8f):new Color(.65f,.65f,.65f));
            m.SetFloat("_Cull",0);return m;
        }).ToArray();
        normalMaterial=new Material(Shader.Find("Hidden/Player Normal Check"));
        gradientMaterials=originalMaterials.Select(row=>row.Select(source=>{
            var material=new Material(source);material.shader=Shader.Find("Hidden/Player Normal Check");
            material.SetFloat("_GradientOnly",source.HasProperty("_GradientAxis")?1:0);return material;
        }).ToArray()).ToArray();
        ApplyCheckMaterials();
        clips=AssetDatabase.LoadAllAssetsAtPath(PlayerCharacterImport.ModelPath).OfType<AnimationClip>().Where(c=>new[]{"Idle","Walk","Run","JumpAirLoop"}.Contains(c.name)).OrderBy(c=>c.name).ToArray();
        preview.camera.nearClipPlane=.01f;preview.camera.farClipPlane=100;
        preview.camera.fieldOfView=32;
        preview.lights[0].intensity=2.2f;preview.lights[0].transform.rotation=Quaternion.Euler(35,155,0);
        preview.lights[1].intensity=1.2f;preview.lights[1].transform.rotation=Quaternion.Euler(30,-40,0);
        preview.ambientColor=new Color(.35f,.35f,.35f);
    }
    void ApplyCheckMaterials(){
        for(int i=0;i<renderers.Length;i++){
            if(renderers[i].name.StartsWith("Hair"))renderers[i].shadowCastingMode=hairShadows?originalShadowModes[i]:UnityEngine.Rendering.ShadowCastingMode.Off;
            checkMaterials[i].SetFloat("_Cull",frontFacesOnly?2:0);
            renderers[i].sharedMaterials=gradientCheck?gradientMaterials[i]:normalCheck?originalMaterials[i].Select(_=>normalMaterial).ToArray():unlitCheck?originalMaterials[i].Select(_=>checkMaterials[i]).ToArray():originalMaterials[i];
        }
    }
    void OnGUI(){
        if(preview==null)Load();
        int next=GUILayout.Toolbar(action,clips.Select(c=>c.name).ToArray());if(next!=action){action=next;time=0;}
        time=EditorGUILayout.Slider("Time",time,0,clips[action].length);
        yaw=EditorGUILayout.Slider("View angle",yaw,-180,180);
        playing=EditorGUILayout.Toggle("Play",playing);
        bool nextCheck=EditorGUILayout.Toggle("Unlit geometry check",unlitCheck);
        if(nextCheck!=unlitCheck){unlitCheck=nextCheck;ApplyCheckMaterials();}
        bool nextFrontFaces=EditorGUILayout.Toggle("Check front faces only",frontFacesOnly);
        if(nextFrontFaces!=frontFacesOnly){frontFacesOnly=nextFrontFaces;foreach(var material in checkMaterials)material.SetFloat("_Cull",frontFacesOnly?2:0);}
        bool nextNormals=EditorGUILayout.Toggle("World normals check",normalCheck);
        if(nextNormals!=normalCheck){normalCheck=nextNormals;ApplyCheckMaterials();}
        bool nextHairShadows=EditorGUILayout.Toggle("Hair casts shadows",hairShadows);
        if(nextHairShadows!=hairShadows){hairShadows=nextHairShadows;for(int i=0;i<renderers.Length;i++)if(renderers[i].name.StartsWith("Hair"))renderers[i].shadowCastingMode=hairShadows?originalShadowModes[i]:UnityEngine.Rendering.ShadowCastingMode.Off;}
        bool nextGradient=EditorGUILayout.Toggle("Hair gradient only",gradientCheck);
        if(nextGradient!=gradientCheck){gradientCheck=nextGradient;ApplyCheckMaterials();}
        if(Event.current.type!=EventType.Repaint)return;
        clips[action].SampleAnimation(model,time);
        Rect r=new Rect(0,190,position.width,position.height-190);
        preview.BeginPreview(r,GUIStyle.none);
        var target=Vector3.up*1.6f;
        preview.camera.transform.position=target+Quaternion.Euler(8,yaw,0)*new Vector3(0,0,7.2f);
        preview.camera.transform.LookAt(target);
        preview.Render(true);GUI.DrawTexture(r,preview.EndPreview(),ScaleMode.StretchToFill,false);
    }
}

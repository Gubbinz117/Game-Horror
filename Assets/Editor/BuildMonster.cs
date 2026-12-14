using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

// Turns a rigged creature FBX (tools/rig_creature.py) into a ready prefab:
//   BuildMonster.Build("Hookcoil", 0.5f, 1.6f)  ->  Assets/Animation/Hookcoil.controller + Assets/Prefabs/Hookcoil.prefab
// The controller is a copy of Bloodstrike's (same params/states), with each state's clip swapped for this model's clip of the same name.
public static class BuildMonster
{
    public static string Build(string name, float walkMps, float runMps)
    {
        string low = name.ToLower(), dir = "Assets/Art/Models/" + low, fbx = dir + "/" + low + "_rigged.fbx";
        var log = new System.Text.StringBuilder();
        AssetDatabase.ImportAsset(fbx, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
        var imp = (ModelImporter)AssetImporter.GetAtPath(fbx);
        imp.animationType = ModelImporterAnimationType.Generic; imp.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel; imp.isReadable = true;
        imp.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
        var clips = imp.defaultClipAnimations;
        foreach (var c in clips)
        {
            c.name = c.name.Replace("Armature|", ""); bool loop = c.name == "Idle" || c.name == "Walk" || c.name == "Run" || c.name == "WalkBack" || c.name == "TurnL" || c.name == "TurnR";
            c.loopTime = loop; c.loopPose = loop;
        }
        imp.clipAnimations = clips; imp.SaveAndReimport();

        // textures + material
        string texDir = "Assets/Art/Textures/" + low; Directory.CreateDirectory(Path.Combine(Application.dataPath, "../" + texDir));
        imp.ExtractTextures(texDir); AssetDatabase.Refresh();
        var texs = AssetDatabase.FindAssets("t:Texture2D", new[] { texDir }).Select(g => AssetDatabase.GUIDToAssetPath(g)).ToList();
        string basePath = texs.FirstOrDefault(t => t.Contains("basecolor")) ?? texs.FirstOrDefault(), normPath = texs.FirstOrDefault(t => t.Contains("normal"));
        Texture2D tex = basePath != null ? AssetDatabase.LoadAssetAtPath<Texture2D>(basePath) : null;
        if (normPath != null) { var ti = (TextureImporter)AssetImporter.GetAtPath(normPath); if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; ti.SaveAndReimport(); } }
        string matPath = "Assets/Art/Materials/" + name + ".mat"; var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
        if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(mat, matPath); }
        if (tex != null) mat.SetTexture("_BaseMap", tex); if (normPath != null) { mat.SetTexture("_BumpMap", AssetDatabase.LoadAssetAtPath<Texture2D>(normPath)); mat.EnableKeyword("_NORMALMAP"); } mat.SetColor("_BaseColor", Color.white); mat.SetFloat("_Smoothness", 0.45f);
        EditorUtility.SetDirty(mat); log.AppendLine("texture: " + (tex != null ? tex.name : "NONE (embedded texture not found)"));

        // controller: copy Bloodstrike's, swap in this model's clips
        string ctrlPath = "Assets/Animation/" + name + ".controller";
        AssetDatabase.DeleteAsset(ctrlPath); // (blocked in some setups; ignore failure)
        if (AssetDatabase.LoadAssetAtPath<AnimatorController>(ctrlPath) == null) AssetDatabase.CopyAsset("Assets/Animation/Bloodstrike.controller", ctrlPath);
        var ctrl = AssetDatabase.LoadAssetAtPath<AnimatorController>(ctrlPath);
        var clipByName = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview")).ToDictionary(c => c.name, c => c);
        log.AppendLine("clips: " + string.Join(",", clipByName.Keys.OrderBy(k => k)));
        foreach (var st in ctrl.layers[0].stateMachine.states)
        {
            var s = st.state;
            if (s.motion is BlendTree bt)
            {
                var ch = bt.children;
                for (int i = 0; i < ch.Length; i++) { var old = ch[i].motion; AnimationClip nc; if (old != null && clipByName.TryGetValue(old.name, out nc)) ch[i].motion = nc; }
                bt.children = ch;
            }
            else { AnimationClip nc; if (clipByName.TryGetValue(s.name, out nc)) s.motion = nc; else log.AppendLine("no clip for state " + s.name); }
        }
        EditorUtility.SetDirty(ctrl);

        // prefab
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(fbx); var go = (GameObject)PrefabUtility.InstantiatePrefab(model); go.name = name;
        var anim = go.GetComponent<Animator>() ?? go.AddComponent<Animator>();
        anim.runtimeAnimatorController = ctrl; anim.avatar = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<Avatar>().FirstOrDefault(); anim.applyRootMotion = false;
        foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { r.sharedMaterial = mat; r.updateWhenOffscreen = true; }
        go.AddComponent<BloodstrikeAudio>();
        var ai = go.AddComponent<MonsterAI>(); ai.walkMps = walkMps; ai.runMps = runMps;
        string prefabPath = "Assets/Prefabs/" + name + ".prefab"; PrefabUtility.SaveAsPrefabAsset(go, prefabPath); Object.DestroyImmediate(go);
        AssetDatabase.SaveAssets();
        log.AppendLine("prefab: " + prefabPath);
        return log.ToString();
    }
}

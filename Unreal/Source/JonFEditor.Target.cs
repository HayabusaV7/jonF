using UnrealBuildTool;
public class JonFEditorTarget : TargetRules
{
	public JonFEditorTarget(TargetInfo Target) : base(Target) { Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.V7; IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8; ExtraModuleNames.Add("JonF"); }
}

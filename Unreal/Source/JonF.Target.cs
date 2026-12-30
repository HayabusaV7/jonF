using UnrealBuildTool;
public class JonFTarget : TargetRules
{
	public JonFTarget(TargetInfo Target) : base(Target) { Type = TargetType.Game; DefaultBuildSettings = BuildSettingsVersion.V7; IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8; ExtraModuleNames.Add("JonF"); }
}

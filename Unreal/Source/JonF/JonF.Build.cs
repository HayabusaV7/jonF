using UnrealBuildTool;
public class JonF : ModuleRules
{
	public JonF(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.NoPCHs;            // the shared header file is 2.4 GB, and the project sits on a slow USB drive
		bUseUnity = false;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "ProceduralMeshComponent", "Json", "PhysicsCore", "RenderCore", "RHI" });
	}
}

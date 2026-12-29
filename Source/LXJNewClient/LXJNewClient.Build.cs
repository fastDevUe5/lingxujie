using UnrealBuildTool;

// New-client prototype module (LXJ-692). Isolated from the legacy LingXuJie gameplay classes:
// this module must not depend on, include or reference any LXJ* legacy class or /Game/Replica content.
public class LXJNewClient : ModuleRules
{
	public LXJNewClient(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		// Headers live flat in the module root so short includes work like the main game module.
		PublicIncludePaths.Add(ModuleDirectory);

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"UMG",
			"Slate",
			"SlateCore"
		});
	}
}

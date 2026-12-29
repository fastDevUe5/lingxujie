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

		// M1 only needs data-asset classes; UMG / EnhancedInput / Slate get added when the
		// HUD and input classes land in a later card.
		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine"
		});
	}
}

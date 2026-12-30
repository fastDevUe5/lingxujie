using UnrealBuildTool;

public class LingXuJie : ModuleRules
{
	public LingXuJie(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		// Sources live flat in the module root (no Public/Private split) so files under
		// Private/Tests can include headers by bare name, like CoinRush does.
		PublicIncludePaths.Add(ModuleDirectory);

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			// P2-03 (LXJ-716): ULXJOriginalPanelWidget::ReadStaticTreeJson serializes the readback
			// WidgetTree with FJsonSerializer (official Json module).
			"Json",
			// LXJGround rebuilds the terrain section at load time instead of baking it into the
			// level, because procedural mesh sections are not serialised.
			"ProceduralMeshComponent",
			// UMG for the creation panel: a Canvas HUD can never be seen or placed in the editor viewport, and the
			// owner asked for a panel that sits in the scene (UWidgetComponent).
			"UMG",
			"Slate",
			"SlateCore",
			// Enhanced Input for the creation screen: UInputAction + UInputMappingContext +
			// UEnhancedInputComponent::BindAction, instead of per-frame IsInputKeyDown polling.
			"EnhancedInput"
		});

		// Server-authoritative features (replication, online subsystems) get added here when
		// the prototype moves to its networking phase.
	}
}

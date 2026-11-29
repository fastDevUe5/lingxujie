// The login scene's HUD: the client's front screen, cut down to what exists so far.
//
// The original is a server list plus a connect button (see the owner's screenshots); this draws the frame and
// one working button - 创建角色 - because the flow behind it already exists. Server list, name/password and
// the secondary password come later and are deliberately absent rather than stubbed with fake data.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "LXJLoginHUD.generated.h"

UCLASS()
class LINGXUJIE_API ALXJLoginHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

protected:
	virtual void BeginPlay() override;

private:
	void PollInput();
	void DrawPanel();

	bool bEnterHeld = false;
	bool bStarting = false;
};

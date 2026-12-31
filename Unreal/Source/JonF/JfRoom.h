#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfRoom.generated.h"
class ULightComponent;
class UStaticMeshComponent;

/** Put one in a level with its own light. It lights the painted characters with the lamps around them, makes fire flicker, and sets glow and shade for
 * the camera. Characters are drawn like a cartoon, so Unreal's own light does not reach them. */
UCLASS()
class JONF_API AJfRoom : public AActor
{
	GENERATED_BODY()
public:
	AJfRoom();
	/** What the player reads when the level opens. */
	UPROPERTY(EditAnywhere, Category = "JonF") FString Title;
	/** The color of everything that no lamp reaches. */
	UPROPERTY(EditAnywhere, Category = "JonF") FLinearColor Shade = FLinearColor(.62f, .60f, .80f);
	/** How much of a lamp's color shows on people. 0 is white light, 1 is all of it. */
	UPROPERTY(EditAnywhere, Category = "JonF") float Color = .5f;
	/** The brightness of the lit side in a dark corner and right next to a lamp. */
	UPROPERTY(EditAnywhere, Category = "JonF") float Dark = .74f;
	UPROPERTY(EditAnywhere, Category = "JonF") float Bright = 1.08f;
	UPROPERTY(EditAnywhere, Category = "JonF") float Bloom = .55f;
	UPROPERTY(EditAnywhere, Category = "JonF") float Vignette = .3f;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	struct FLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		float Full = 0, Seed = 0;
		bool bFlicker = false, bSun = false;
	};
	struct FSeen // what a character was lit by last, so it changes softly
	{
		FVector Way = FVector(.82, .36, .46);
		FLinearColor Key = FLinearColor::White;
		float Look = 0;
		bool bSun = false, bFirst = true;
		TWeakObjectPtr<UStaticMeshComponent> Spot; // the soft dark spot under her feet
	};
	TArray<FLamp> Lamps;
	TMap<TWeakObjectPtr<AActor>, FSeen> Seen;
	bool bCamera = false;
};

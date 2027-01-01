#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfRoom.generated.h"
class ULightComponent;
class UStaticMeshComponent;

/** Put one in a level with its own light. The lamps, the fire, the moon and their shadows fall on people like on everything else, and a little painted
 * light from the nearest lamps keeps their dark side readable. It also makes fire flicker, and sets glow and shade for the camera. */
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
	/** 1: the real light and shadows of the level fall on people. 0: only the painted light. */
	UPROPERTY(EditAnywhere, Category = "JonF") float Real = 1;
	/** How much of the painted light stays, so nobody turns black in a dark corner. */
	UPROPERTY(EditAnywhere, Category = "JonF") float Self = .30f;
	UPROPERTY(EditAnywhere, Category = "JonF") float Bloom = .55f;
	UPROPERTY(EditAnywhere, Category = "JonF") float Vignette = .3f;
	/** Parts of a house, so lights behind closed walls cost nothing (PRF-1). One line each: name;x0,y0,z0,x1,y1,z1;parts one can see from there. */
	UPROPERTY(EditAnywhere, Category = "JonF") TArray<FString> Zones;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	struct FLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		float Full = 0, Seed = 0;
		bool bFlicker = false, bSun = false;
		int32 Zone = -1; // -1: always on
		float On = 1;	 // fades, so nobody sees a lamp being switched
	};
	struct FZone
	{
		FString Name;
		FBox Box;
		TArray<FString> Sees;
	};
	TArray<FZone> Parts;
	int32 ZoneAt(const FVector& P) const;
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

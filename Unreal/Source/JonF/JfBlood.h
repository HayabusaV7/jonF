#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "JfBlood.generated.h"
class UProceduralMeshComponent;
class UDecalComponent;
class UMaterialInstanceDynamic;

/** Settings that are kept between games. */
UCLASS()
class JONF_API UJfSettings : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() bool bBlood = true; // the player can turn it off with B
	UPROPERTY() int32 Made = 0;		// for changes to what a new game starts with
	UPROPERTY() bool bRays = false; // ray traced light: sharper shadows and reflections, for strong graphics cards
	static UJfSettings* Get();
	void Apply();
	void Keep();
};
/** All the blood on floors, walls and furniture: splats that run down walls, and pools that spread under the fallen. Painted onto whatever is there.
 */
UCLASS()
class JONF_API AJfGore : public AActor
{
	GENERATED_BODY()
public:
	AJfGore();
	/** One per level. Nothing if blood is off. */
	static AJfGore* Of(const UObject* World);
	/** Something wet hits a surface. Way: where it came from and how fast. Size: of the stain, in cm. */
	void Splat(const FVector& At, const FVector& Normal, const FVector& Way, float Size);
	/** Blood thrown along the path of a blade, onto the next wall or floor. */
	void Cast(const FVector& From, const FVector& Way, float Size);
	/** After Delay seconds blood starts to spread on the floor below Where(). */
	void Pool(TFunction<FVector()> Where, float Delay, float Size);
	void Clear();
	static void Wipe(const UObject* World);
	/** The first wall or floor between two points. People and loose things do not count. */
	static bool Surface(const UWorld* W, const FVector& A, const FVector& B, FHitResult& H);
	virtual void Tick(float Dt) override;

private:
	struct FStain
	{
		TWeakObjectPtr<UDecalComponent> Mark;
		TWeakObjectPtr<UMaterialInstanceDynamic> Look;
		float Age = 0, Quick = .1f; // seconds to spread
		bool bDone = false;
	};
	struct FWet
	{
		TFunction<FVector()> Where;
		float Delay = 1, Size = 30;
	};
	TArray<FStain> Stains;
	TArray<FWet> Wet;
	void Add(const FVector& At, const FVector& Normal, const FVector& Long, float Size, float Stretch, int32 Kind, float Quick);
};
/** A splash: round drops with a dark rim that fly until they hit something and leave stains there. Only when the setting is on. */
UCLASS()
class JONF_API AJfSplash : public AActor
{
	GENERATED_BODY()
public:
	AJfSplash();
	static void At(AActor* Owner, const FVector& Where, const FVector& Way, float Amount = 1);
	/** Metal on stone or wood. Shows whatever the blood setting says. */
	static void Sparks(AActor* Owner, const FVector& Where, const FVector& Way);
	virtual void Tick(float Dt) override;

private:
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Drops;
	struct FDrop
	{
		FVector P, V, N = FVector::UpVector; // N: of what it landed on
		float Size = 1;
		bool bDown = false;
	};
	TArray<FDrop> All;
	float Age = 0;
	bool bSpark = false;
	void Draw(bool bFirst);
};

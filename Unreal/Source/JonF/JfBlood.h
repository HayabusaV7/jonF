#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "JfBlood.generated.h"
class UProceduralMeshComponent;

/** Settings that are kept between games. */
UCLASS()
class JONF_API UJfSettings : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() bool bBlood = false; // off until the player turns it on
	UPROPERTY() bool bRays = false; // ray traced light: sharper shadows and reflections, for strong graphics cards
	static UJfSettings* Get();
	void Apply();
	void Keep();
};
/** A cartoon splash: flat drops with a dark rim that leave small flat stains. Only when the setting is on. */
UCLASS()
class JONF_API AJfSplash : public AActor
{
	GENERATED_BODY()
public:
	AJfSplash();
	static void At(AActor* Owner, const FVector& Where, const FVector& Way);
	/** Metal on stone or wood. Shows whatever the blood setting says. */
	static void Sparks(AActor* Owner, const FVector& Where, const FVector& Way);
	virtual void Tick(float Dt) override;

private:
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Drops;
	struct FDrop
	{
		FVector P, V;
		float Size = 1;
		bool bDown = false;
	};
	TArray<FDrop> All;
	float Floor = 0, Age = 0;
	bool bSpark = false;
	void Draw(bool bFirst);
};

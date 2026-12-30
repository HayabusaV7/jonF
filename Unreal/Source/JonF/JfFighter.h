#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfCutter.h"
#include "JfFighter.generated.h"
class UAnimSequence;
class UCapsuleComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UProceduralMeshComponent;
class USkeletalMeshComponent;
class AJfPiece;
class UJfSoftMesh;

/** What a ray hit on a character: how soft it is there, from 0 for firm to 1 for the chest and backside. */
struct FJfHit
{
	FVector At = FVector::ZeroVector, Normal = FVector::UpVector;
	float Distance = 0, Soft = 0;
};

/** A test target that stands, breathes, hops, stretches, and can be cut anywhere. */
UCLASS()
class JONF_API AJfFighter : public AActor
{
	GENERATED_BODY()
public:
	AJfFighter();
	/** Name of the parts list in Content/JonF/Data, such as Brawler. */
	UPROPERTY(EditAnywhere, Category = "JonF") FString Who = TEXT("Brawler");
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Hop;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Stretch;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UMaterialInterface> InkMaterial;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UMaterialInterface> CutMaterial;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<USkeletalMeshComponent> Ink;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Looks; // by slot: Skin Face Cloth Hair Metal Glow Mask Hidden
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> InkLook;
	UPROPERTY() TArray<TObjectPtr<AJfPiece>> Pieces;

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** Puts her back together. */
	void Restore();
	void DoHop();
	/** Arms out to the side, overhead, down in front and back. */
	void DoStretch();
	void SetPlain(bool bPlain);
	/** World space. Swipe is the way the blade travels. */
	bool Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, const FVector& Swipe, float Reach);
	bool Trace(const FVector& From, const FVector& Dir, FJfHit& Out) const;
	/** Dents and ripples the skin around a point, and sets the soft parts near it moving. Push in cm. */
	void Ripple(const FVector& At, const FVector& Push, float Radius);
	void Shove(const FVector& Dir) { LeanV += FVector2D(Dir.X, Dir.Y) * 40; }
	bool IsWhole() const { return bWhole; }
	/** Her chest and backside. See JfSoft.h for the numbers that tune them. */
	UJfSoftMesh* Soft() const;
	TSharedPtr<FJfInfo> Info;
	int32 Welds = 0, FullSize = 1;

private:
	bool bWhole = true;
	int32 NextHit = 0;
	float ClipLeft = 0; // seconds until the hop or the stretch is over and she idles again
	FVector2D Lean = FVector2D::ZeroVector, LeanV = FVector2D::ZeroVector;
	FTransform Rest;
	void PlayOnce(UAnimSequence* Clip);
	void PlayIdle();
	/** Only the dent in the material, without moving any bone. */
	void Dent(const FVector& At, const FVector& Push, float Radius);
	/** Turns on the shape keys that keep shoulders and armpits right when an arm goes up. */
	void DriveArms();
	void SpawnPieces(TArray<FJfChunk>& Chunks, const FTransform& At, const TArray<FJfBone>& Bones, const FVector& Normal, const FVector& Swipe,
					 bool bStood, const FVector& Vel);
	friend class AJfPiece;
};

/** Part of a cut character. Falls with real physics and can be cut again. */
UCLASS()
class JONF_API AJfPiece : public AActor
{
	GENERATED_BODY()
public:
	AJfPiece();
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Skin;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Ink;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> CapArt;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CapLooks;
	UPROPERTY() TObjectPtr<AJfFighter> Owner_;
	virtual void Tick(float Dt) override;
	void Build(AJfFighter* From, FJfChunk&& Chunk, const TArray<FJfBone>& InBones);
	void Release(const FVector& Velocity, const FVector& Spin);
	FJfMesh Mesh;
	TArray<FJfCap> Caps;
	TArray<FJfBone> Bones;
	FVector Middle = FVector::ZeroVector;
	bool bStanding = false, bFeet = false;
	bool bFoot[2] = {false, false}; // left and right foot still on this piece
	float Wait = 0, Low = 0;
	FVector FootMiddle = FVector::ZeroVector;
	FVector Tip = FVector::ZeroVector;
};

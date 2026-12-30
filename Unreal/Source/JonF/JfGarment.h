#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfDrape.h"
#include "JfGarment.generated.h"
class AJfFighter;
class AJfPiece;
class UProceduralMeshComponent;

/** A garment, or part of one, that a blade went through (CHR-10). It hangs on her, on a piece of her, or lies on the floor. Its loose parts are soft
 * cloth. It sleeps once it lies still, and stays until the level is left. */
UCLASS()
class JONF_API AJfGarment : public AActor
{
	GENERATED_BODY()
public:
	AJfGarment();
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Cloth;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Ink;
	UPROPERTY() TObjectPtr<AJfFighter> Owner_;
	UPROPERTY() TObjectPtr<AJfPiece> Piece; // what it hangs on, if she is in pieces
	virtual void Tick(float Dt) override;
	/** Space: where the points of the island count from. InPiece: null while it is on a whole body, or lies loose. */
	void Build(AJfFighter* From, FJfIsle&& InIsle, AJfPiece* InPiece, const FTransform& Space, const FVector& Push);
	/** The garment as it hangs now, ready to be cut again, in the given space. */
	void Current(const FTransform& Space, FJfMesh& Out);
	bool OnBody() const { return Isle.bHeld && !bOnPiece; }
	bool Loose() const { return !Isle.bHeld; }
	bool Asleep() const { return !bSoft || Net.bAsleep; }
	void Settle() { Net.bAsleep = true; }
	const FTransform& Space() const { return Fixed; }
	FString Title() const;
	FJfIsle Isle;
	FJfCloth Net;

private:
	FTransform Frame() const;
	void Home(TArray<FVector>& Out, const FTransform& At);
	void Touching(TArray<FJfTouch>& Out) const;
	void Draw(const FTransform& At, bool bFirst);
	bool bSoft = false, bLogged = false, bOnPiece = false;
	float FloorZ = 0, FloorWait = 0;
	FTransform Fixed; // where a loose one was let go
	// the mesh, each place once
	TArray<int32> PointOf;
	TArray<FJfBind> Bind;
	TArray<FVector3f> Worn, Out_; // place and way out as made
	TArray<int32> Own, Count;
	FJfFollow Follow;
	TArray<FVector> Now; // in the world
	struct FFace
	{
		int32 Slot = 0;
		TArray<int32> Point;
		TArray<FVector3f> Normal;
	};
	TArray<FFace> Faces;
};

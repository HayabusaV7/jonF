#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfShape.h"
#include "JfGarment.generated.h"
class AJfFighter;
class AJfPiece;
class UMaterialInterface;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;

/** What lies on the floor for JfLies seconds melts away, so it costs nothing any more (the owner, 2027-01-01). True once nothing is left of it. Age: seconds on the floor. */
bool JfMelt(AJfFighter* Who, UProceduralMeshComponent* Skin, UProceduralMeshComponent* Ink, float Age, TArray<TObjectPtr<UMaterialInstanceDynamic>>& Own);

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
	void Build(AJfFighter* From, const TSharedPtr<FJfHang>& In, AJfPiece* InPiece, const FTransform& Space, const FVector& Push);
	/** The garment as it hangs now, ready to be cut again, in the given space. */
	void Current(const FTransform& Space, FJfMesh& Out);
	/** Cloth that nobody wears, such as a curtain: its own list of parts and its own look. */
	void BuildAlone(const TSharedPtr<FJfInfo>& InInfo, const TSharedPtr<FJfHang>& In, UMaterialInterface* Look, const FTransform& Space, const TArray<uint8>& Nailed);
	bool OnBody() const { return Owner_ && Hang->Isle.bHeld && !bOnPiece; }
	/** How far the closest drawn point of it is from here, at most Reach. At: that point. Underwear never counts: no hand can take it (SAFE-2). */
	float Near(const FVector& From, float Reach, FVector& At) const;
	/** A hand takes hold, moves, and lets go. */
	bool Grab(const FVector& At);
	void Carry(const FVector& To, const FQuat& Turn) { Net.Carry(To, Turn); }
	void LetGo();
	/** What the hand holds after a tear: this garment, or the piece that came off. */
	TWeakObjectPtr<AJfGarment> InHand;
	/** Called when threads tear: how many, and whether a piece came off. */
	TFunction<void(int32 Threads, bool bOff)> OnTear;
	/** Pieces that came off cloth nobody wears. */
	TArray<TWeakObjectPtr<AJfGarment>> Scraps;
	TSharedPtr<FJfInfo> Info;
	/** True while what it hangs on is moving by its bones: her, or a piece of her that has not noticed yet. */
	bool Rides() const;
	/** The piece stands still from now on. */
	void Freeze();
	bool Loose() const { return !Hang->Isle.bHeld; }
	bool Asleep() const { return !Hang->bSoft || Net.bAsleep; }
	void Settle() { Net.bAsleep = true; }
	const FTransform& Space() const { return Fixed; }
	FString Title() const;
	const FJfIsle& Isle() const { return Hang->Isle; }
	FJfCloth Net;
	float Ground = 0; // seconds on the floor

private:
	void Dress();
	void Torn();
	UPROPERTY() TObjectPtr<UMaterialInterface> Plain;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Melting;
	FTransform Frame() const;
	void Home(TArray<FVector>& Out, const FTransform& At);
	void Touching(TArray<FJfTouch>& Out) const;
	void Draw(const FTransform& At, bool bFirst);
	bool bLogged = false, bOnPiece = false;
	float FloorZ = 0, FloorWait = 0;
	FTransform Fixed;		  // where a loose one was let go
	TSharedPtr<FJfHang> Hang; // the mesh
	FJfFollow Follow;
	TArray<FVector> Now; // in the world
};

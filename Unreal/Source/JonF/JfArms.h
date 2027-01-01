#pragma once
#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "JfArms.generated.h"

/** Three columns. Plain numbers, in the space of the arms: meters, he looks along -Y, his left is +X, up is +Z. */
struct FJfTurn
{
	FVector C[3] = {FVector(1, 0, 0), FVector(0, 1, 0), FVector(0, 0, 1)};
	FVector operator*(const FVector& V) const { return C[0] * V.X + C[1] * V.Y + C[2] * V.Z; }
	FJfTurn operator*(const FJfTurn& B) const { return {{*this * B.C[0], *this * B.C[1], *this * B.C[2]}}; }
	FJfTurn T() const { return {{FVector(C[0].X, C[1].X, C[2].X), FVector(C[0].Y, C[1].Y, C[2].Y), FVector(C[0].Z, C[1].Z, C[2].Z)}}; }
	double Trace() const { return C[0].X + C[1].Y + C[2].Z; }
	static FJfTurn Around(const FVector& Axis, double Angle);
	static FJfTurn Arc(const FVector& A, const FVector& B);
	FQuat Quat() const;
};
/** What one hand should do. */
struct FJfHandPose
{
	FVector Wrist = FVector::ZeroVector;
	FJfTurn Turn;
	float Curl[5] = {.5f, .5f, .5f, .5f, .4f}; // index, middle, ring, little finger, thumb. Radians per joint, 1.35 is a fist
};

/** The player's arms. They follow whatever the hands hold, so an attack is only the path of the blade. Tools/weapons/grip.py does the same sums. Change
 * both or neither. */
UCLASS()
class JONF_API UJfArms : public UPoseableMeshComponent
{
	GENERATED_BODY()
public:
	bool Load();
	/** A direction or a place seen from the eyes (forward, right, up) in the space of the arms. Places also go from cm to meters. */
	static FVector Way(const FVector& V) { return FVector(-V.Y, -V.X, V.Z); }
	static FVector Place(const FVector& V) { return Way(V) / 100; }
	/** A hand on a grip. Grip, Blade, Edge: seen from the eyes, in cm. Down: how far down the grip this hand sits, in cm. */
	FJfHandPose Holding(int32 Side, const FVector& Grip, const FVector& Blade, const FVector& Edge, float Down = 0) const;
	/** An empty hand: where its palm is, where the fingers point and where the palm looks. Close: 0 open, 1 a fist. */
	FJfHandPose Empty(int32 Side, const FVector& Palm, const FVector& Fingers, const FVector& PalmWay, float Close) const;
	/** Moves the arms. Side 0 is right, 1 is left. */
	void Solve(const FJfHandPose& Right, const FJfHandPose& Left);

private:
	struct FHand
	{
		double Sg = -1;
		FVector Fore, Along, Palm, Thumb, ThumbAxis, CurlAxis, Middle;
		int32 Arm = -1, ForeArm = -1, Twist[2] = {-1, -1}, Hand = -1, Finger[5][3];
	};
	FHand Hands[2];
	TArray<FTransform> Ref;
	TArray<FVector> Rest; // of every bone, in the space of the arms
	TArray<int32> Parent;
	int32 LongAxis = 1;
	bool bReady = false;
	FJfTurn Bent(const FHand& H, int32 F, int32 Joint, float Curl) const;
	void One(int32 Side, const FJfHandPose& Want, TArray<FTransform>& Out) const;
	FTransform Put(int32 Bone, const FJfTurn& T, const FVector& P) const;
};

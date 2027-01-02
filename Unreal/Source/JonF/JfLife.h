#pragma once
#include "CoreMinimal.h"
#include "Async/Future.h"
#include "JfShape.h"
class USkeletalMeshComponent;

/** How a body carries on after a deadly cut: it keeps doing what it did, slows down, stumbles, and then the knees give out. Only numbers, so a body
 * that is cut again goes on where it was. */
struct FJfGait
{
	float Age = 0, Span = 2.5f;	 // seconds since the cut, and how long until the knees give out
	float Fall = 0;				 // 0 standing, 1 on her knees
	float Rest_ = 0;			 // seconds on her knees
	bool bEndless = false;		 // she lost something, but nothing deadly: she just goes on
	FVector2D Foot[2], From, To; // how far each foot has stepped from where the clip has it. Left, right
	FVector2D Hip = FVector2D::ZeroVector, Way = FVector2D(0, 1);
	float Step = -1, Pause = .1f;
	int32 Leg = 0;
	float Phase = 0;
	enum class EEnd : uint8
	{
		Knees,	 // both knees give out
		OneKnee, // first one, then the other
		Plank,	 // stiff, all at once
		Back	 // staggers back and falls over
	} End = EEnd::Knees;
	float Fall2 = 0, Hold = .5f, Twist = 0; // the second knee, and how long she stays on the first. Twist of her trunk, in degrees
	FVector2D Tip = FVector2D(0, 1);		// where she falls in the end
	bool OnKnees() const { return End == EEnd::Knees || End == EEnd::OneKnee; }
	void Begin(const FVector2D& Push, bool bDeadly);
	/** Returns true when it is time to drop. */
	bool Go(float Dt);
	float Speed() const; // of the clip
};
/** A piece of her that still moves: its points follow her hidden skeleton, bent by the gait. */
struct FJfLife
{
	FJfGait Gait;
	/** AtCut: her bones in the pose the shape was made in. */
	bool Begin(USkeletalMeshComponent* Body, const TSharedPtr<FJfShape>& Shape, const TArray<FJfBone>& Bones, const TArray<FMatrix44f>& AtCut);
	/** New places for everything. Mats: her bones as the clip has them. */
	void Pose(USkeletalMeshComponent* Body, const TArray<FMatrix44f>& Mats);
	/** Cloud: worked out only when somebody asks for it. */
	const FJfCloud& Cloud(USkeletalMeshComponent* Body);
	/** The shape as it stands now, ready to be cut or to fall. */
	TSharedPtr<FJfShape> Now(USkeletalMeshComponent* Body);
	TArray<FJfBone> Bones(USkeletalMeshComponent* Body) const;
	TArray<FMatrix44f> Mats;	  // her bones, bent by the gait
	TArray<FVector3f> P, N;		  // points of the mesh and their way out
	TArray<TArray<FVector>> Caps; // cut faces
	TArray<FVector> CapN;

private:
	TSharedPtr<FJfShape> Shape;
	TArray<FJfBone> Rested;
	FJfFollow Skin, Soft;
	TArray<FVector3f> N0, Off;
	TArray<uint8> Role;		 // by bone
	TArray<FTransform> Turn; // by role
	FJfCloud Cloud_;
	uint64 CloudAt = 0;
	struct FEdge
	{
		TArray<int32> Rim;
		TArray<FVector2D> At, Own; // rim points and points of the face, in the plane of the cut
		FMatrix Fit = FMatrix::Identity;
	};
	TArray<FEdge> Edge;
	TFuture<TArray<TArray<int32>>> HullNear; // which points each solid stands for
	TArray<TArray<int32>> HullAt;
};

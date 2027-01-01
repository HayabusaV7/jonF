#pragma once
#include "CoreMinimal.h"

/** Where the blade is, seen from the eyes: forward, right, up, in cm. Turn: X is the edge that cuts first, Z the blade. */
struct FJfPose
{
	FVector At = FVector(45, 19, -20.5);
	FQuat Turn = FQuat::Identity;
	float Two = 0;					 // 1: the left hand holds the grip as well
	FVector Left = FVector(26, -26, -62); // the empty left hand
	FVector Nod = FVector::ZeroVector;	 // what the head does: pitch, yaw, roll in degrees
	float Step = 0;						 // and how far it goes forward, in cm
	static FJfPose Mix(const FJfPose& A, const FJfPose& B, float K);
};
/** One attack from Content/JonF/Data/Moonfall_Moves.txt, made by Tools/weapons/moves.py. New attacks need no code. */
struct FJfClip
{
	FString Name;
	float Angle = 0; // the direction it was made for. The game turns it to where the cut goes
	float Hit = 0, Stick = 0, Fps = 120;
	TArray<FJfPose> Poses;
	float Length() const { return (Poses.Num() - 1) / Fps; }
	FJfPose Sample(float T) const;
};
namespace JfMoves
{
	const FJfClip* Find(const FString& Name);
	/** How much of its turn a clip has at a moment: it turns into the cut and back out again. */
	float Turned(const FJfClip& C, float T);
	FJfPose Roll(const FJfPose& P, float Degrees);
} // namespace JfMoves

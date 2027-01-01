#pragma once
#include "CoreMinimal.h"
#include "Components/SkeletalMeshComponent.h"
#include "JfCutter.h"
#include "JfSoft.generated.h"

// Live movement of the chest and backside, for people. The rules come from OpenOPPAI by NyxYujin (MIT, see Docs/CREDITS.md): a damped spring per
// part, constant volume, bigger is slower, no wobble under a touch. The code is our own. Tools/shared/soft_spring.py does the same sums. Change both
// or neither.

/** 0 moves the bones inside FinalizeBoneTransform, right after the clip. 1 moves them later, from AJfFighter::Tick. Only for when the first one
 * fails. */
#define JF_SOFT_LATE 0

/** Every number that decides how soft parts feel. Lengths in cm, times in seconds. "Medium" is a part of size 1. */
struct FJfSoftTune
{
	float ChestSpeed = 4.0f;   // wobbles per second of a medium chest. Bigger parts are slower: this number divided by size
	float SeatSpeed = 5.0f;	   // the same for the backside, which is firmer
	float Settle = .17f;	   // how fast the wobble dies. 0 never stops, 1 does not wobble at all. .17 is about half a second for medium
	float Shake = .75f;		   // how much of her own movement reaches the soft parts. 1 is loose, .75 with a good top, .4 is held tight
	float Gravity = .50f;	   // how much they shift when she leans or lies down. Standing never changes
	float SideSoft = .64f;	   // stiffness sideways, compared with up and down
	float OutStiff = 1.7f;	   // stiffness toward and away from the body, compared with up and down
	float ChestLimit = 3.2f;   // furthest a medium chest may move. It slows down smoothly before this and never passes it
	float SeatLimit = 1.9f;	   // the same for the backside
	float StretchLimit = .16f; // most it may get longer or shorter, as a share of its length. The width follows so the volume stays the same
	float Sag = .35f;		   // how much moving down also makes it longer, and moving up shorter
	float Slide = .35f;		   // share of a sideways or up-down move that shifts the part. The rest turns it around its base
	float Give = .60f;		   // how much of a push moves the whole part. The rest is the dent in the material
	float Hold = .055f;		   // how long a ball stays pressed in
	float TouchSpeed = 45.f;   // how fast skin follows a touch. It never wobbles until the touch is over
	float Pair = .13f;		   // a knock on one side moves the other side this much
	float Outward = .075f;	   // and pushes both slightly apart
	float KickLimit = 1.25f;   // many knocks in a row never add up to more than this many times the speed that just reaches the limit
	float Blur = .022f;		   // evens out her movement over this time, because the clips only have 30 poses per second
	float ShakeLimit = 5000.f; // hardest jolt that counts, in cm/s2. 981 is gravity
};

/** One soft part: a weight on a spring, seen from the bone it hangs on. No engine objects in here, so it can be tested on its own. */
struct FJfSoftArea
{
	FJfSoftSpec Spec;
	bool bChest = true;
	int32 Bone = INDEX_NONE, Parent = INDEX_NONE, Twin = INDEX_NONE;
	FTransform Rest;												   // the soft bone seen from its parent, as sculpted
	int32 LongAxis = 1;												   // which axis of the soft bone points out of the body: 0 X, 1 Y, 2 Z
	FVector Middle, Out, Up, Side;									   // middle of the part and its three directions, seen from the parent bone
	FVector GravityAtRest;											   // which way is down while standing, seen from the parent bone
	FVector Offset = FVector::ZeroVector, Speed = FVector::ZeroVector; // the state of the spring: cm and cm/s, seen from the parent bone
	FVector At = FVector::ZeroVector, BodySpeed = FVector::ZeroVector; // middle of the part in the world, and how fast her body moves there
	FQuat Turn = FQuat::Identity;									   // how the parent bone is turned in the world
	FVector TouchTo = FVector::ZeroVector;
	float TouchLeft = 0;
	uint64 TouchFrame = 0;
	int32 Skip = 2; // frames in which her own movement is ignored, for the moment she jumps to another clip

	/** Radians per second. */
	float Rate(const FJfSoftTune& T) const;
	float Limit(const FJfSoftTune& T) const;
	/** One frame. Now, NewTurn: where her body carries the part. */
	void Step(const FVector& Now, const FQuat& NewTurn, float Dt, const FJfSoftTune& T);
	/** Presses the part to a place and holds it there for a while. */
	void Press(const FVector& To, float Seconds, const FJfSoftTune& T);
	void AddSpeed(const FVector& V, const FJfSoftTune& T);
	/** Where the part really is now, inside its limit. */
	FVector Shown(const FJfSoftTune& T) const;
	/** What that does to the bone: a shift and a turn, and how long and wide it is. */
	void Shape(const FJfSoftTune& T, FVector& Shift, FQuat& Swing, float& Long, float& Wide) const;
	void Calm();
};

/** Body of a person. Plays its clip like any other, then lets the chest and backside move on their own. Everything that reads the pose sees the
 * result. */
UCLASS(ClassGroup = (JonF), meta = (BlueprintSpawnableComponent))
class JONF_API UJfSoftMesh : public USkeletalMeshComponent
{
	GENERATED_BODY()
public:
	/** Off: the movement baked in the clips plays instead. */
	UPROPERTY(EditAnywhere, Category = "JonF") bool bLive = true;
	FJfSoftTune Tune;

	/** Call once the mesh is set. Without a list from the parts file, every part counts as medium. */
	void Setup(const TArray<FJfSoftSpec>& Specs);
	/** A soft push in cm, held for a moment. World space. Returns how far the skin at that point moves with it. */
	FVector Hit(const FVector& At, const FVector& Push, float Radius);
	/** The same for something that keeps pressing, such as a hand or a wall. Call it every frame. It rings only after the calls stop. */
	void Press(const FVector& At, const FVector& Push, float Radius);
	/** A knock, in cm/s. */
	void Kick(const FVector& At, const FVector& Speed, float Radius);
	/** Stops all wobble. */
	void Calm();
	/** Call when she jumps to another clip, so the jump in the pose is not taken for a real movement. */
	void NewClip();
	/** For so many seconds the pose moves over from the one she is in now to whatever plays. 0 stops that. Call it right before a clip changes. */
	void Fade(float Seconds);
	/** Middle of every part, in the world. */
	void Middles(TArray<FVector>& At, TArray<float>& Radius) const;
	/** Writes "JonF soft" lines to the log, every second frame. */
	void Record(const FString& What, float Seconds);

	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Function) override;
	virtual void FinalizeBoneTransform() override;
	/** How far she turns her head on top of what the clip does, in degrees to her left and up. A third of it is in the neck. */
	FVector2D HeadTurn = FVector2D::ZeroVector;
	FTransform HeadRaw, HeadRest; // her head as the clip has it, and at rest
	/** Only used with JF_SOFT_LATE. */
	void MoveLate();

private:
	TArray<FJfSoftArea> Areas;
	// the pose before this code touched it, and after. If the same pose comes again, it starts from Raw, so nothing is done twice
	TArray<FTransform> Raw, Base, Shown;
	TArray<FTransform> FadeFrom; // bones in their parents when the fade began
	float FadeLeft = 0, FadeAll = 0, FadeDt = 0;
	void Mix(TArray<FTransform>& Pose);
	float Pending = 0; // time since the last frame that has not been used yet
	FString LogWhat;
	float LogLeft = 0, LogTime = 0;
	int32 LogFrame = 0;
	void Move(TArray<FTransform>& Pose);
	void Nod(TArray<FTransform>& Pose);
	int32 Neck = INDEX_NONE, Head = INDEX_NONE;
	TArray<int32> NeckTree, HeadTree; // each with everything that hangs on it, such as hair and ears
	TArray<FTransform> Saved;		  // the same bones before they were turned
	FTransform HeadAfter;
	bool bNodded = false;
	float Near(const FJfSoftArea& A, const FVector& At, float Radius) const;
	FVector PushAll(const FVector& At, const FVector& Push, float Radius, float Seconds, bool bKnock);
};

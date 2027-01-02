#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfMind.generated.h"
class AJfFighter;
class UAnimSequence;

/** A place where a character can do something: a stool to sit on, a fire to warm her hands at, a window to look out of. She stands right on it and
 * looks along its arrow. For a stool, put it in the middle of the seat with the arrow away from it. */
UCLASS()
class JONF_API AJfSpot : public AActor
{
	GENERATED_BODY()
public:
	AJfSpot();
	/** What she can do here, by clip name, such as "SitStool" or "LookAround,CrossArms". */
	UPROPERTY(EditAnywhere, Category = "JonF") FString Moves;
	/** Who is here, or on her way. */
	TWeakObjectPtr<AJfFighter> User;
};

/** One thing she can do. Comes from Content/JonF/Data/<Who>_Moves.txt, written by Tools/unreal/export_clips.py, and <Who>_Drop.txt from the owner's
 * own animations. So new clips need no code. */
struct FJfMove
{
	FString Name;
	int32 Clip = INDEX_NONE;				 // number in AJfFighter::MoveClips
	float Seconds = 1, LoopA = 0, LoopB = 0; // the middle part that can go round, if B is above A
	float Speed = 0;						 // cm per second, for walks
	float Near = 60;						 // free space she needs around her, in cm
	float Likes = 1;						 // how often she picks it. 1 is normal, 0 never by herself
	FVector2D Seat = FVector2D::ZeroVector;	 // how far behind her the seat is, and how high. Zero without one
	struct FFeel
	{
		float At = 0;
		FString Mood;
	};
	TArray<FFeel> Faces;
};

/** What a character does when nobody tells her anything: she walks around, stops at places, yawns, sits down, talks to others. Tools/anim/life.py
 * plays clips by the same rules for the preview. Starts nothing while she is cut or while a test runs. */
class FJfMind
{
public:
	/** Nothing if she has no list of moves, or if the game was started for a test or a film. */
	static TSharedPtr<FJfMind> Make(AJfFighter& Me);
	void Tick(float Dt);
	/** Starts one move now, if she is free. Stay: seconds longer in the middle part. */
	bool Do(const FString& Name, float Stay = 0);
	/** Somebody talks to her: she turns around and stays for a while, if she has nothing better to do. */
	void Listen(const FVector& To, float Seconds);
	/** Leaves her alone for a while, such as during a hop. */
	void Hold(float Seconds);
	/** She moves away a little, still facing the same way. */
	void StepBack(const FVector& Way, float Cm);
	/** Sends her somewhere, if there is a way. Used by the films. */
	bool GoTo(const FVector& To);
	/** She was put back together: forget everything. */
	void Reset();
	/** She is on the floor or on a seat. */
	bool Down() const { return Now && (Now->Near > 70 || Now->Seat.X > 0); }
	bool Walking() const { return State == EState::Walk; }
	bool Acting() const { return Now != nullptr; }
	/** On or off for everyone. Key M. */
	static bool bOn;
	/** Which walk they use: 0 both, 1 the everyday walk, 2 the runway walk. Key J. */
	static int32 Gait;
	const FString& Doing() const;
	const FJfMove* Find(const FString& Name) const;

private:
	enum class EState : uint8
	{
		Rest,
		Walk,
		Turn,
		Act
	};
	AJfFighter* Me = nullptr;
	TArray<FJfMove> Moves;
	const FJfMove* Stride = nullptr;
	const FJfMove* Now = nullptr;
	EState State = EState::Rest;
	float Left = 1, Stay = 0, Stuck = 0, Greeted = 0, FaceYaw = 0, Linger = 0;
	int32 Felt = -1;
	bool bSaid = false;	  // she already says something that goes with the next move
	bool bSteps = false;  // her walk is playing
	FString Next;		  // what she wants to do when she gets there
	TArray<FVector> Path; // where she walks, next point first
	TWeakObjectPtr<AJfSpot> Spot;
	TArray<FString> Last; // what she did lately, so she does not do it again at once
	FVector Home = FVector::ZeroVector;
	FRandomStream Dice;
	FVector Away = FVector::ZeroVector; // what is left of a step back

	void PickStride();
	void Begin(const FJfMove& M, float InStay);
	void End();
	void Choose();
	void Step(float Dt);
	void Act(float Dt);
	bool TurnTo(float Yaw, float Dt);
	void Leave();
	bool Room(float Cm) const;
	bool Clear(const FVector& A, const FVector& B, float Radius) const;
	bool Route(const FVector& To);
	AJfFighter* Friend(float Cm) const;
	/** Nothing between her eyes and the other one's. */
	bool Sees(const AJfFighter& Who) const;
};

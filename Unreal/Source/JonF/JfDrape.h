#pragma once
#include "JfLayers.h"

/** What cloth can lie on: points spread over a body, or a piece of one, with the way out. They sit in the space of the body and move with it. */
struct FJfCloud
{
	/** Takes skin, underwear and clothes out of a mesh. Gone: welds of clothes that hang loose, so nothing lies on them. */
	void Build(const FJfInfo& Info, const FJfMesh& M, const TSet<int32>& Gone);
	/** The closest point on something that lies further in than Order. Out: which way leads off it. */
	bool Closest(const FVector3f& V, int32 Order, FVector3f& At, FVector3f& Out) const;
	/** For a moving body: new places for all points. */
	void Move(const TArray<FVector3f>& Place);
	FBox Box = FBox(ForceInit);
	TArray<FJfMix> Src; // so the points can follow the bones
	int32 Num() const { return P.Num(); }

private:
	TArray<FVector3f> P, N;
	TArray<int32> Order_;
	TArray<FIntVector> Tri; // two neighbors of each point, to turn its direction with the body
	FJfNear Near;
};
/** One thing a garment can touch: its points, and where it is now. */
struct FJfTouch
{
	const FJfCloud* Cloud = nullptr;
	FTransform At;
};

/** Soft cloth for clothes that were cut (CHR-10). Tools/slicing/drape.py does the same sums. Change both or neither.
 * Position based: in every step the points fall, then the links between them, the pins, her skin and the floor push them back into place. Everything
 * is in the world, relative to Origin. */
class FJfCloth
{
public:
	/** Home: where every point of the net belongs, in the world. Start: where it is now, or empty. */
	void Begin(const FJfIsle& Isle, EJfStuff Stuff, int32 InOrder, const TArray<FVector>& Home, const TArray<FVector>& Start, const FVector& Push);
	/** Moves on by Dt. Home may have moved since. */
	void Step(float Dt, const TArray<FVector>& Home, const TArray<FJfTouch>& Touch, float Floor);
	/** Works out how far each point has turned. Needed before Place. */
	void Turn();
	/** Where a drawn point is. Worn: where it would be if nothing had been cut, in the world. */
	FVector Place(const FJfBind& B, const FVector& Worn) const;
	FVector Facing(const FJfBind& B, const FVector& Normal) const;
	/** The turn and place of a small hard part. */
	void PlaceRides(const TArray<FJfRide>& Rides);
	/** Lifts drawn points out of the body and the floor. The net is coarse, so round shapes could show between its points. */
	void KeepOut(TArray<FVector>& P, const TArray<FVector>& N, const TArray<FJfBind>& B, const TArray<FJfTouch>& Touch, float Floor);
	bool bAsleep = false;
	float Age = 0;
	double Ms = 0, Worst = 0; // time the last step took, and the longest
	int32 Free = 0;			  // points that move
	void Wake()
	{
		bAsleep = false;
		Calm = 0;
		Age = FMath::Min(Age, 3.f);
	}
	/** For checks: the most any link is stretched. */
	float Stretch() const;
	FVector Middle() const;

	// a hand in the cloth, see JfHand.cpp. Cloth gives way first, then it tears where it is stretched most, and a tear runs on easily
	/** Takes hold of everything within Wide cm of the closest point. False if nothing is within Reach cm. */
	bool Grab(const FVector& At, float Reach, float Wide);
	/** Where the hand is now, and how it has turned since it took hold. */
	void Carry(const FVector& To, const FQuat& InTurn)
	{
		HandTo = To;
		HandTurn = InTurn;
	}
	void LetGo();
	bool Held() const { return Grips.Num() > 0; }
	/** Where the cloth was taken, if nobody had pulled. */
	FVector GripHome() const;
	/** How close it is to tearing, 0 to 1. */
	float Pull = 0;
	/** How far threads stretch before they tear. 1.4 is 40 percent. */
	float Tough = 1.38f;
	/** Threads torn since the garment last looked. */
	int32 Tears = 0;
	bool Apart(int32 a, int32 b) const { return Torn.Num() && Torn.Contains(Key(a, b)); }
	/** Which points still hang together: a number for every group. Hangs: which groups are still fixed somewhere. */
	int32 Groups(TArray<int32>& Of, TArray<bool>& Hangs) const;
	/** A blade through cloth that hangs on its own, see AJfRack. Returns how many threads it cut. */
	int32 Slice(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach);
	/** Round things that push it aside: center and radius in the world. */
	TArray<FSphere> Bumps;
	/** What no pull can free: points that are nailed down. Empty means none. */
	TArray<uint8> Nailed;
	const TArray<FVector3f>& Points() const { return X; }
	FVector From() const { return Origin; }
	TArray<int32> GripPoints() const;
	/** A point that came off: it takes no more part in anything. */
	void Bury(int32 i);
	/** A piece came off in the hand: it goes on holding the same points, which have new numbers now. */
	void TakeOver(const FJfCloth& From_, const TArray<int32>& Old, const TArray<int32>& New);

private:
	struct FGrip
	{
		int32 At = 0;
		FVector3f Off = FVector3f::ZeroVector;
	};
	static uint64 Key(int32 a, int32 b) { return ((uint64)FMath::Min(a, b) << 32) | (uint32)FMath::Max(a, b); }
	void Tear(int32 k);
	void Strain(int32 Steps);
	TArray<FGrip> Grips;
	TSet<uint64> Torn;
	TArray<uint8> LinkOff, FoldOff, Scar; // torn links, and points at the edge of a tear
	TArray<float> Guard, Mass;
	FVector HandTo = FVector::ZeroVector, HandFrom = FVector::ZeroVector;
	FQuat HandTurn = FQuat::Identity;
	struct FTurn // three rows
	{
		FVector3f X = FVector3f(1, 0, 0), Y = FVector3f(0, 1, 0), Z = FVector3f(0, 0, 1);
		FVector3f operator*(const FVector3f& V) const { return FVector3f(X | V, Y | V, Z | V); }
	};
	void TurnOne(const TArray<FVector3f>& From, const TArray<FVector3f>& To, int32 i, const TArray<int32>& Around, int32 First, int32 End, FTurn& R,
				 int32 Rounds) const;
	void Match(TArray<FVector3f>& Q);
	FVector Origin = FVector::ZeroVector;
	TArray<FVector3f> X, V, H, Pin, Out, At, Off; // now, speed, home, last target, way out, skin below, its way out
	TArray<float> Alive, Hold, Need, Clear, LinkLen, FoldLen;
	TArray<FIntPoint> Link, Fold;
	TArray<int32> NearAt, NearTo, All;
	TArray<FTurn> R;
	TArray<FVector3f> SkinAt, SkinOff; // by drawn point
	TArray<FVector3f> Went;			   // how far the place each point belongs to moved since KeepOut looked
	TArray<uint8> bSkin;
	int32 Round = 0;
	struct FRide
	{
		FTurn R;
		FVector3f From = FVector3f::ZeroVector, To = FVector3f::ZeroVector;
	};
	TArray<FRide> Rides_;
	FTurn Whole;
	float Bend = .05f, Squash = .35f, Peel = 1.6f, Drag = 1.1f, Calm = 0, Left = 0;
	int32 Order = 1;
	bool bHard = false;
};

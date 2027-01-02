#pragma once
#include "JfDrape.h"

/** Shapes that are ready to be placed in the world. Plain data without any actor, so all of it can be made in the background while the blade is still
 * on its way. */

/** One mesh section with one material. */
struct FJfSection
{
	int32 Slot = 0;
	TArray<FVector> V, N;
	TArray<int32> T;
	TArray<FVector2D> A, B, C, D;
	TArray<int32> Point;   // the place each point belongs to, so it can move along
	TArray<FVector3f> Way; // garments only: its own way out
};
/** Everything AJfPiece needs. Not changed any more once it is made, so a new cut can read it from another thread. */
struct FJfShape
{
	FJfMesh Mesh;
	TArray<FJfCap> Caps;
	TArray<FJfSection> Faces;
	FJfSection Ink;
	TArray<TArray<FVector>> Hulls; // simple shapes for the physics
	TArray<FVector> Spread;		   // a few points that cover all of it
	FJfCloud Cloud;				   // what cloth can lie on
	FJfMesh BoneInk;			   // one point of a bone, so later cuts can make a stub that looks like it
	FVector Middle = FVector::ZeroVector, FootMiddle = FVector::ZeroVector;
	bool bFront = false, bFeet = false, bFoot[2] = {false, false};
	void Make(const FJfInfo& Info, const FJfSewn* Sewn, const TSet<int32>& Gone, FJfChunk&& Chunk);
};
/** Everything AJfGarment needs. */
struct FJfHang
{
	FJfIsle Isle;
	bool bSoft = false;
	// each place once
	TArray<int32> PointOf, Own, Count;
	TArray<FJfBind> Bind;
	TArray<FVector3f> Worn, Out;
	TArray<FVector> Pos;
	TArray<FJfMix> Src;
	TArray<FJfSection> Faces;
	FJfSection Ink;
	void Make(const FJfInfo& Info, FJfIsle&& In);
	/** Leaves out every triangle that runs across a tear, and lets each point follow only its own side of it. Of: FJfCloth::Groups. True if the drawing changed. */
	bool Rip(const FJfCloth& Net, const TArray<int32>& Of);
	/** One torn off part as a garment of its own. Now: where each place is, in the space of the new one. Gone: the welds it took along. */
	TSharedPtr<FJfHang> Off(const FJfInfo& Info, const FJfCloth& Net, const TArray<int32>& Of, int32 Which, const TArray<FVector3f>& Now, TSet<int32>& Gone,
							TArray<int32>& NewPoint) const;
	/** Draws only what hangs on these points of the net. */
	void Only(const TArray<bool>& Keep);
	/** Cloth that nobody wears, W by H cm, hanging down from its upper edge at the origin. Nails: points along that edge that stay, 0 to 1. */
	static TSharedPtr<FJfHang> Sheet(const FJfInfo& Info, float W, float H, float Gap, const TArray<float>& Nails, TArray<uint8>& Nailed);
};
/** One thing that hangs or falls after a cut: soft cloth, or something hard. */
struct FJfLoose
{
	int32 Host = -1;
	bool bHeld = false;
	FVector Middle = FVector::ZeroVector;
	TSharedPtr<FJfHang> Cloth;
	TSharedPtr<FJfShape> Hard;
};
/** What a ray hit on a character: how soft it is there, from 0 for firm to 1 for the chest and backside. */
struct FJfHit
{
	FVector At = FVector::ZeroVector, Normal = FVector::UpVector;
	float Distance = 0, Soft = 0;
	int32 Part = -1;
};

/** One target of a slash, such as a whole character, a piece of one, or a garment on the floor, with the full answer to what the blade does to it.
 * Fill in the first part, call Work on any thread, then read the second part. */
struct FJfJob
{
	enum class EKind : uint8
	{
		Whole,
		Piece,
		Floor
	};
	EKind Kind = EKind::Whole;
	FString Who;
	TSharedPtr<FJfInfo> Info;
	const FJfSewn* Sewn = nullptr;
	FTransform T;
	FVector Eye, RayA, RayB; // in the world
	float Reach = 0;
	bool bHeavy = false;
	float Power = 1e9f; // how much flesh the blade gets through, see JfCutter::Cut
	int32 Pull = -1; // no blade: a hand takes hold of this layer at PullAt. -2: only look at what shows now
	FVector PullAt = FVector::ZeroVector;
	int32 Welds = 0;
	FJfMesh Pose;				// a whole character as she stands
	TSharedPtr<FJfShape> Shape; // or the piece
	TArray<FJfMesh> More;		// garments that hang on it, as they hang now
	TArray<bool> Taken;			// parts the body no longer draws itself
	TArray<bool> Asleep;		// parts that are not in use: other damage states, and bones
	TArray<FJfBone> Bones;
	TSharedPtr<const TSet<int32>> Gone; // clothes that already moved, by weld

	bool bCut = false;
	FVector N = FVector::UpVector;		 // of the cut, in the space of the target
	TArray<TSharedPtr<FJfShape>> Pieces; // empty if she stays whole
	TArray<FJfLoose> Loose;
	TSet<int32> Went;  // clothes that moved because of this cut, by weld
	TSet<int32> Again; // she stays whole: layers that are hung up anew
	FJfHit Hit;
	bool bHit = false;
	TArray<FJfSplit> Splits; // flesh that was opened but not cut off. In the space of the target
	TSharedPtr<FJfHang> Under;	// skin and underwear that show now
	TSharedPtr<FJfCloud> Cloud; // what cloth can lie on, if she stays whole
	double CutMs = 0, ClothMs = 0, ShapeMs = 0;
	void Work();
};
namespace JfShape
{
	/** The outermost points in all directions, at most Want of them: a simple solid for the physics. */
	TArray<FVector> Solid(const TArray<FVector>& P, int32 Want);
	/** A few points that cover the whole shape. */
	TArray<FVector> Spread(const TArray<FVector>& P, int32 Want);
	bool Trace(const FJfMesh& M, const FTransform& T, const FVector& From, const FVector& Dir, FJfHit& Out);
	/** Skin and underwear that show where clothes moved, as a mesh of its own. Null if there is none. */
	TSharedPtr<FJfHang> Under(const FJfInfo& Info, const FJfSewn& S, const TSet<int32>& Gone, FJfMesh M);
} // namespace JfShape

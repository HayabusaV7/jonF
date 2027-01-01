#pragma once
#include "JfCutter.h"

/** How a character's clothes come apart when a blade passes (CHR-10). Tools/slicing/layers.py does the same sums. Change both or neither.
 * A garment is held where it still goes round the body or a limb as a closed loop, where an uncut strap holds it up, where a belt presses it on, or,
 * for a plate, at its clips. Everything is in cm. */

/** Finds points that lie close by. */
struct FJfNear
{
	void Build(const TArray<FVector3f>& In, float InCell);
	/** Calls Do(number, squared distance) for every point within one cell size. */
	template <class F> void Each(const FVector3f& V, F Do) const
	{
		if (!Head.Num()) return;
		const FIntVector K = KeyOf(V);
		for (int32 X = -1; X <= 1; ++X)
			for (int32 Y = -1; Y <= 1; ++Y)
				for (int32 Z = -1; Z <= 1; ++Z)
				{
					const FIntVector C(K.X + X, K.Y + Y, K.Z + Z);
					for (int32 i = Head[Slot(C)]; i >= 0; i = Next[i])
						if (Key[i] == C)
						{
							const float D = FVector3f::DistSquared(P[i], V);
							if (D <= Cell * Cell) Do(i, D);
						}
				}
	}
	int32 Closest(const FVector3f& V, float& Dist) const;

private:
	float Cell = 1;
	uint32 Mask = 0;
	TArray<FVector3f> P;
	TArray<FIntVector> Key;
	TArray<int32> Head, Next;
	FIntVector KeyOf(const FVector3f& V) const
	{
		return FIntVector(FMath::FloorToInt(V.X / Cell), FMath::FloorToInt(V.Y / Cell), FMath::FloorToInt(V.Z / Cell));
	}
	uint32 Slot(const FIntVector& C) const { return ((uint32)C.X * 73856093u ^ (uint32)C.Y * 19349663u ^ (uint32)C.Z * 83492791u) & Mask; }
};

/** The spot where a small hard part meets the part it is fixed to: a mix of three corners on each. */
struct FJfJoint
{
	int32 On = -1;
	int32 A[3] = {0, 0, 0}, B[3] = {0, 0, 0};
	float MixA[3] = {1, 0, 0}, MixB[3] = {1, 0, 0};
};
/** What is known about the uncut clothes. One entry per weld. */
struct FJfSewn
{
	int32 Welds = 0;
	TArray<FVector3f> Rest, Out; // place and way out, at rest
	TArray<uint8> Part;
	TArray<int32> Flesh;	  // the nearest point of flesh
	TArray<int32> Pair, Seam; // other side of the cloth, and what it is sewn to
	TArray<int32> Spot;		  // strap roots: above 0 at the garment, below 0 at an end that is fixed to what lies under it
	TArray<uint8> Tight, Pressed;
	TArray<float> Far;			 // how far along the cloth the nearest held point is
	TArray<int32> Cover;		 // for hidden skin and underwear: the clothes over it
	TArray<int32> Torn[2];		 // the same for the torn versions of the clothes, which are meshes of their own
	TArray<int32> Over;			 // and a second garment that lies over the same spot, such as trousers over the hem of a shirt
	TArray<uint8> NearUnder;	 // skin that underwear covers. Never drawn, whatever comes off
	TArray<bool> Solid;			 // per part: a filled block, such as trousers without an inside
	TArray<bool> Lid;			 // per triangle: the end of a solid part, inside the body
	TMap<int32, FJfJoint> Joint; // by part
	TArray<TArray<int32>> Clip;	 // by layer: the welds where a plate is fixed
};
/** A garment as a coarse net. Both sides of the cloth share its points, so the thickness can neither collapse nor blow up. */
struct FJfNet
{
	TArray<FVector3f> Home;
	TArray<FIntPoint> Link, Fold; // neighbors, and every second neighbor against folding too sharply
	TArray<int32> At, To;		  // neighbors of point i: To[At[i]] up to To[At[i + 1]]
	float Gap = 2;
	int32 Num() const { return Home.Num(); }
};
/** What a drawn point hangs on: up to four points of the net, or a small hard part. */
struct FJfBind
{
	int32 At[4] = {0, 0, 0, 0};
	float Share[4] = {1, 0, 0, 0};
	int32 Ride = -1;
};
struct FJfRide
{
	int32 At[3] = {0, 0, 0};
};
/** One garment, or one part of it after a cut, with everything that rides on it. */
struct FJfIsle
{
	int32 Layer = -1, Host = 0;
	FJfMesh Mesh;
	FJfNet Net;
	TArray<FJfBind> Bind;
	TArray<FJfRide> Rides;
	TArray<int32> Own;									// per point of the mesh, the point of the net it counts for. -1 for rides and filler
	TArray<float> Alive;								// 0 fixed, 1 free
	bool bHeld = false;									// still worn
	bool bMoves = false;								// some of it hangs loose
	bool bHard = false;									// moves in one piece
	bool bWhole() const { return bHeld && !Net.Num(); } // the blade missed the garment altogether
	FString Why;
};

namespace JfLayers
{
	/** Rest: every point of the imported mesh at rest. */
	TSharedPtr<FJfSewn> Prepare(const FJfInfo& Info, const TArray<FVector3f>& Rest, const TArray<uint8>& Part, const TArray<int32>& Weld, int32 Welds,
								const TArray<int32>& Tri, const TArray<FJfBone>& Bones);
	/** Splits the cut clothes into islands and says for each what holds it. Bones need their names. */
	void Judge(const FJfInfo& Info, const FJfSewn& S, const FJfWear& Wear, const TArray<FJfBone>& Bones, TArray<FJfIsle>& Out);
	/** Draws skin and underwear that was hidden under clothes which have moved. Open: welds of clothes that moved. Skin under underwear stays hidden.
	 */
	int32 Uncover(const FJfInfo& Info, const FJfSewn& S, const TSet<int32>& Open, FJfMesh& M);
} // namespace JfLayers

#pragma once
#include "CoreMinimal.h"
class UTexture2D;
class USkeletalMeshComponent;

/** One labeled part of a character, such as Top_D0 or Arm_Upper_L_Flesh. Read from Content/JonF/Data/<Name>_Parts.txt. */
struct FJfPart
{
	FString Name, Kind;
	bool bBody = false, bFlesh = false, bSmooth = true;
	FColor Color = FColor::Black;
	int32 Host = -1;
	FString Garment;
	int32 Layer = -1;					// which row of FJfInfo::Layers it belongs to, or -1 for skin, hair and the like
	bool bWorn = false, bUnder = false; // clothes and gear that can come off, and underwear, which never does
	bool bStrap = false, bRide = false; // holds a garment up, or is a small hard bit that rides on one
	int32 On = -1;						// for a ride: the part it is fixed to
	int32 State = 0;					// 0 whole, 1 and 2 torn or dented: only one of the three is drawn, see FJfInfo::Damage
	bool bInside = false;				// a bone. Only shows where the body was cut
};
enum class EJfStuff : uint8
{
	Cloth,
	Leather,
	Plate
};
/** One garment or piece of armor. Tools/unreal/layer_data.py fills this in. */
struct FJfLayer
{
	FString Name;
	EJfStuff Stuff = EJfStuff::Cloth;
	int32 Order = 1, Under = -1; // 0 is underwear, higher lies further out. Under: the belt that presses it on
	TArray<FString> Clips;		 // where a plate is fixed: front, back, left, right
};
/** One soft area, such as Jiggle_Bust_L. Size 1 is medium, Firm 1 is normal. Reach: from the base of the bone to the middle of the part, in cm. */
struct FJfSoftSpec
{
	FString Bone;
	float Size = 1, Firm = 1, Reach = 8;
	/** How much slimmer it gets per bit of length, per cm up and per cm aside. Measured on her skin by soft_spring.py, so the skin keeps its volume.
	 */
	float Narrow = 1.3f, Lift = .025f, Aside = 0;
};
struct FJfFaceSet;
struct FJfInfo
{
	TArray<FJfPart> Parts;
	TArray<FJfLayer> Layers;
	TMap<int32, TArray<int32>> Damage; // by layer: the parts for whole, torn and badly torn. From Tools/shared/damage.py
	FColor Skin = FColor(240, 180, 143);
	TArray<TPair<FString, float>> Bones;
	TArray<FJfSoftSpec> Soft;	 // may be empty for characters exported before it existed
	TSharedPtr<FJfFaceSet> Face; // null for characters exported before it existed
	static TSharedPtr<FJfInfo> Load(const FString& Name);
};

/** Which points of the imported mesh a point is made of. A point on a cut lies between up to three of them, so it can still follow the bones. */
struct FJfMix
{
	int32 At[3] = {-1, -1, -1};
	float Share[3] = {0, 0, 0};
	static FJfMix Between(const FJfMix& A, const FJfMix& B, float F);
};
/** What a point on a cut edge remembers. */
enum EJfRim : uint8
{
	JfRimNone = 0,
	JfRimNewDown = 1, // cut just now, on one side of the blade or the other
	JfRimNewUp = 2,
	JfRimOld = 3,
	JfRimBrokenClip = 9,
	JfRimFiller = 16 // added to close a gap or give trousers an inside. Left out of the next cut, then made again
};

/** A mesh the cutter understands. Weld: points at the same place share a number. Ref: the nearest point of flesh, so clothes and hair know what they
 * sit on. */
struct FJfMesh
{
	TArray<FVector3f> Pos;
	TArray<FVector2f> UV0, UV1, UV2, UV3;
	TArray<uint8> Part;
	TArray<int32> Weld, Ref;
	TArray<float> RefDist;
	TArray<int32> Tri;
	TArray<uint8> Slot;		  // three points and one material slot per triangle. Slot 7 is skin under clothes: cut, never drawn
	TArray<int32> Org;		  // the point of the uncut mesh it came from, or lies closest to, by weld number
	TArray<int32> Pair, Seam; // clothes only: the point on the other side of the cloth and the point it is sewn to, by weld number, or -1
	TArray<uint8> Rim;		  // EJfRim
	TArray<FVector3f> Flat;	  // where clothes would sit if they still hung as made. Empty means the same as Pos
	TArray<FJfMix> Src;
	int32 Num() const { return Pos.Num(); }
	const FVector3f& Worn(int32 i) const { return Flat.Num() ? Flat[i] : Pos[i]; }
	/** Copies one point of another mesh, or makes one between two of its points. */
	int32 AddFrom(const FJfMesh& M, int32 i);
	int32 AddBetween(const FJfMesh& M, int32 a, int32 b, float F, const FVector& At, int32 InWeld);
	/** Adds another mesh. bAll false leaves out filler. */
	void Append(const FJfMesh& M, bool bAll);
};
struct FJfBone
{
	FVector A, B;
	float Radius;
	FName Name;
};
/** A painted cut face. */
struct FJfCap
{
	TArray<FVector> Pos;
	TArray<FVector2D> UV;
	FVector Normal = FVector::UpVector;
	UTexture2D* Texture = nullptr;
	TArray<FColor> Art; // painted, but not a texture yet. Bake turns it into one
	int32 Wide = 0, High = 0;
	/** Makes the texture. Only on the game thread. */
	void Bake();
};
struct FJfChunk
{
	FJfMesh Mesh;
	TArray<FJfCap> Caps;
	bool bFront = false;
};

/** Where a blade went into flesh without coming out on the other side: a split in the skin. In the space of the mesh. */
struct FJfSplit
{
	FVector At = FVector::ZeroVector, Along = FVector::ForwardVector, Out = FVector::UpVector; // its middle on the skin, the way it runs, and the way out of her
	float Half = 5, Area = 100;																 // half its length in cm, and how much flesh lay in the way, in cm2
	int32 Part = -1;
};
struct FJfSewn;
/** The clothes a blade went through, split along the cut but not judged yet. JfLayers decides what still holds. */
struct FJfWear
{
	FJfMesh Mesh;
	TArray<int32> Host; // for every point, the body chunk it lies over, or -1
};
/** Follows points of the imported mesh while the body moves. */
struct FJfFollow
{
	bool Init(USkeletalMeshComponent* Body, const TArray<FJfMix>& Points);
	/** Bones: from GetCurrentRefToLocalMatrices. Out is in the space of the body component. */
	void Now(USkeletalMeshComponent* Body, const TArray<FMatrix44f>& Bones, TArray<FVector3f>& Out, const TArray<FVector3f>* Way = nullptr,
			 TArray<FVector3f>* OutWay = nullptr);
	/** Turns directions of the given pose back to rest, so Now can turn them into any other pose. */
	void Unturn(const TArray<FMatrix44f>& Bones, TArray<FVector3f>& Way) const;

private:
	FMatrix44f Blend(const TArray<FMatrix44f>& Bones, int32 Point) const;
	struct FHold
	{
		int32 First = 0, Num = 0;
	};
	struct FKey
	{
		FName Name;
		TArray<int32> At;
		TArray<FVector3f> Move;
	};
	TArray<FJfMix> Points; // here At counts in Rest, not in the imported mesh
	TArray<FVector3f> Rest, Moved, Placed;
	TArray<FHold> Hold;
	TArray<int32> Bone;
	TArray<float> Weight;
	TArray<FKey> Keys;
};

/** Cuts a character or a piece of one anywhere, at any angle, through skin, clothes, hair and gear. */
namespace JfCutter
{
	/** Bones that only help the skin: soft parts, and the ones that let a forearm turn with the hand. They are not real bones, so nothing is cut or sewn by them. */
	inline bool Helper(const FName& Bone)
	{
		const FString S = Bone.ToString();
		return S.StartsWith(TEXT("Jiggle")) || S.Contains(TEXT("Twist"));
	}
	/** Reads the skeletal mesh in the pose it is in now, shape keys included. Weld and Ref are worked out once per mesh and kept. */
	bool ReadPose(USkeletalMeshComponent* Body, const FJfInfo& Info, FJfMesh& Out, int32& OutWelds);
	/** Eye, RayA and RayB describe the slash: a flat fan from the eye between two directions. All in the mesh's own space, in cm. bHeavy: through
	 * everything. A light slash only cuts clothes and gear, and stops at the skin. Out: the body in one or more chunks, without clothes. False if the
	 * blade did not cut anything. Power: how much flesh the blade gets through, in cm2 of cut face. An arm is about 50, a neck 90, a thigh 200, a waist 350.
	 * What is thicker than that is only split, and so are the clothes over it. Split: those places, the nearest first. */
	bool Cut(const FJfMesh& In, const TArray<FJfCap>& Caps, const TArray<FJfBone>& Bones, const FJfInfo& Info, const FVector& Eye,
			 const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy, int32& Welds, TArray<FJfChunk>& Out, FJfWear& Wear,
			 FVector& OutNormal, float Power, TArray<FJfSplit>& Split);
	/** What is known about her clothes: where they are sewn, fixed and held. Worked out once per mesh, together with the first pose. */
	const FJfSewn* Sewn(const USkeletalMeshComponent* Body);
} // namespace JfCutter

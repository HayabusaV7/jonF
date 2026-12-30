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
};
struct FJfInfo
{
	TArray<FJfPart> Parts;
	FColor Skin = FColor(240, 180, 143);
	TArray<TPair<FString, float>> Bones;
	static TSharedPtr<FJfInfo> Load(const FString& Name);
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
	TArray<uint8> Slot; // three points and one material slot per triangle. Slot 7 is skin under clothes: cut, never drawn
	int32 Num() const { return Pos.Num(); }
};
struct FJfBone
{
	FVector A, B;
	float Radius;
};
/** A painted cut face. */
struct FJfCap
{
	TArray<FVector> Pos;
	TArray<FVector2D> UV;
	FVector Normal = FVector::UpVector;
	UTexture2D* Texture = nullptr;
};
struct FJfChunk
{
	FJfMesh Mesh;
	TArray<FJfCap> Caps;
	bool bFront = false;
};

/** Cuts a character or a piece of one anywhere, at any angle, through skin, clothes, hair and gear. */
namespace JfCutter
{
	/** Reads the skeletal mesh in the pose it is in now, shape keys included. Weld and Ref are worked out once per mesh and kept. */
	bool ReadPose(USkeletalMeshComponent* Body, const FJfInfo& Info, FJfMesh& Out, int32& OutWelds);
	/** Eye, RayA and RayB describe the slash: a flat fan from the eye between two directions. All in the mesh's own space, in cm. False if the blade
	 * did not separate anything. */
	bool Cut(const FJfMesh& In, const TArray<FJfCap>& Caps, const TArray<FJfBone>& Bones, const FJfInfo& Info, const FVector& Eye,
			 const FVector& RayA, const FVector& RayB, float Reach, int32& Welds, TArray<FJfChunk>& Out, FVector& OutNormal);
} // namespace JfCutter

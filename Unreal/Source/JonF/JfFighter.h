#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfFace.h"
#include "JfLife.h"
#include "JfMind.h"
#include "JfVoice.h"
#include "JfShape.h"
#include "JfFighter.generated.h"
class UAnimSequence;
class UCapsuleComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UProceduralMeshComponent;
class USkeletalMeshComponent;
class AJfPiece;
class AJfGarment;
class UAudioComponent;
class USoundWave;
class UJfSoftMesh;

/** A test target that stands, breathes, hops, stretches, and can be cut anywhere. */
UCLASS()
class JONF_API AJfFighter : public AActor
{
	GENERATED_BODY()
public:
	AJfFighter();
	/** Name of the parts list in Content/JonF/Data, such as Brawler. */
	UPROPERTY(EditAnywhere, Category = "JonF") FString Who = TEXT("Brawler");
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Hop;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UAnimSequence> Stretch;
	/** She walks around and does things by herself, see JfMind.h. Key M stops everyone. */
	UPROPERTY(EditAnywhere, Category = "JonF") bool bWander = true;
	/** The clips of everything she can do by herself. */
	UPROPERTY() TArray<TObjectPtr<UAnimSequence>> MoveClips;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UMaterialInterface> InkMaterial;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UMaterialInterface> CutMaterial;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<USkeletalMeshComponent> Ink;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Looks; // by slot: Skin Face Cloth Hair Metal Glow Mask Hidden
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> InkLook;
	UPROPERTY() TArray<TObjectPtr<AJfPiece>> Pieces;
	/** Clothes that were cut: hanging on her, on a piece of her, or lying on the floor. */
	UPROPERTY() TArray<TObjectPtr<AJfGarment>> Wear;

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** Puts her back together. */
	void Restore();
	void DoHop();
	/** Arms out to the side, overhead, down in front and back. */
	void DoStretch();
	void SetPlain(bool bPlain);
	/** Tears or dents one garment. State: 0 whole, 1 torn, 2 badly torn. Garments that were cut stay as they are. */
	void Harm(int32 Layer, int32 State);
	/** Something blunt hit her here: the garment at that spot gets one step worse. */
	void Batter(const FVector& At, const FVector& Way);
	/** For tests: shows only her bones. */
	void Xray(bool bOn);
	/** For tests: everything she wears gets one step worse, then whole again. */
	void HarmAll();
	/** World space. Swipe is the way the blade travels. A light slash only cuts clothes and gear. On bare skin it leaves a dent. */
	bool Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, const FVector& Swipe, float Reach, bool bHeavy, float Power = 1e9f);
	/** Call when a swing starts: works out the cut in the background, so there is no hitch when it lands. Slash with the same numbers uses it. */
	void Ready(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy, float Power = 1e9f);
	/** A hand takes hold of what she wears here. Works it out in the background. Tugged is the cloth once it is ready. Underwear cannot be taken
	 * (SAFE-2). */
	bool Pull(const FVector& At, int32 Layer);
	TWeakObjectPtr<AJfGarment> Tugged;
	bool Tugging() const { return Tug.IsValid(); }
	/** A piece of her clothes came off: what was under it shows from now on. */
	void Bare(const TSet<int32>& Welds);
	/** False while Ready is still working. */
	bool IsReady() const;
	/** For clothes that follow her: her bones now, and what cloth can lie on. */
	const TArray<FMatrix44f>& BoneMats();
	const FJfCloud& BodyCloud();
	/** Where a point of a part is now, in the world. AtRest: its place at rest in cm, x to her left, y to the front. */
	FVector PartAt(const FString& Part, const FVector& AtRest);
	/** The part of her body that a point of her clothes lies over. */
	int32 FleshPart(int32 Weld) const;
	bool Trace(const FVector& From, const FVector& Dir, FJfHit& Out) const;
	/** Dents and ripples the skin around a point, and sets the soft parts near it moving. Push in cm. */
	void Ripple(const FVector& At, const FVector& Push, float Radius);
	void Shove(const FVector& Dir) { LeanV += FVector2D(Dir.X, Dir.Y) * 40; }
	/** In one piece and alive. */
	bool IsWhole() const { return bWhole && !bDead; }
	bool IsDead() const { return bDead; }
	/** Alive, even if something is missing. */
	bool IsAlive() const { return !bDead && (bWhole || bMaimed); }
	/** Badly hurt: she limps, holds herself, and talks about it. She does not get better by herself. */
	bool Hurt() const { return IsAlive() && (bMaimed || Health < 64); }
	/** She lost a leg and cannot stand. */
	bool OnFloor() const { return bMaimed && bLegless; }
	/** A hand lies on her. Out: the way off her skin. Moved: how far it rubbed since the last call, in cm. False: she does not want it there and pushes it away. */
	bool Touch(const FVector& At, const FVector& Out, float Moved, float Real, bool bPress);
	FString ZoneAt(const FVector& At) const;
	const FString& Touched() const { return TouchZone; }
	float Blush = 0;
	/** In one piece, alive or not. */
	bool InOne() const { return bWhole; }
	/** Nothing solid on the floor that way, so she can fall there. */
	bool Room(const FVector& Way) const;
	/** A blade went into her, without taking anything off. Three in the body kill, one in the head or the neck. Way: of the blade. */
	void Wound(const FVector& At, const FVector& Way, float Times = 1);
	/** Falls with one of her Die_ clips, picked by where she was hit. Clip: a certain one, for tests. */
	void Die(const FVector& At, const FVector& Way, const FString& Clip = TEXT(""));
	UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Deaths;
	static FString WantDeath; // for tests: everybody dies with this clip
	/** Her recorded lines, and where they come from: her head. */
	UPROPERTY() TArray<TObjectPtr<USoundWave>> VoiceSounds;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UAudioComponent> VoiceOut;
	/** Nothing if nobody recorded her yet. */
	TSharedPtr<FJfVoice> Voice;
	/** What she does when nobody tells her anything. Can be nothing. */
	TSharedPtr<FJfMind> Mind;
	/** The next clip starts softly: for so many seconds she moves over from the pose she is in. */
	void Blend(float Seconds);
	void PlayIdle();
	// eyes and expressions, in JfFace.cpp
	FJfFace Face;
	/** Something is going on over there: she looks at it for a while. */
	void Notice(const FVector& At, float Seconds);
	/** A ball hit her. */
	void Struck(const FVector& At);
	/** The middle between her eyes, in the world. */
	FVector EyesAt() const;
	/** Her chest and backside. See JfSoft.h for the numbers that tune them. */
	UJfSoftMesh* Soft() const;
	/** Something flat presses on her, such as a wall or a test pad. At: a point on it. Way: the way it pushes. Half: half its height in cm. Skin and
	 * clothes flatten against it, and the soft parts behind it are held in and get wider. Call it every frame. Returns how deep it presses, in cm. */
	float SetWall(const FVector& At, const FVector& Way, float Half);
	/** The wall is gone. What was pressed swings back. */
	void NoWall();
	/** Stands still in one moment of the stretch, for tests. Below 0 lets her go. */
	void HoldPose(float Time);
	/** The light around her: where the strongest comes from, its color, and the color of the shade. AJfRoom calls this. */
	void SetLight(const FVector& Way, const FLinearColor& Key, const FLinearColor& Fill, float Real = 0, float Self = .3f);
	/** Leans her whole body from the feet, in degrees. Above 0 is forward. */
	float Tilt = 0;
	TSharedPtr<FJfInfo> Info;
	int32 Welds = 0, FullSize = 1;

private:
	/** Blood on her skin and clothes. It sticks to a bone, or to a piece of her. */
	struct FJfWet
	{
		FName Bone;
		TWeakObjectPtr<AJfPiece> Piece;
		int32 Cap = INDEX_NONE; // stays at this cut face
		FVector At;				// in the space of the bone or the piece
		FQuat Turn;
		float Size = 4, Age = 0;
	};
	TArray<FJfWet> Wets;
	/** A split in her skin. X of its place runs along it, Z leads out of her. */
	struct FJfGash
	{
		FName Bone;
		TWeakObjectPtr<AJfPiece> Piece;
		FTransform Rel, World, Was;
		float Half = 5, Open = 1, Deep = 1, Band = .8f, Loose = 6, Seed = 0, Age = 0, Drip = 1;
		FVector Swing = FVector::ZeroVector, SwingV = FVector::ZeroVector, LastMove = FVector::ZeroVector;
		bool bFixed = false;
	};
	TArray<FJfGash> Gashes;
	bool bGashed = false, bMaimed = false, bLegless = false;
	/** Opens her skin. Depth 0: a scratch. 1: as deep as it gets without going through. */
	void Split(const FJfSplit& In, const FTransform& T, float Depth, const FVector& Way, AJfPiece* On);
	void LiveGash(float Dt);
	/** Takes some of her life, and she answers to it. */
	void Suffer(float Much, const FVector& At, const FVector& Way, const FString& Where);
	/** She was already missing something, and now it is over. */
	void Perish(const FVector& Way);
	FName BoneAt(const FVector& At, bool bSoftToo) const;
	void LiveTouch(float Real);
	FString TouchZone, NextMood;
	float TouchT = 0, TouchLast = 0, TouchRest = 0, Rub = 0, BlushTo = 0, BlushFor = 0, NextMoodIn = 0, BotherFor = 0;
	int32 Bother = 0;
	bool bTouchSaid = false;
	void Stain(FName Bone, AJfPiece* Piece, int32 Cap, const FVector& At, const FVector& Out, float Size);
	void LiveBlood(float Dt);
	bool bBloody = false, bDead = false;
	float Health = 100;
	/** The others saw it. Deadly: one of them has something to say about that. */
	void Seen(bool bDeadly);
	void BeginFace();
	void LiveFace(float Dt);
	void ShowFace();
	FVector WatchAt = FVector::ZeroVector;
	FVector2D Aside = FVector2D::ZeroVector;
	float Watch = 0, Glance = 3, Unseen = 9, Closeness = 0;
	bool bKnown = false, bAway = false, bWall = false;
	TArray<float> Cover; // how far the skin over each soft part lies in front of its middle, toward the wall
	bool bWhole = true;
	int32 NextHit = 0;
	float ClipLeft = 0; // seconds until the hop or the stretch is over and she idles again
	FVector2D Lean = FVector2D::ZeroVector, LeanV = FVector2D::ZeroVector;
	FTransform Rest;
	void PlayOnce(UAnimSequence* Clip);
	/** Only the dent in the material, without moving any bone. */
	void Dent(const FVector& At, const FVector& Push, float Radius);
	/** Turns on the shape keys that keep shoulders and armpits right when an arm goes up. */
	void DriveArms();
	void SpawnPieces(const TArray<TSharedPtr<FJfShape>>& Chunks, const FTransform& At, const TArray<FJfBone>& Bones, const FVector& Normal,
					 const FVector& Swipe, bool bStood, const FVector& Vel, TArray<AJfPiece*>* Made = nullptr,
					 const TSharedPtr<FJfLife>& Old = nullptr);
	TSharedPtr<struct FJfPlan> Plan, Tug, Look;
	bool bLookAgain = false;
	TSharedPtr<FJfJob> Ask(int32 Pull_, const FVector& At);
	void Answers();
	void TakeBones(const FTransform& T, TArray<FJfBone>& Out) const;
	void Part(FJfJob& J, const FVector& Swipe, TFunctionRef<float(const FJfSplit&)> Depth);
	// clothes, in JfWear.cpp
	void Redress(FJfJob& J, const FVector& Swipe);
	void HangOn(const TArray<FJfLoose>& Things, const TArray<AJfPiece*>& On, const FTransform& At, const FVector& Swipe, const FVector& Vel);
	AJfGarment* AddGarment(const TSharedPtr<FJfHang>& I, AJfPiece* On, const FTransform& At, const FVector& Push);
	void DropWear(AJfPiece* On, bool bFloorToo = false);
	void HideParts();
	TSet<int32> Displaced; // welds of clothes that are not where they were, so what is under them shows
	TArray<bool> Taken;	   // by part: no longer drawn by the body itself
	bool bXray = false;
	TArray<uint8> Harmed; // by layer: the damage state it shows
	TArray<bool> Asleep() const;
	UPROPERTY() TObjectPtr<AJfGarment> Under;
	TArray<FMatrix44f> PoseMats;
	uint64 MatsAt = 0, CloudAt = 0;
	FJfCloud Cloud_;
	FJfFollow CloudFollow;
	bool bCloud = false;
	friend class AJfPiece;
};

/** Part of a cut character. Falls with real physics and can be cut again. */
UCLASS()
class JONF_API AJfPiece : public AActor
{
	GENERATED_BODY()
public:
	AJfPiece();
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Skin;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Ink;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> CapArt;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CapLooks;
	UPROPERTY() TObjectPtr<AJfFighter> Owner_;
	virtual void Tick(float Dt) override;
	void Build(AJfFighter* From, const TSharedPtr<FJfShape>& In, const TArray<FJfBone>& InBones);
	void Release(const FVector& Velocity, const FVector& Spin);
	TSharedPtr<FJfShape> Shape; // its mesh, cut faces and what cloth can lie on
	TArray<FJfBone> Bones;
	bool bStanding = false;
	/** Set while it has not noticed that it is dead: it goes on with her clip for 1 to 4 seconds, stumbles, and its knees give out. */
	TSharedPtr<FJfLife> Life;
	bool Live(bool bDeadly, const FVector& Push, const TSharedPtr<FJfLife>& Old);
	const FJfCloud& CloudNow() const;
	float Wait = 0, Low = 0;
	FVector Was = FVector::ZeroVector; // her middle in the last picture
	FVector Topple = FVector::ZeroVector;
	int32 Nudges = 0;
	float NudgeIn = .5f;
	int32 Caught = 0;		   // how often the floor had to be made firmer
	bool bGear = false; // something she wore, not a part of her
	float Ground = 0;	// seconds it lay still
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Melting;
	float Fresh = 0, Lift = 0; // seconds since it was cut off, and how fast it may go up in that time
	FVector Tip = FVector::ZeroVector;

private:
	void Move();
	void Drop();
	float Spurt = .3f;
	double LifeMs = 0;
	int32 LifeTicks = 0;
};

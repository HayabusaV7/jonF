#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "JfSword.h"
#include "JfPlayer.generated.h"
class UPointLightComponent;
class UCameraComponent;
class UStaticMeshComponent;
class AJfFighter;
class AJfGarment;
class UJfArms;
class UProceduralMeshComponent;

/** What he has in his hands. */
enum class ETool : uint8
{
	Sword,
	Ball,
	Hand
};
enum class EBlow : uint8
{
	Light,
	Heavy,
	Stab
};
struct FJfStreak
{
	FVector A, B;
	float Age = 0;
};
/** First-person tester with a sword, a free hand and a foam ball launcher. JfSword.cpp has the attacks, JfHand.cpp the hand. */
UCLASS()
class JONF_API AJfPlayer : public ACharacter
{
	GENERATED_BODY()
public:
	AJfPlayer();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void SetupPlayerInputComponent(UInputComponent* In) override;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UCameraComponent> Eye;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<USceneComponent> Hand;
	/** Every part of the sword by itself (WPN-6). */
	UPROPERTY(VisibleAnywhere, Category = "JonF") TArray<TObjectPtr<UStaticMeshComponent>> Sword;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UJfArms> Arms;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UProceduralMeshComponent> Trail;
	/** Angle in degrees on the screen, 0 is left to right. A light swing cuts clothes and gear, a heavy one goes through everything. */
	void SwingAt(float Angle, bool bHeavy, float Power = 1e9f);
	/** How far a held click has charged, 0 to 1. A heavy swing needs 1. */
	float Charge() const;
	/** How much flesh a blow held this long gets through, in cm2 of cut face. An arm is about 50, a neck 90, a thigh 200, a waist 350. */
	static float PowerOf(float Seconds);
	float Held01() const;
	void ToggleBlood();
	/** Ray traced light on or off (GFX-1). Kept between games. */
	void ToggleRays();
	/** Both walks, only the everyday one, or only the runway one. */
	void NextGait();
	void ThrowBall();
	void UseSword();
	void UseBall();
	/** The free hand. The mouse moves it, the wheel moves it closer or away, a held click takes hold of fabric. */
	void UseHand();
	/** The hand either touches skin or takes hold of fabric. Key 3 again, or Tab. */
	void SwitchHand();
	bool bTouch = true;
	/** Who he touches right now, and where. */
	TWeakObjectPtr<AJfFighter> Feels;
	void ToggleCrouch();
	void HoldCrouch() { bLow = true; }
	void EndCrouch() { bLow = false; }
	bool bLow = false;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UPointLightComponent> Glow;
	void Stab();
	ETool Tool = ETool::Sword;
	/** For tests: where the hand should go, seen from the eyes, and its grip. */
	FVector HandAt = FVector(50, 12, -14);
	void TakeHold();
	void LetGo();
	bool Holding() const { return Cloth.IsValid(); }
	/** How close the fabric in his hand is to tearing, 0 to 1. */
	float Tension = 0;
	int32 TornNow = 0;
	void Show(bool bOn);
	/** For tests: the mouse button. */
	void Press(bool bDown) { bDown ? Fire() : FireUp(); }
	bool bClean = false; // no text and no crosshair
	void ResetAll();
	void TogglePlain();
	void ToggleSlow();
	void HopAll();
	/** Everyone stops doing things by herself, or starts again. */
	void ToggleMinds();
	void StretchAll();
	/** Shows every face in turn, for six seconds. */
	void NextFace();
	void Talk();
	void Tear();
	/** Goes to the next level in the list. The start of the level menu (DEV-1). */
	void NextLevel();
	/** Shows a line at the top of the screen for a moment. */
	void Say(const FString& Text)
	{
		Note = Text;
		NoteLeft = 3;
	}
	/** Somebody near says something: her words on the screen. */
	void Hear(const FString& Who, const FString& Text, float Seconds)
	{
		Note = Who + TEXT(": ") + Text;
		NoteLeft = FMath::Max(2.2f, Seconds + .8f);
	}
	void XrayAll();
	bool bAim = false, bBall = false, bPlain = false, bSlow = false, bFilm = false;
	float AimAngle = 0;
	FString Note;
	float NoteLeft = 0;

private:
	void Forward(float V);
	void Side(float V);
	void Yaw(float V);
	void Pitch(float V);
	void Fire();
	void FireUp();
	float PickAngle();
	void AimOn();
	void AimOff();
	void Land();
	// the sword
	void Sound(const TCHAR* Name, float Volume, float Spread);
	void Start(const TCHAR* Name, float Roll);
	AJfFighter* Ahead(float Far, float Wide, float& Dist) const;
	FVector Lunge(float Far, float Stop, float Most, float Seconds);
	void MoveSword(float Real);
	void MoveTrail(float Real, const FJfPose& P);
	static constexpr float JfSlowSword = 1.6f; // in slow motion he is a little faster than the world
	const FJfClip* Clip = nullptr;
	FJfPose PoseNow, FadeFrom;
	EBlow Blow = EBlow::Light;
	float ClipT = 0, ClipRoll = 0, FadeT = 1, StickLeft = 0, Drag = 0, WaitFor = 0, TrailT = -1, StepT = 0, Tuck = 0, Fall = 0, LockLeft = 0;
	bool bQueued = false, bQueuedStab = false, bBounce = false;
	int32 Combo = 0;
	FVector Kick = FVector::ZeroVector, KickNow = FVector::ZeroVector, StuckAt = FVector::ZeroVector;
	FVector2D Sway = FVector2D::ZeroVector;
	TWeakObjectPtr<AJfFighter> Stuck, Lock;
	TArray<FJfStreak> Streak;
	// the hand
	bool HandMouse(float X, float Y);
	void Reach(float V);
	void MoveHand(float Real);
	void Hold(AJfGarment* G, const FVector& At);
	void OnTear(int32 Threads, bool bOff);
	FVector HandNow = FVector(50, 12, -14), HandV = FVector::ZeroVector, TugAt = FVector::ZeroVector, TugOff = FVector::ZeroVector;
	FQuat GripTurn = FQuat::Identity;
	TWeakObjectPtr<AJfGarment> Cloth;
	TWeakObjectPtr<AJfFighter> Tugging;
	float Close = 0, RipWait = 0, TouchOff = 0, Palming = 0, Sunk = 0;
	FVector FeelAt = FVector::ZeroVector, FeelOut = FVector::UpVector; // in the world
	FVector Local = FVector::ZeroVector;							   // the same place, seen from her
	bool MoveTouch(float Real, const FTransform& E);
	void LiveCrouch(float Real);
	bool bGrip = false;
	void Speed();
	int32 FaceNow = 0, LineNow = 0;
	bool bXray = false;
	float SwingAngle = 0, Freeze = 0, SwingPower = 1e9f;
	FVector CutEye, CutA, CutB, CutWay; // where the blade passes, set when the swing starts
	float Held = -1;					// how long the click has been held, in real seconds
	bool bLanded = true;
	FVector2D Drift = FVector2D::ZeroVector;
};

/** A soft ball. Dents what it hits, then bounces off and rolls away. */
UCLASS()
class JONF_API AJfBall : public AActor
{
	GENERATED_BODY()
public:
	AJfBall();
	virtual void Tick(float Dt) override;
	void Launch(const FVector& Dir);
	/** In the air or rolling. Lying still is not worth a look. */
	bool Moving() const;
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UStaticMeshComponent> Ball;

private:
	UPROPERTY() TObjectPtr<AJfFighter> Target;
	FVector Dir, At, Normal;
	float Left = 0, Soft = 0, Touch = -1, Age = 0;
	bool bFree = false;
};

UCLASS()
class JONF_API AJfHud : public AHUD
{
GENERATED_BODY() public : virtual void DrawHUD() override;
};

UCLASS()
class JONF_API AJfGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AJfGameMode();
	virtual void Tick(float Dt) override;

private:
	float T = 0;
	int32 Step = 0;
	void Shot(const TCHAR* Name);
	void AutoTest();
	/** Records a physics film of one person, picture by picture, in JfFilm.cpp: -JfFilm=Brawler */
	void Film(const FString& Who);
	/** Flies through the room in AJfRoom and saves pictures: -JfTour=stills or -JfTour=film */
	void Tour(const FString& Kind);
	/** Sword and hand by themselves, in JfArena.cpp: -JfTour=sword or -JfTour=hand */
	void Arena(const FString& Kind);
	/** Deaths and walks, in JfShow.cpp: -JfTour=fight or -JfTour=gaits */
	void Show(const FString& Kind);
	int32 Frame = -1;
};

#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "JfPlayer.generated.h"
class UCameraComponent;
class UStaticMeshComponent;
class AJfFighter;

/** First-person tester with a sword and a foam ball launcher. */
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
	UPROPERTY(VisibleAnywhere, Category = "JonF") TArray<TObjectPtr<UStaticMeshComponent>> Sword;
	/** Angle in degrees on the screen, 0 is left to right. A light swing cuts clothes and gear, a heavy one goes through everything. */
	void SwingAt(float Angle, bool bHeavy);
	/** How far a held click has charged, 0 to 1. A heavy swing needs 1. */
	float Charge() const;
	void ToggleBlood();
	void ThrowBall();
	void UseSword();
	void UseBall();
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
	void Speed();
	int32 FaceNow = 0, LineNow = 0;
	bool bXray = false;
	float SwingT = -1, SwingAngle = 0, Freeze = 0;
	FVector CutEye, CutA, CutB, CutWay; // where the blade passes, set when the swing starts
	float Held = -1;					// how long the click has been held, in real seconds
	bool bLanded = false, bFlip = false, bHeavySwing = true;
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
	int32 Frame = -1;
};

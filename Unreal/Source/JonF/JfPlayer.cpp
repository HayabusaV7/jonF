#include "JfPlayer.h"
#include "JfArms.h"
#include "JfRack.h"
#include "JfFighter.h"
#include "JfBlood.h"
#include "JfSoft.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"

static constexpr float JfFov = 90.f;

// ------------------------------------------------------------------------------------------------ player
AJfPlayer::AJfPlayer()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(30, 88);
	SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(GetCapsuleComponent());
	Eye->SetRelativeLocation(FVector(0, 0, 66));
	Eye->bUsePawnControlRotation = true;
	Eye->FieldOfView = JfFov;
	FPostProcessSettings& P = Eye->PostProcessSettings;
	Eye->PostProcessBlendWeight = 1;
	P.bOverride_AutoExposureMethod = true;
	P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true;
	P.AutoExposureBias = 0;
	P.bOverride_ToneCurveAmount = true;
	P.ToneCurveAmount = 0;
	P.bOverride_ExpandGamut = true;
	P.ExpandGamut = 0;
	P.bOverride_BlueCorrection = true;
	P.BlueCorrection = 0;
	P.bOverride_MotionBlurAmount = true;
	P.MotionBlurAmount = 0;
	P.bOverride_BloomIntensity = true;
	P.BloomIntensity = .1f;
	P.bOverride_VignetteIntensity = true;
	P.VignetteIntensity = .15f;
	P.bOverride_LocalExposureHighlightContrastScale = true;
	P.LocalExposureHighlightContrastScale = 1;
	P.bOverride_LocalExposureShadowContrastScale = true;
	P.LocalExposureShadowContrastScale = 1;
	Hand = CreateDefaultSubobject<USceneComponent>(TEXT("Hand"));
	Hand->SetupAttachment(Eye);
	for (const TCHAR* N : {TEXT("Blade"), TEXT("Ore"), TEXT("Guard"), TEXT("Collar"), TEXT("Panels"), TEXT("Inlay"), TEXT("Bands"), TEXT("Moons"),
						   TEXT("Guard_Gem"), TEXT("Grip"), TEXT("Cord"), TEXT("Rings"), TEXT("Pommel"), TEXT("Pommel_Gem")})
	{
		UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(N);
		M->SetupAttachment(Hand);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetCastShadow(false);
		Sword.Add(M);
	}
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow")); // a faint shine where his hand meets skin
	Glow->SetupAttachment(Eye);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0);
	Glow->SetAttenuationRadius(46);
	Glow->SetLightColor(FLinearColor(.45f, .95f, 1));
	Glow->SetCastShadows(false);
	Arms = CreateDefaultSubobject<UJfArms>(TEXT("Arms"));
	Arms->SetupAttachment(Eye);
	Arms->SetRelativeRotation(FRotator(0, -90, 0));
	Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Arms->SetCastShadow(false);
	Arms->BoundsScale = 9;
	Trail = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Trail"));
	Trail->SetupAttachment(GetCapsuleComponent());
	Trail->SetUsingAbsoluteLocation(true);
	Trail->SetUsingAbsoluteRotation(true);
	Trail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Trail->SetCastShadow(false);
	GetCharacterMovement()->MaxWalkSpeed = 420;
	GetCharacterMovement()->JumpZVelocity = 420;
	GetCharacterMovement()->AirControl = .4f;
}
void AJfPlayer::BeginPlay()
{
	Super::BeginPlay();
	for (UStaticMeshComponent* M : Sword)
		if (UStaticMesh* S = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/JonF/Weapons/Moonfall/SM_Moonfall_%s"), *M->GetName())))
			M->SetStaticMesh(S);
	if (UJfSettings* S = UJfSettings::Get())
	{
		const bool bWas = S->bRays;
		S->bRays |= FParse::Param(FCommandLine::Get(), TEXT("JfRays"));
		if (S->bRays) S->Apply();
		S->bRays = bWas;
	}
	if (!Arms->Load())
	{
		UE_LOG(LogTemp, Warning, TEXT("JonF: the arms are not imported yet, see Tools/unreal/import_weapons.py"));
		Arms->SetVisibility(false);
	}
	if (UMaterialInterface* S =
			LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/JonF/Weapons/Materials/M_JF_Slash"), nullptr, LOAD_Quiet | LOAD_NoWarn))
		Trail->SetMaterial(0, S);
	if (APlayerController* C = Cast<APlayerController>(GetController()))
	{
		C->SetInputMode(FInputModeGameOnly());
		C->bShowMouseCursor = false;
	}
}
void AJfPlayer::SetupPlayerInputComponent(UInputComponent* In)
{
	In->BindAxisKey(EKeys::MouseX, this, &AJfPlayer::Yaw);
	In->BindAxisKey(EKeys::MouseY, this, &AJfPlayer::Pitch);
	In->BindAxisKey(EKeys::Gamepad_LeftY, this, &AJfPlayer::Forward);
	In->BindAxisKey(EKeys::Gamepad_LeftX, this, &AJfPlayer::Side);
	In->BindKey(EKeys::LeftMouseButton, IE_Pressed, this, &AJfPlayer::Fire);
	In->BindKey(EKeys::LeftMouseButton, IE_Released, this, &AJfPlayer::FireUp);
	In->BindKey(EKeys::B, IE_Pressed, this, &AJfPlayer::ToggleBlood);
	In->BindKey(EKeys::RightMouseButton, IE_Pressed, this, &AJfPlayer::AimOn);
	In->BindKey(EKeys::RightMouseButton, IE_Released, this, &AJfPlayer::AimOff);
	In->BindKey(EKeys::SpaceBar, IE_Pressed, this, &ACharacter::Jump);
	In->BindKey(EKeys::SpaceBar, IE_Released, this, &ACharacter::StopJumping);
	In->BindKey(EKeys::One, IE_Pressed, this, &AJfPlayer::UseSword);
	In->BindKey(EKeys::Two, IE_Pressed, this, &AJfPlayer::UseBall);
	In->BindKey(EKeys::Three, IE_Pressed, this, &AJfPlayer::UseHand);
	In->BindKey(EKeys::V, IE_Pressed, this, &AJfPlayer::Stab);
	In->BindKey(EKeys::MiddleMouseButton, IE_Pressed, this, &AJfPlayer::Stab);
	In->BindAxisKey(EKeys::MouseWheelAxis, this, &AJfPlayer::Reach);
	In->BindKey(EKeys::T, IE_Pressed, this, &AJfPlayer::TogglePlain);
	In->BindKey(EKeys::F, IE_Pressed, this, &AJfPlayer::ToggleSlow);
	In->BindKey(EKeys::R, IE_Pressed, this, &AJfPlayer::ResetAll);
	In->BindKey(EKeys::H, IE_Pressed, this, &AJfPlayer::HopAll);
	In->BindKey(EKeys::G, IE_Pressed, this, &AJfPlayer::StretchAll);
	In->BindKey(EKeys::E, IE_Pressed, this, &AJfPlayer::NextFace);
	In->BindKey(EKeys::Q, IE_Pressed, this, &AJfPlayer::Talk);
	In->BindKey(EKeys::N, IE_Pressed, this, &AJfPlayer::Tear);
	In->BindKey(EKeys::X, IE_Pressed, this, &AJfPlayer::XrayAll);
	In->BindKey(EKeys::L, IE_Pressed, this, &AJfPlayer::NextLevel);
	In->BindKey(EKeys::M, IE_Pressed, this, &AJfPlayer::ToggleMinds);
	In->BindKey(EKeys::K, IE_Pressed, this, &AJfPlayer::ToggleRays);
	In->BindKey(EKeys::Tab, IE_Pressed, this, &AJfPlayer::SwitchHand);
	In->BindKey(EKeys::C, IE_Pressed, this, &AJfPlayer::ToggleCrouch);
	In->BindKey(EKeys::LeftControl, IE_Pressed, this, &AJfPlayer::HoldCrouch);
	In->BindKey(EKeys::LeftControl, IE_Released, this, &AJfPlayer::EndCrouch);
	In->BindKey(EKeys::J, IE_Pressed, this, &AJfPlayer::NextGait);
}
void AJfPlayer::ToggleCrouch()
{
	bLow = !bLow;
}
/** Half as tall. He stays down as long as something is over his head. */
void AJfPlayer::LiveCrouch(float Real)
{
	if (bFilm) return;
	static constexpr float Tall = 88, Small = 46, EyeUp = 66;
	UCapsuleComponent* K = GetCapsuleComponent();
	const bool bIs = K->GetUnscaledCapsuleHalfHeight() < Tall - 1;
	if (bLow != bIs)
	{
		bool bGo = true;
		if (!bLow) // room to stand up?
		{
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(JfStandUp), false, this);
			for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
			const FVector Foot = GetActorLocation() - FVector(0, 0, K->GetUnscaledCapsuleHalfHeight());
			bGo = !GetWorld()->SweepSingleByObjectType(H, Foot + FVector(0, 0, 40), Foot + FVector(0, 0, Tall * 2 - 32), FQuat::Identity,
													   FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(28), Q);
		}
		if (bGo)
		{
			const float D = (Tall - Small) * (bLow ? -1 : 1);
			if (bLow)
			{
				K->SetCapsuleHalfHeight(Small);
				SetActorLocation(GetActorLocation() + FVector(0, 0, D));
			}
			else
			{
				SetActorLocation(GetActorLocation() + FVector(0, 0, D));
				K->SetCapsuleHalfHeight(Tall);
			}
			Sunk -= D; // the eyes stay where they are for now, and follow softly
			GetCharacterMovement()->MaxWalkSpeed = bLow ? 190 : 420;
		}
	}
	const float Base = K->GetUnscaledCapsuleHalfHeight() < Tall - 1 ? Small - 14 : EyeUp;
	Sunk *= FMath::Exp(-Real * 11);
	Eye->SetRelativeLocation(FVector(Eye->GetRelativeLocation().X, Eye->GetRelativeLocation().Y, Base + Sunk));
}
void AJfPlayer::NextLevel()
{
	static const TArray<FString> Levels = {TEXT("L00_Tavern"), TEXT("Slash_Test")};
	const int32 i = Levels.IndexOfByKey(UGameplayStatics::GetCurrentLevelName(this));
	UGameplayStatics::OpenLevel(this, FName(TEXT("/Game/JonF/Maps/") + Levels[(i + 1) % Levels.Num()]));
}
void AJfPlayer::Forward(float V)
{
	if (V) AddMovementInput(FRotationMatrix(FRotator(0, GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::X), V);
}
void AJfPlayer::Side(float V)
{
	if (V) AddMovementInput(FRotationMatrix(FRotator(0, GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::Y), V);
}
void AJfPlayer::Yaw(float V)
{
	if (bAim)
	{
		AimAngle = FMath::UnwindDegrees(AimAngle + V * 2.2f);
		return;
	}
	Drift.X += V;
	if (HandMouse(V, 0)) return;
	AddControllerYawInput(V * 1.1f);
}
void AJfPlayer::Pitch(float V)
{
	if (bAim) return;
	Drift.Y += V;
	if (HandMouse(0, V)) return;
	AddControllerPitchInput(-V * 1.1f);
}
void AJfPlayer::UseSword()
{
	LetGo();
	const bool bDraw = Tool != ETool::Sword;
	Tool = ETool::Sword;
	bBall = false;
	Show(true);
	if (!bDraw || bFilm) return;
	Start(TEXT("Draw"), 0);
	FadeT = 1;
	Sound(TEXT("S_Sword_Draw"), .55f, .03f);
}
void AJfPlayer::UseBall()
{
	LetGo();
	Tool = ETool::Ball;
	bBall = true;
	Held = -1;
	bQueued = false;
	Clip = nullptr;
	bLanded = true;
	AimOff();
	Show(false);
}
/** Arms and sword in the picture, or not. */
void AJfPlayer::Show(bool bOn)
{
	Hand->SetVisibility(bOn, true);
	Arms->SetVisibility(bOn);
	Trail->SetVisibility(false);
}
void AJfPlayer::AimOn()
{
	if (Tool == ETool::Sword)
	{
		bAim = true;
		Speed();
	}
}
void AJfPlayer::AimOff()
{
	bAim = false;
	Speed();
}
void AJfPlayer::Speed()
{
	UGameplayStatics::SetGlobalTimeDilation(this, Freeze > 0 ? .02f : bAim ? .10f : bSlow ? .22f : 1.f);
}
void AJfPlayer::ThrowBall()
{
	FActorSpawnParameters S;
	S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FVector F = Eye->GetForwardVector();
	if (AJfBall* B = GetWorld()->SpawnActor<AJfBall>(
			AJfBall::StaticClass(), FTransform(Eye->GetComponentLocation() + F * 45 + Eye->GetRightVector() * 14 - Eye->GetUpVector() * 12), S))
		B->Launch(F);
}
void AJfPlayer::ResetAll()
{
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->Restore();
	for (TActorIterator<AJfBall> B(GetWorld()); B; ++B) B->Destroy();
	for (TActorIterator<AJfRack> R(GetWorld()); R; ++R) R->Hang();
	LetGo();
	Note = TEXT("Back in one piece");
	NoteLeft = 1.5f;
}
void AJfPlayer::TogglePlain()
{
	bPlain = !bPlain;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->SetPlain(bPlain);
	Note = bPlain ? TEXT("Plain models") : TEXT("Textured models");
	NoteLeft = 1.5f;
}
void AJfPlayer::ToggleBlood()
{
	UJfSettings* S = UJfSettings::Get();
	if (!S) return;
	S->bBlood = !S->bBlood;
	S->Keep();
	Note = S->bBlood ? TEXT("Blood on") : TEXT("Blood off");
	NoteLeft = 1.5f;
}
void AJfPlayer::ToggleRays()
{
	UJfSettings* S = UJfSettings::Get();
	if (!S) return;
	S->bRays = !S->bRays;
	S->Apply();
	S->Keep();
	Note = S->bRays ? TEXT("Ray traced light on") : TEXT("Ray traced light off");
	NoteLeft = 1.5f;
}
void AJfPlayer::ToggleSlow()
{
	bSlow = !bSlow;
	Speed();
	Note = bSlow ? TEXT("Slow motion on") : TEXT("Slow motion off");
	NoteLeft = 1.5f;
}
void AJfPlayer::HopAll()
{
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->DoHop();
}
void AJfPlayer::NextGait()
{
	FJfMind::Gait = (FJfMind::Gait + 1) % 3;
	Note = FJfMind::Gait == 0 ? TEXT("Walk: both") : FJfMind::Gait == 1 ? TEXT("Walk: everyday") : TEXT("Walk: runway");
	NoteLeft = 1.5f;
}
void AJfPlayer::ToggleMinds()
{
	FJfMind::bOn = !FJfMind::bOn;
	Note = FJfMind::bOn ? TEXT("They do what they like") : TEXT("They stand still");
	NoteLeft = 1.5f;
}
void AJfPlayer::Talk()
{
	AJfFighter* Who = nullptr;
	double Best = 600;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) // whoever is closest says something
	{
		const double D = FVector::Dist(It->GetActorLocation(), GetActorLocation());
		if (!It->Face.Set || (It->Face.Set->Lines.IsEmpty() && !It->Voice) || It->Face.bOut || D > Best) continue;
		Best = D;
		Who = *It;
	}
	if (!Who) return;
	if (Who->Voice && Who->Voice->Speak(TEXT("talk"), true)) return;
	const TArray<FString>& L = Who->Face.Set->Lines;
	if (L.IsEmpty()) return;
	Note = L[LineNow++ % L.Num()];
	NoteLeft = 3.2f;
	Who->Face.Say(Note);
}
void AJfPlayer::XrayAll()
{
	bXray = !bXray;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->Xray(bXray);
}
void AJfPlayer::Tear()
{
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->HarmAll();
	Note = TEXT("Clothes: next damage state");
	NoteLeft = 1.6f;
}
void AJfPlayer::NextFace()
{
	++FaceNow;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		if (It->Face.Set)
		{
			It->Face.Show(FaceNow % It->Face.Set->Moods.Num(), 6);
			Note = It->Face.Set->Moods[FaceNow % It->Face.Set->Moods.Num()].Name;
			NoteLeft = 1.6f;
		}
}
void AJfPlayer::StretchAll()
{
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) It->DoStretch();
}
void AJfPlayer::Tick(float Dt)
{
	Super::Tick(Dt);
	const float Real = FMath::Min(.05f, Dt / FMath::Max(GetWorldSettings()->GetEffectiveTimeDilation(), .001f));
	Drift *= FMath::Exp(-Real * 14);
	NoteLeft -= Real;
	if (Held >= 0) Held += Real;
	if (Freeze > 0)
	{
		Freeze -= Real;
		if (Freeze <= 0)
		{
			Freeze = 0;
			Speed();
		}
	}
	if (const APlayerController* C = Cast<APlayerController>(GetController()))
	{
		if (!bAim || true)
		{
			Forward((C->IsInputKeyDown(EKeys::W) ? 1.f : 0) - (C->IsInputKeyDown(EKeys::S) ? 1.f : 0));
			Side((C->IsInputKeyDown(EKeys::D) ? 1.f : 0) - (C->IsInputKeyDown(EKeys::A) ? 1.f : 0));
		}
	}
	LiveCrouch(Real);
	MoveSword(Real);
	MoveHand(Real);
}

// ------------------------------------------------------------------------------------------------ foam ball
bool AJfBall::Moving() const
{
	return !bFree || (Ball->IsSimulatingPhysics() && Ball->GetPhysicsLinearVelocity().Size() > 40);
}
AJfBall::AJfBall()
{
	PrimaryActorTick.bCanEverTick = true;
	Ball = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ball"));
	RootComponent = Ball;
	Ball->SetCollisionProfileName(TEXT("PhysicsActor"));
	Ball->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	InitialLifeSpan = 25;
}
void AJfBall::Launch(const FVector& In)
{
	if (UStaticMesh* S = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"))) Ball->SetStaticMesh(S);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/JonF/Materials/M_JF_Foam.M_JF_Foam"))) Ball->SetMaterial(0, M);
	Ball->SetWorldScale3D(FVector(.124));
	Ball->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const AJfPlayer* Pl = Cast<AJfPlayer>(P);
	const FVector E = Pl ? Pl->Eye->GetComponentLocation() : GetActorLocation();
	FJfHit Best;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
	{
		FJfHit H;
		if (It->Trace(E, In, H) && (!Target || H.Distance < Best.Distance))
		{
			Best = H;
			Target = *It;
		}
	}
	At = Target ? Best.At : E + In * 600;
	Normal = Best.Normal;
	Soft = Best.Soft;
	Dir = (At - GetActorLocation()).GetSafeNormal();
	Left = FVector::Dist(At, GetActorLocation()) - 6.2f;
	if (!Target)
	{
		bFree = true;
		Ball->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Ball->SetSimulatePhysics(true);
		Ball->SetMassOverrideInKg(NAME_None, .2f);
		Ball->SetPhysicsLinearVelocity(In * 1100 + FVector(0, 0, 60));
	}
}
void AJfBall::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	if (bFree || !Target) return;
	if (Touch < 0)
	{
		const float S = 1000 * Dt;
		if (Left > S)
		{
			Left -= S;
			AddActorWorldOffset(Dir * S);
			return;
		}
		Touch = 0;
		SetActorLocation(At - Dir * 6.2f);
		const float Deep = .5f + 3.6f * Soft;
		Target->Ripple(At, Dir * Deep, 8.5f);
		Target->Struck(At);
		if (Target->IsWhole())
			Target->Shove(Dir);
		else
			for (AJfPiece* P : Target->Pieces)
				if (IsValid(P) && P->Skin->IsSimulatingPhysics() && FVector::Dist(P->Skin->Bounds.Origin, At) < P->Skin->Bounds.SphereRadius)
					P->Skin->AddImpulseAtLocation(Dir * 260, At);
	}
	Touch += Dt;
	const float Tc = .055f, Deep = .5f + 3.6f * Soft;
	if (Touch < Tc)
	{
		SetActorLocation(At - Dir * 6.2f + Dir * Deep * FMath::Sin(PI * Touch / Tc));
		return;
	}
	bFree = true;
	SetActorLocation(At + Normal * 8);
	Ball->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Ball->SetSimulatePhysics(true);
	Ball->SetMassOverrideInKg(NAME_None, .2f);
	Ball->SetPhysicsLinearVelocity(FMath::GetReflectionVector(Dir, Normal) * 230 + FVector(0, 0, 70));
}

// ------------------------------------------------------------------------------------------------ screen and rules
void AJfHud::DrawHUD()
{
	Super::DrawHUD();
	const AJfPlayer* P = Cast<AJfPlayer>(GetOwningPawn());
	if (!P || !Canvas || P->bFilm || P->bClean) return;
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = FMath::Max(.8f, H / 1080);
	const FVector2D C(W / 2, H / 2);
	const FLinearColor Ink(.96f, .94f, .89f, 1), Hot(1.f, .48f, .18f, 1);
	UFont* F = GEngine->GetMediumFont();
	if (P->bAim)
	{
		const float A = FMath::DegreesToRadians(P->AimAngle);
		const FVector2D D(FMath::Cos(A), -FMath::Sin(A));
		const float L = H * .36f;
		DrawLine(C.X - D.X * L, C.Y - D.Y * L, C.X + D.X * L, C.Y + D.Y * L, Hot, 3 * S);
	}
	else if (P->Tool != ETool::Hand)
	{
		DrawRect(Ink, C.X - 1.5f * S, C.Y - 1.5f * S, 3 * S, 3 * S);
		for (const FVector2D& D : {FVector2D(1, 0), FVector2D(-1, 0), FVector2D(0, 1), FVector2D(0, -1)})
			DrawLine(C.X + D.X * 7 * S, C.Y + D.Y * 7 * S, C.X + D.X * 14 * S, C.Y + D.Y * 14 * S, Ink, 2 * S);
	}
	const TCHAR* L[] = {
		P->Tool == ETool::Hand ? TEXT("Move the mouse: move the hand. Wheel: closer or further away")
							   : TEXT("Left click: light attack, cuts clothes and armor. Move the mouse as you click to choose the direction"),
		P->Tool == ETool::Hand ? (P->bTouch ? TEXT("TOUCH: the hand rests on skin and follows it. Hold left click: press. Tab or 3: rip fabric instead")
											 : TEXT("RIP: hold left click on fabric or armor, pull it and tear it. Tab or 3: touch instead"))
							   : TEXT("Hold left click, then let go: short hold splits the skin or takes off an arm, full bar cuts through everything.   V or mouse wheel click: stab"),
		P->Tool == ETool::Hand ? TEXT("") : TEXT("Hold right click: slow down and aim a heavy cut, then left click"),
		TEXT("1 sword   2 foam ball   3 hand   T plain or textured   F slow motion   B blood on or off"),
		TEXT("H hop   G stretch   E next face   Q talk   N tear   X bones   M move around   L next level   J walk   K ray tracing   R put them back "
			 "together  "
			 " WASD move   Space jump   C crouch")};
	float Y = H - 150 * S;
	for (const TCHAR* X : L)
	{
		DrawText(X, FLinearColor(0, 0, 0, .6f), 25 * S, Y + 1.5f * S, F, 1.25f * S);
		DrawText(X, Ink, 24 * S, Y, F, 1.25f * S);
		Y += 26 * S;
	}
	if (P->Charge() > 0) // fills while the click is held, and turns orange when the swing will be heavy
	{
		DrawRect(FLinearColor(0, 0, 0, .45f), C.X - 31 * S, C.Y + 29 * S, 62 * S, 8 * S);
		DrawRect(P->Charge() >= 1 ? Hot : Ink, C.X - 30 * S, C.Y + 30 * S, 60 * S * P->Charge(), 6 * S);
		if (P->Held01() > 0) // a second bar: how deep it will go. Full means through everything
		{
			DrawRect(FLinearColor(0, 0, 0, .45f), C.X - 31 * S, C.Y + 39 * S, 62 * S, 8 * S);
			DrawRect(P->Held01() >= 1 ? FLinearColor(1, .12f, .08f) : Hot, C.X - 30 * S, C.Y + 40 * S, 60 * S * P->Held01(), 6 * S);
		}
	}
	if (P->Holding() && P->Tension > .05f) // how close the fabric is to tearing
	{
		DrawRect(FLinearColor(0, 0, 0, .45f), C.X - 61 * S, H * .72f - S, 122 * S, 8 * S);
		DrawRect(P->Tension > .8f ? Hot : Ink, C.X - 60 * S, H * .72f, 120 * S * FMath::Min(1.f, P->Tension), 6 * S);
	}
	if (P->NoteLeft > 0)
	{
		float Tw, Th;
		GetTextSize(P->Note, Tw, Th, F, 2 * S);
		DrawText(P->Note, Hot, (W - Tw) / 2, H * .16f, F, 2 * S);
	}
}
AJfGameMode::AJfGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = AJfPlayer::StaticClass();
	HUDClass = AJfHud::StaticClass();
}
void AJfGameMode::Shot(const TCHAR* N)
{
	if (const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0))
		UE_LOG(LogTemp, Display, TEXT("JonF shot %s at %s looking %s"), N, *P->GetActorLocation().ToString(), *P->GetControlRotation().ToString());
	FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("JfTest") / FString(N) + TEXT(".png"), true, false);
}
void AJfGameMode::Tick(float Dt)
{
	Super::Tick(Dt);
	T += Dt / FMath::Max(GetWorldSettings()->GetEffectiveTimeDilation(), .001f);
	static const bool bTest = FParse::Param(FCommandLine::Get(), TEXT("JfTest")) || FParse::Param(FCommandLine::Get(), TEXT("JfFace")) ||
							  FParse::Param(FCommandLine::Get(), TEXT("JfStress"));
	static FString Star;
	static const bool bFilm = FParse::Value(FCommandLine::Get(), TEXT("JfFilm="), Star);
	static FString Trip;
	static const bool bTour = FParse::Value(FCommandLine::Get(), TEXT("JfTour="), Trip);
	if (bTour && (Trip == TEXT("sword") || Trip == TEXT("hand") || Trip == TEXT("touch") || Trip == TEXT("wound") || Trip == TEXT("meet")))
		Arena(Trip);
	else if (bTour && (Trip == TEXT("fight") || Trip == TEXT("gaits")))
		Show(Trip);
	else if (bTour)
		Tour(Trip);
	else if (bFilm)
		Film(Star);
	else if (bTest)
		AutoTest();
}
/** Plays by itself and takes pictures: UnrealEditor.exe JonF.uproject Slash_Test -game -JfTest */
void AJfGameMode::AutoTest()
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	TArray<AJfFighter*> F;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) F.Add(*It);
	auto Place = [](const AJfFighter& A)
	{
		return A.Who == TEXT("Brawler") ? 0 : A.Who == TEXT("Smith") ? 1 : 2;
	}; // later characters come after these two
	F.Sort([&](const AJfFighter& A, const AJfFighter& B) { return Place(A) < Place(B); });
	if (F.Num() < 2) return;
	auto Stand = [&](AJfFighter* A, float Back, float Turn, float Look)
	{
		const FVector D = A->GetActorForwardVector().RotateAngleAxis(Turn, FVector::UpVector), At = A->GetActorLocation() + D * Back;
		P->SetActorLocation(FVector(At.X, At.Y, A->GetActorLocation().Z + 4));
		C->SetControlRotation(FRotator(Look, (-D).Rotation().Yaw, 0));
	};
	struct FStep
	{
		float At;
		TFunction<void()> Do;
	};
	TArray<FStep> S;
	float t = 6;
	auto Add = [&](float Wait, TFunction<void()> D)
	{
		t += Wait;
		S.Add({t, MoveTemp(D)});
	};
	if (FParse::Param(FCommandLine::Get(), TEXT("JfStress"))) // many quick slashes at the same person, as people really play
	{
		for (int32 f = 0; f < F.Num(); ++f)
		{
			Add(1.2f, [&, f] { Stand(F[f], 170, 10, -8); });
			for (int32 k = 0; k < 14; ++k)
				Add(k ? .55f : .5f,
					[&, f, k]
					{
						Stand(F[f], 170, 10 + (k % 5 - 2) * 14, -4 - (k * 7) % 22);
						P->SwingAt((k % 2 ? -155.f : -25.f) + (k * 37) % 50 - 25, false);
					});
			Add(1.f, [&, f] { Shot(*FString::Printf(TEXT("60_stress_%d_clothes"), f)); });
			for (int32 k = 0; k < 11; ++k) // six that stop on the way, then five that go through
				Add(.8f,
					[&, f, k]
					{
						Stand(F[f], 170, 10 + (k * 23) % 50 - 25, k < 6 ? 30 - k * 17 : -10 - (k - 6) * 9);
						P->SwingAt(k % 2 ? 40.f : -10.f, true, k < 6 ? 110.f + k * 50 : 1e9f);
					});
			Add(1.6f, [&, f] { Shot(*FString::Printf(TEXT("61_stress_%d_cut"), f)); });
			Add(.3f, [&] { P->ResetAll(); });
		}
	}
	else if (FParse::Param(FCommandLine::Get(), TEXT("JfFace"))) // only eyes and faces, about 50 seconds
	{
		// Turn: how far round her the player stands. Up: how far above or below her eyes
		auto Near = [&](AJfFighter* A, float Back, float Turn, float Up)
		{
			const FVector D = A->GetActorForwardVector().RotateAngleAxis(Turn, FVector::UpVector), E = A->EyesAt();
			const FVector To = E + D * Back + FVector(0, 0, Up);
			P->GetCharacterMovement()->DisableMovement();
			P->SetActorLocation(To - (P->Eye->GetComponentLocation() - P->GetActorLocation()));
			C->SetControlRotation((E - To).Rotation());
			P->Show(false);
		};
		for (int32 w = 0; w < F.Num(); ++w)
		{
			const FString Tag = F[w]->Who.ToLower();
			auto Snap = [&, Tag](const FString& N, float Wait) { Add(Wait, [=, this] { Shot(*(Tag + TEXT("_") + N)); }); };
			Add(.4f, [=] { Near(F[w], 52, 0, 0); });
			Snap(TEXT("00_usual"), 1.6f);
			if (F[w]->Face.Set)
				for (int32 m = 0; m < F[w]->Face.Set->Moods.Num(); ++m)
				{
					Add(.15f, [=] { F[w]->Face.Show(m, .9f); });
					Snap(FString::Printf(TEXT("1%02d_%s"), m, *F[w]->Face.Set->Moods[m].Name), .35f);
				}
			const struct
			{
				const TCHAR* Name;
				float Back, Turn, Up;
			} Spots[] = {{TEXT("20_from_her_right"), 70, 35, 0}, {TEXT("21_far_right"), 80, 70, 0},	  {TEXT("22_from_her_left"), 70, -35, 0},
						 {TEXT("23_far_left"), 80, -70, 0},		 {TEXT("24_from_below"), 60, 0, -34}, {TEXT("25_from_above"), 60, 0, 34},
						 {TEXT("26_behind"), 90, 165, 5}};
			for (const auto& Q : Spots)
			{
				Add(.2f, [=] { Near(F[w], Q.Back, Q.Turn, Q.Up); });
				Snap(FString(Q.Name) + TEXT("_a"), .12f); // the eyes are there already, the head is still on its way
				Snap(FString(Q.Name) + TEXT("_b"), 1.f);
			}
			// she watches from the front while the player stands aside: the camera stays, only what she looks at moves
			Add(.2f, [=] { Near(F[w], 60, 0, 0); });
			for (int32 k = 0; k < 4; ++k)
			{
				const FVector2D Way[] = {{60, 0}, {-60, 0}, {0, 45}, {0, -45}};
				const TCHAR* N[] = {TEXT("30_eyes_her_right"), TEXT("31_eyes_her_left"), TEXT("32_eyes_up"), TEXT("33_eyes_down")};
				Add(.8f,
					[=]
					{
						const FVector D = F[w]->GetActorForwardVector(), R = D ^ FVector::UpVector;
						F[w]->Notice(F[w]->EyesAt() + D * 100 - R * Way[k].X + FVector(0, 0, Way[k].Y), .7f);
					});
				Snap(FString(N[k]) + TEXT("_a"), .13f);
				Snap(FString(N[k]) + TEXT("_b"), .5f);
			}
			Add(.6f, [=] { Near(F[w], 110, 12, 0); });
			if (F[w]->Face.Set && F[w]->Face.Set->Lines.Num()) // a sentence, one picture every .15 s
			{
				Add(.3f, [=] { F[w]->Face.Say(F[w]->Face.Set->Lines[0]); });
				for (int32 k = 0; k < 6; ++k) Snap(FString::Printf(TEXT("35_talk_%d"), k), .15f);
				Add(1.5f, [] {});
			}
			Add(.6f, [=] { P->ThrowBall(); });
			Snap(TEXT("40_ball_a"), .16f);
			Snap(TEXT("40_ball_b"), .6f);
			Snap(TEXT("40_ball_c"), .9f);
		}
		Add(.6f, [=] { P->HopAll(); });
		Add(.62f, [&] { Shot(TEXT("50_hop")); });
		Add(6.f,
			[=]
			{
				Near(F[1], 170, 0, 0);
				F[0]->Slash(P->Eye->GetComponentLocation(), (F[0]->GetActorLocation() - P->Eye->GetComponentLocation()).GetSafeNormal(),
							(F[0]->GetActorLocation() + FVector(0, 0, 30) - P->Eye->GetComponentLocation()).GetSafeNormal(), FVector::UpVector, 1,
							false);
				F[0]->Face.Feel(TEXT("clothes"));
				F[1]->Notice(F[0]->EyesAt(), 2);
				F[1]->Face.Feel(TEXT("friend"));
			});
		Add(1.f, [&] { Shot(TEXT("51_friend")); });
		Add(1.f, [&] { C->ConsoleCommand(TEXT("quit")); });
		while (Step < S.Num() && T >= S[Step].At)
		{
			S[Step].Do();
			++Step;
		}
		return;
	}
	Add(0,
		[&]
		{
			const FVector M = (F[0]->GetActorLocation() + F[1]->GetActorLocation()) / 2, D = F[0]->GetActorForwardVector();
			P->SetActorLocation(M + D * 330);
			C->SetControlRotation(FRotator(-6, (-D).Rotation().Yaw, 0));
		});
	Add(1.5f, [&] { Shot(TEXT("01_both")); });
	Add(.4f, [&] { P->TogglePlain(); });
	Add(.5f, [&] { Shot(TEXT("02_plain")); });
	Add(.3f, [&] { P->TogglePlain(); });
	Add(.3f, [&] { Stand(F[0], 190, 20, -8); });
	Add(.6f, [&] { P->SwingAt(-12, true); });
	Add(.10f, [&] { Shot(TEXT("03_swing")); });
	Add(.40f, [&] { Shot(TEXT("04_waist")); });
	Add(2.4f, [&] { Stand(F[0], 230, 40, -30); });
	Add(.4f, [&] { Shot(TEXT("05_landed")); });
	Add(.3f, [&] { Stand(F[1], 180, -15, -2); });
	Add(.5f, [&] { P->ThrowBall(); });
	Add(.12f, [&] { Shot(TEXT("06_ball")); });
	Add(.6f, [&] { P->SwingAt(-80, true); });
	Add(.35f, [&] { Shot(TEXT("07_down")); });
	Add(.5f, [&] { P->SwingAt(20, true); });
	Add(1.8f, [&] { Shot(TEXT("08_again")); });
	Add(.6f, [&] { P->ResetAll(); });
	Add(.6f, [&] { P->HopAll(); });
	Add(.62f, [&] { Shot(TEXT("09_hop")); });
	Add(6.2f, [&] { P->TogglePlain(); });
	Add(.1f, [&] { Stand(F[0], 170, -30, -20); });
	Add(.4f, [&] { P->SwingAt(8, true); });
	Add(.5f, [&] { Shot(TEXT("10_plain_waist")); });
	Add(1.6f, [&] { Shot(TEXT("11_plain_landed")); });
	Add(.3f, [&] { P->TogglePlain(); });
	Add(.1f, [&] { Shot(TEXT("12_textured_landed")); });
	Add(.3f, [&] { Stand(F[1], 190, 200, -12); });
	Add(.4f, [&] { P->SwingAt(-35, true); });
	Add(.6f, [&] { Shot(TEXT("13_back")); });
	Add(.4f, [&] { P->SwingAt(40, true); });
	Add(.5f, [&] { P->SwingAt(-70, true); });
	Add(2.f, [&] { Stand(F[1], 200, 200, -38); });
	Add(.3f, [&] { Shot(TEXT("14_pieces")); });
	Add(.4f, [&] { P->ResetAll(); });
	Add(.2f,
		[&]
		{
			Stand(F[1], 150, 20, -36);
			C->SetControlRotation(C->GetControlRotation() + FRotator(0, 7, 0));
		});
	Add(.4f, [&] { P->SwingAt(-38, true); });
	Add(.45f, [&] { Shot(TEXT("15_leg")); });
	Add(1.3f, [&] { Stand(F[1], 260, -40, -20); });
	Add(.2f, [&] { Shot(TEXT("16_leg_fell")); });
	// the arm stretch: level at 1.2 s, overhead from 2.2 to 2.8 s, in front at 3.9 s. The clip starts at t, so times are counted from there
	Add(.6f, [&] { P->ResetAll(); });
	Add(.3f,
		[&]
		{
			const FVector M = (F[0]->GetActorLocation() + F[1]->GetActorLocation()) / 2, D = F[0]->GetActorForwardVector();
			P->SetActorLocation(M + D * 250);
			C->SetControlRotation(FRotator(0, (-D).Rotation().Yaw, 0));
		});
	Add(1.7f, [&] { P->StretchAll(); }); // by now the note on the screen is gone
	Add(1.2f, [&] { Shot(TEXT("17_side")); });
	Add(1.2f, [&] { Shot(TEXT("18_overhead")); });
	Add(1.5f, [&] { Shot(TEXT("19_front")); });
	Add(1.6f, [&] { Stand(F[0], 190, 20, -8); });
	Add(.3f, [&] { P->StretchAll(); });
	Add(2.2f, [&] { P->SwingAt(-12, true); });
	Add(.35f, [&] { Shot(TEXT("20_cut_overhead")); });
	// how the chest and backside move by themselves. Look for "JonF soft" in the log
	Add(1.2f, [&] { P->ResetAll(); });
	Add(.3f, [&] { Stand(F[0], 200, 35, -6); });
	Add(1.7f, [&] { P->HopAll(); });
	Add(1.36f, // the first landing is 1.40 s into the clip, the second 2.80 s
		[&]
		{
			for (AJfFighter* A : F)
				if (A->Soft()) A->Soft()->Record(TEXT("landing"), 1.5f);
		});
	Add(.07f, [&] { Shot(TEXT("21_jiggle_a")); });
	Add(.08f, [&] { Shot(TEXT("21_jiggle_b")); });
	Add(.12f, [&] { Shot(TEXT("21_jiggle_c")); });
	Add(5.2f, // idle again: one clean knock downward, to read speed and settling from
		[&]
		{
			for (AJfFighter* A : F)
				if (A->Soft())
				{
					TArray<FVector> Mid;
					TArray<float> Size;
					A->Soft()->Middles(Mid, Size);
					A->Soft()->Record(TEXT("knock"), 1.5f);
					for (const FVector& M : Mid) A->Soft()->Kick(M, FVector(0, 0, -60), 6);
				}
		});
	Add(1.8f, // and a foam ball from the front
		[&]
		{
			TArray<FVector> Mid;
			TArray<float> Size;
			if (F[0]->Soft()) F[0]->Soft()->Middles(Mid, Size);
			Stand(F[0], 170, 15, 0);
			if (Mid.Num()) C->SetControlRotation((Mid[0] - P->Eye->GetComponentLocation()).Rotation());
		});
	Add(.3f,
		[&]
		{
			P->ThrowBall();
			if (F[0]->Soft()) F[0]->Soft()->Record(TEXT("ball"), 1.6f);
		});
	Add(.17f, [&] { Shot(TEXT("22_ball_a")); });
	Add(.10f, [&] { Shot(TEXT("22_ball_b")); });
	// her clothes, layer by layer. Aim: look at a point of a part, wherever the pose has put it
	auto Aim = [&](AJfFighter* A, const TCHAR* Part, const FVector& Rest, float Back, float Turn)
	{
		Stand(A, Back, Turn, 0);
		const FVector To = A->PartAt(Part, Rest);
		C->SetControlRotation((To - P->Eye->GetComponentLocation()).Rotation());
	};
	Add(1.f, [&] { P->ResetAll(); });
	Add(1.7f, [&] { Aim(F[0], TEXT("Top_Straps"), FVector(6.6, 8, 125), 130, 0); }); // her left strap
	Add(.3f, [&] { P->SwingAt(-10, true); });
	Add(.30f, [&] { Shot(TEXT("30_strap_a")); });
	Add(1.6f, [&] { Stand(F[0], 220, 15, -14); });
	Add(.2f, [&] { Shot(TEXT("30_strap_b")); });
	Add(.5f, [&] { P->ResetAll(); });
	Add(1.7f, [&] { Stand(F[0], 200, 0, -4); });
	Add(.3f, [&] { P->SwingAt(48, true); });
	Add(.35f, [&] { Shot(TEXT("31_diagonal_a")); });
	Add(2.2f, [&] { Stand(F[0], 240, 10, -26); });
	Add(.2f, [&] { Shot(TEXT("31_diagonal_b")); });
	Add(.5f, [&] { P->ResetAll(); });
	Add(1.7f, [&] { Aim(F[1], TEXT("Apron_Straps"), FVector(0, 13, 143), 130, 0); }); // both straps of the apron, clothes only
	Add(.3f, [&] { P->SwingAt(0, false); });
	Add(.35f, [&] { Shot(TEXT("32_apron_a")); });
	Add(1.8f, [&] { Stand(F[1], 200, 15, -10); });
	Add(.2f, [&] { Shot(TEXT("32_apron_b")); });
	Add(.4f, [&] { P->ResetAll(); });
	Add(1.7f, [&] { Stand(F[1], 180, 0, -8); });
	Add(.3f, [&] { P->SwingAt(-52, false); });
	Add(.35f, [&] { Shot(TEXT("33_clothes_only_a")); });
	Add(2.4f, [&] { Stand(F[1], 250, 15, -20); });
	Add(.2f, [&] { Shot(TEXT("33_clothes_only_b")); });
	Add(.5f, [&] { P->HopAll(); });
	Add(.62f, [&] { Shot(TEXT("34_hop_with_loose_clothes")); });
	if (F.Num() > 2) // the Scout: a strap, her cloak from behind, clothes only, then through the waist
	{
		Add(1.f, [&] { P->ResetAll(); });
		Add(1.7f, [&] { Stand(F[2], 170, 10, -2); });
		Add(.2f, [&] { Shot(TEXT("40_scout")); });
		Add(.2f, [&] { P->SwingAt(40, false); });
		Add(.35f, [&] { Shot(TEXT("41_scout_clothes_a")); });
		Add(2.f, [&] { Stand(F[2], 230, 15, -16); });
		Add(.2f, [&] { Shot(TEXT("41_scout_clothes_b")); });
		Add(.4f, [&] { P->ResetAll(); });
		Add(1.7f, [&] { Stand(F[2], 180, 180, -6); });
		Add(.2f, [&] { Shot(TEXT("42_scout_back")); });
		Add(.2f, [&] { P->SwingAt(-6, false); });
		Add(.35f, [&] { Shot(TEXT("42_scout_cloak_a")); });
		Add(2.f, [&] { Stand(F[2], 230, 170, -18); });
		Add(.2f, [&] { Shot(TEXT("42_scout_cloak_b")); });
		Add(.4f, [&] { P->ResetAll(); });
		Add(1.7f, [&] { Stand(F[2], 190, 15, -10); });
		Add(.3f, [&] { P->SwingAt(-14, true); });
		Add(.45f, [&] { Shot(TEXT("43_scout_waist_a")); });
		Add(2.2f, [&] { Stand(F[2], 260, 30, -24); });
		Add(.2f, [&] { Shot(TEXT("43_scout_waist_b")); });
		Add(.4f, [&] { P->ResetAll(); });
		Add(.6f, [&] { Stand(F[2], 210, 25, -4); });
		Add(.2f, [&] { P->HopAll(); });
		Add(1.45f, [&] { Shot(TEXT("44_scout_landing")); });
		Add(5.2f, [&] { Stand(F[2], 200, 15, -8); });
		for (int32 k = 1; k < 3; ++k) // the damage states from both sides, and a cut through a torn garment
		{
			Add(.3f, [&] { F[2]->HarmAll(); });
			Add(.4f, [&, k] { Shot(k == 1 ? TEXT("45_scout_torn") : TEXT("46_scout_badly_torn")); });
		}
		Add(.2f, [&] { Stand(F[2], 210, 180, -8); });
		Add(.4f, [&] { Shot(TEXT("46_scout_badly_torn_back")); });
		Add(.2f, [&] { Stand(F[2], 180, 10, -6); });
		Add(.3f, [&] { P->SwingAt(30, false); });
		Add(1.6f, [&] { Shot(TEXT("47_scout_torn_and_cut")); });
		Add(.3f, [&] { P->ResetAll(); });
		Add(.4f, [&] { F[2]->Xray(true); });
		Add(.4f, [&] { Shot(TEXT("48_scout_bones")); });
		Add(.2f, [&] { F[2]->Xray(false); });
		Add(.2f, [&] { Stand(F[2], 120, 10, -34); }); // both thighs, then from above on what is left standing
		Add(.5f, [&] { P->SwingAt(0, true); });
		Add(.3f, [&] { Stand(F[2], 110, 30, -46); });
		Add(.15f, [&] { Shot(TEXT("49_scout_bone_end_a")); });
		Add(.5f, [&] { Shot(TEXT("49_scout_bone_end_b")); });
		Add(1.2f, [&] { Stand(F[2], 150, 20, -50); });
		Add(.3f, [&] { Shot(TEXT("49_scout_bone_end_c")); });
		Add(.3f, [&] { P->ResetAll(); });
		for (int32 f = 0; f < 2; ++f) // the same for the other two
		{
			Add(.3f, [&, f] { Stand(F[f], 200, 15, -8); });
			Add(.3f, [&, f] { Shot(*FString::Printf(TEXT("50_%s_whole"), *F[f]->Who)); });
			Add(.2f, [&, f] { F[f]->HarmAll(); });
			Add(.3f, [&, f] { Shot(*FString::Printf(TEXT("51_%s_torn"), *F[f]->Who)); });
			Add(.2f, [&, f] { F[f]->HarmAll(); });
			Add(.3f, [&, f] { Shot(*FString::Printf(TEXT("52_%s_badly_torn"), *F[f]->Who)); });
			Add(.2f, [&, f] { F[f]->Xray(true); });
			Add(.3f, [&, f] { Shot(*FString::Printf(TEXT("53_%s_bones"), *F[f]->Who)); });
			Add(.2f, [&, f] { F[f]->Xray(false); });
		}
		Add(.2f, [&] { P->ResetAll(); });
	}
	Add(1.f, [&] { C->ConsoleCommand(TEXT("quit")); });
	while (Step < S.Num() && T >= S[Step].At)
	{
		S[Step].Do();
		++Step;
	}
}

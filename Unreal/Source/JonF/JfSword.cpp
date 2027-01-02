// The sword: light, heavy and stab, drawn from the paths in Moonfall_Moves.txt. Part of AJfPlayer.
#include "JfSword.h"
#include "JfArms.h"
#include "JfBlood.h"
#include "JfFighter.h"
#include "JfPlayer.h"
#include "JfRack.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/RootMotionSource.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"

// how it feels. Seconds and cm
static constexpr float JfReach = 200.f;							 // from the eye to the end of a cut
static constexpr float JfHoldFull = 1.0f;						 // and for one that goes through everything
static constexpr float JfHoldFor = .35f, JfHoldStart = .11f;	 // how long a click is held for a heavy attack, and when he starts to raise the sword
static constexpr float JfFadeIn = .06f, JfChain = .09f;			 // into an attack, and how soon after the hit the next one may start
static constexpr float JfStopLight = .035f, JfStopHeavy = .085f; // the moment everything stands still when a blade bites
static constexpr float JfTip = 91.5f, JfStart = 7.f;			 // the blade, from the hand

// ------------------------------------------------------------------------------------------------ paths
FJfPose FJfPose::Mix(const FJfPose& A, const FJfPose& B, float K)
{
	FJfPose O;
	O.At = FMath::Lerp(A.At, B.At, K);
	O.Turn = FQuat::Slerp(A.Turn, B.Turn, K);
	O.Two = FMath::Lerp(A.Two, B.Two, K);
	O.Left = FMath::Lerp(A.Left, B.Left, K);
	O.Nod = FMath::Lerp(A.Nod, B.Nod, K);
	O.Step = FMath::Lerp(A.Step, B.Step, K);
	return O;
}
FJfPose FJfClip::Sample(float T) const
{
	if (!Poses.Num()) return FJfPose();
	const float F = FMath::Clamp(T * Fps, 0.f, (float)Poses.Num() - 1);
	const int32 i = FMath::Min((int32)F, Poses.Num() - 1), j = FMath::Min(i + 1, Poses.Num() - 1);
	return FJfPose::Mix(Poses[i], Poses[j], F - i);
}
const FJfClip* JfMoves::Find(const FString& Name)
{
	static TMap<FString, FJfClip> All;
	static bool bRead = false;
	if (!bRead)
	{
		bRead = true;
		FString Text;
		TSharedPtr<FJsonObject> J;
		if (FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("JonF/Data/Moonfall_Moves.txt"))) &&
			FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) && J)
			for (const auto& K : J->GetObjectField(TEXT("clips"))->Values)
			{
				const TSharedPtr<FJsonObject> O = K.Value->AsObject();
				FJfClip& C = All.Add(FString(K.Key));
				C.Name = FString(K.Key);
				C.Angle = O->GetNumberField(TEXT("angle"));
				C.Hit = O->GetNumberField(TEXT("hit"));
				C.Stick = O->GetNumberField(TEXT("stick"));
				C.Fps = O->GetNumberField(TEXT("fps"));
				const auto &P = O->GetArrayField(TEXT("p")), &Q = O->GetArrayField(TEXT("q")), &L = O->GetArrayField(TEXT("left")),
						   &N = O->GetArrayField(TEXT("cam")), &W = O->GetArrayField(TEXT("two"));
				auto Num = [](const TSharedPtr<FJsonValue>& V, int32 i) { return V->AsArray()[i]->AsNumber(); };
				for (int32 i = 0; i < P.Num(); ++i)
				{
					FJfPose& D = C.Poses.AddDefaulted_GetRef();
					D.At = FVector(Num(P[i], 0), Num(P[i], 1), Num(P[i], 2));
					D.Turn = FQuat(Num(Q[i], 0), Num(Q[i], 1), Num(Q[i], 2), Num(Q[i], 3)).GetNormalized();
					D.Left = FVector(Num(L[i], 0), Num(L[i], 1), Num(L[i], 2));
					D.Nod = FVector(Num(N[i], 0), Num(N[i], 1), Num(N[i], 2));
					D.Step = Num(N[i], 3);
					D.Two = W[i]->AsNumber();
				}
			}
		UE_LOG(LogTemp, Display, TEXT("JonF sword: %d moves"), All.Num());
	}
	return All.Find(Name);
}
float JfMoves::Turned(const FJfClip& C, float T)
{
	return C.Hit <= 0 ? 0.f : FMath::Min(1.f, T / (C.Hit * .5f)) * (1 - FMath::Clamp((T - C.Hit - .12f) / .2f, 0.f, 1.f));
}
FJfPose JfMoves::Roll(const FJfPose& P, float Degrees)
{
	static const FVector Mid(0, 6, -14);
	const FQuat Q(FVector(1, 0, 0), FMath::DegreesToRadians(Degrees));
	FJfPose O = P;
	O.At = Mid + Q.RotateVector(P.At - Mid);
	O.Turn = Q * P.Turn;
	return O;
}

// ------------------------------------------------------------------------------------------------ attacks
void AJfPlayer::Sound(const TCHAR* Name, float Volume, float Spread)
{
	USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/JonF/Sounds/%s.%s"), Name, Name), nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (S) UGameplayStatics::PlaySound2D(this, S, Volume, FMath::FRandRange(1 - Spread, 1 + Spread));
	UE_LOG(LogTemp, Display, TEXT("JonF sound %.3f %s %.2f"), GetWorld()->GetRealTimeSeconds(), Name, Volume);
}
void AJfPlayer::Start(const TCHAR* Name, float Roll)
{
	const FJfClip* C = JfMoves::Find(Name);
	if (!C) return;
	FadeFrom = PoseNow;
	FadeT = 0;
	Clip = C;
	ClipT = 0;
	ClipRoll = FMath::UnwindDegrees(Roll);
	bLanded = C->Hit <= 0;
	StickLeft = 0;
}
/** The way the mouse is moving, or from right, from left and from above by turns. */
float AJfPlayer::PickAngle()
{
	if (bAim) return AimAngle;
	if (Drift.Size() > 1.2f) return FMath::RadiansToDegrees(FMath::Atan2(Drift.Y, Drift.X));
	static const float Turns[3] = {-155.f, -25.f, -90.f};
	return Turns[Combo++ % 3];
}
/** Whoever stands in front of him within reach, and nothing solid in between. */
AJfFighter* AJfPlayer::Ahead(float Far, float Wide, float& Dist) const
{
	AJfFighter* Best = nullptr;
	const FVector O = Eye->GetComponentLocation(), F = GetControlRotation().Vector().GetSafeNormal2D();
	float Least = Wide;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
	{
		if (!It->IsAlive()) continue;
		const FVector D = (It->GetActorLocation() - O) * FVector(1, 1, 0);
		const float L = D.Size(), A = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp((D / FMath::Max(L, 1.f)) | F, -1., 1.))) -
									  FMath::RadiansToDegrees(FMath::Atan2(18.f, L));
		if (L > Far || A > Least) continue;
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(JfLunge), false, this);
		for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K) Q.AddIgnoredActor(*K);
		if (GetWorld()->LineTraceSingleByChannel(H, O, It->GetActorLocation() + FVector(0, 0, 40), ECC_Visibility, Q)) continue;
		Least = A;
		Dist = L;
		Best = *It;
	}
	return Best;
}
/** A step toward whoever is in front, so the blade gets there (WPN-4). Never through walls: he walks it. Returns the step. */
FVector AJfPlayer::Lunge(float Far, float Stop, float Most, float Seconds)
{
	float L = 0;
	AJfFighter* T = Ahead(Far, bAim ? 4.f : 16.f, L);
	if (!T || L <= Stop || bFilm || !GetCharacterMovement()->IsMovingOnGround()) return FVector::ZeroVector;
	const FVector D = ((T->GetActorLocation() - Eye->GetComponentLocation()) * FVector(1, 1, 0)).GetSafeNormal() * FMath::Min(L - Stop, Most);
	const float Slow = GetWorldSettings()->GetEffectiveTimeDilation() * (bSlow && !bAim ? 1 / JfSlowSword : 1.f),
				T_ = FMath::Max(.01f, Seconds * Slow);
	TSharedPtr<FRootMotionSource_ConstantForce> R = MakeShared<FRootMotionSource_ConstantForce>();
	R->InstanceName = TEXT("Lunge");
	R->AccumulateMode = ERootMotionAccumulateMode::Override;
	R->Priority = 5;
	R->Force = D / T_;
	R->Duration = T_;
	R->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::SetVelocity;
	R->FinishVelocityParams.SetVelocity = D.GetSafeNormal() * 60;
	GetCharacterMovement()->RemoveRootMotionSource(TEXT("Lunge"));
	GetCharacterMovement()->ApplyRootMotionSource(R);
	Lock = T;
	LockLeft = Seconds;
	return D;
}
float AJfPlayer::PowerOf(float Seconds)
{
	// a short pull takes off an arm or splits a belly. Only a full one goes through a trunk
	const float a = FMath::Clamp((Seconds - JfHoldFor) / (JfHoldFull - JfHoldFor), 0.f, 1.f);
	return a >= 1 ? 1e9f : 105 + 255 * a * a;
}
float AJfPlayer::Held01() const
{
	return Held < JfHoldFor ? 0.f : FMath::Clamp((Held - JfHoldFor) / (JfHoldFull - JfHoldFor), 0.f, 1.f);
}
void AJfPlayer::SwingAt(float Angle, bool bHeavy, float Power)
{
	SwingPower = bHeavy ? Power : 0.f;
	SwingAngle = FMath::UnwindDegrees(Angle);
	Blow = bHeavy ? EBlow::Heavy : EBlow::Light;
	Held = -1;
	bQueued = false;
	const float Steep = FMath::Abs(FMath::FindDeltaAngleDegrees(SwingAngle, -90.f));
	const TCHAR* Name = bHeavy						  ? TEXT("Heavy")
						: Steep < 36				  ? TEXT("Light_Down")
						: FMath::Abs(SwingAngle) > 90 ? TEXT("Light_Fore")
													  : TEXT("Light_Back");
	const FJfClip* C = JfMoves::Find(Name);
	Start(Name, C ? SwingAngle - C->Angle : 0);
	const float Hit = C ? C->Hit : .2f;
	const FVector Step = bHeavy ? Lunge(360, 108, 210, Hit) : Lunge(250, 112, 90, Hit);
	const FVector O = Eye->GetComponentLocation() + Step, F = Eye->GetForwardVector(), R = Eye->GetRightVector(), U = Eye->GetUpVector();
	const float A = FMath::DegreesToRadians(SwingAngle), Wide = bHeavy ? .62f : .42f;
	const FVector D = R * FMath::Cos(A) + U * FMath::Sin(A);
	CutEye = O;
	CutA = (F - D * Wide).GetSafeNormal();
	CutB = (F + D * Wide).GetSafeNormal();
	CutWay = D;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) // the cut is worked out while the blade is still on its way
		if (!It->IsWhole() || FVector::Dist(It->GetActorLocation(), O) < JfReach + 250) It->Ready(O, CutA, CutB, JfReach, bHeavy, SwingPower);
	Sound(bHeavy ? TEXT("S_Sword_Heavy") : TEXT("S_Sword_Light"), bHeavy ? .9f : .6f, .07f);
}
/** Straight ahead, edge down. It cuts a slit into clothes and sinks in. */
void AJfPlayer::Stab()
{
	if (Tool != ETool::Sword || Held >= 0) return;
	if (Clip && !bLanded)
	{
		bQueued = bQueuedStab = true;
		return;
	}
	Blow = EBlow::Stab;
	SwingPower = 0;
	bQueued = false;
	Start(TEXT("Stab"), 0);
	const float Hit = Clip ? Clip->Hit : .25f;
	const FVector Step = Lunge(330, 118, 190, Hit);
	CutEye = Eye->GetComponentLocation() + Step;
	const FVector F = Eye->GetForwardVector(), U = Eye->GetUpVector();
	CutA = (F + U * .035f).GetSafeNormal();
	CutB = (F - U * .035f).GetSafeNormal();
	CutWay = F;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		if (!It->IsWhole() || FVector::Dist(It->GetActorLocation(), CutEye) < JfReach + 250)
			It->Ready(CutEye, CutA, CutB, JfReach, false, SwingPower);
	Sound(TEXT("S_Sword_Stab"), .7f, .05f);
}
/** The blade arrives. */
void AJfPlayer::Land()
{
	bool bCut = false, bTouched = false;
	FJfHit Skin;
	AJfFighter* Poor = nullptr;
	if (Blow == EBlow::Stab)
		for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		{
			FJfHit H;
			if (FVector::Dist(It->GetActorLocation(), CutEye) < JfReach + 60 && It->Trace(CutEye, CutWay, H) && H.Distance < JfReach - 20 &&
				(!Poor || H.Distance < Skin.Distance))
			{
				Skin = H;
				Poor = *It;
			}
		}
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		if (!It->IsWhole() || FVector::Dist(It->GetActorLocation(), CutEye) < JfReach + 250)
			bCut |= It->Slash(CutEye, CutA, CutB, CutWay, JfReach, Blow == EBlow::Heavy, SwingPower);
	if (Poor)
	{
		// the skin goes in first, then it gives way, and the body is pushed back
		Poor->Ripple(Skin.At, CutWay * (1.6f + 1.6f * Skin.Soft), 7);
		Poor->Shove(CutWay * 1.3);
		Poor->Wound(Skin.At, CutWay);
		StickLeft = Clip ? Clip->Stick : 0;
		Stuck = Poor;
		StuckAt = Skin.At;
		bCut = true;
	}
	if (!bCut) // somebody was touched although nothing came off
		for (TActorIterator<AJfFighter> It(GetWorld()); It && !bTouched; ++It)
		{
			FJfHit H;
			bTouched = FVector::Dist(It->GetActorLocation(), CutEye) < JfReach && It->Trace(CutEye, (CutA + CutB).GetSafeNormal(), H) &&
					   H.Distance < JfReach;
		}
	int32 Threads = 0;
	for (TActorIterator<AJfRack> It(GetWorld()); It; ++It) Threads += It->Slash(CutEye, CutA, CutB, Blow == EBlow::Stab ? JfReach - 20 : JfReach);
	if (Threads) Sound(TEXT("S_Cloth_Cut"), .7f, .08f);
	if (bCut || bTouched)
	{
		Freeze = Blow == EBlow::Heavy ? JfStopHeavy : Blow == EBlow::Stab ? .05f : JfStopLight;
		Drag = Blow == EBlow::Heavy ? .09f : .05f; // the blade works its way through
		Kick += FVector(-.8f, FMath::FRandRange(-.5f, .5f), FMath::FRandRange(-.8f, .8f)) * (Blow == EBlow::Heavy ? 2.4f : 1.f);
		Speed();
		Sound(Blow == EBlow::Heavy	? TEXT("S_Sword_Hit_Heavy")
			  : Blow == EBlow::Stab ? TEXT("S_Sword_Hit_Stab")
									: TEXT("S_Sword_Hit_Light"),
			  .85f, .06f);
		return;
	}
	if (Threads) return;
	// a wall, a table, a post: it rings and springs back
	FCollisionQueryParams Q(SCENE_QUERY_STAT(JfClang), true, this);
	for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K) Q.AddIgnoredActor(*K);
	FHitResult Near;
	for (int32 i = 0; i <= 6; ++i)
	{
		const FVector D = FMath::Lerp(CutA, CutB, i / 6.f).GetSafeNormal();
		FHitResult H;
		if (GetWorld()->LineTraceSingleByChannel(H, CutEye, CutEye + D * 138, ECC_Visibility, Q) &&
			(!Near.bBlockingHit || H.Distance < Near.Distance))
			Near = H;
	}
	if (!Near.bBlockingHit) return;
	AJfSplash::Sparks(this, Near.ImpactPoint + Near.ImpactNormal * 1.5, Near.ImpactNormal);
	Sound(TEXT("S_Sword_Clang"), Blow == EBlow::Heavy ? .9f : .65f, .08f);
	Kick += FVector(1.6f, FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.6f, 1.6f));
	Drag = .04f;
	bBounce = true;
}
/** Everything the sword and the arms do in one frame. Real: seconds as the player feels them. */
void AJfPlayer::MoveSword(float Real)
{
	const bool bOut = Tool == ETool::Sword || (Clip && Clip->Name == TEXT("Away"));
	float Step = Real * (bSlow && !bAim ? GetWorldSettings()->GetEffectiveTimeDilation() * JfSlowSword : 1.f);
	if (Freeze > 0)
		Step = Real * .06f;
	else if (Drag > 0)
	{
		Drag -= Real;
		Step *= .45f;
	}
	// a held click raises the sword
	if (Held >= JfHoldStart && Tool == ETool::Sword && (!Clip || (bLanded && Clip->Name != TEXT("Charge") && ClipT > Clip->Hit + JfChain)))
		Start(TEXT("Charge"), 0);
	FJfPose P = JfMoves::Find(TEXT("Idle")) ? JfMoves::Find(TEXT("Idle"))->Sample(0) : FJfPose();
	if (Clip)
	{
		float Next = ClipT + Step;
		if (StickLeft > 0)
		{
			StickLeft -= Step;
			Next = ClipT + Step * .08f;
			if (StickLeft <= 0 && Stuck.IsValid()) // out again: the skin follows the blade a little and jumps back
			{
				Stuck->Ripple(StuckAt, -CutWay * 1.1, 6);
				AJfSplash::At(Stuck.Get(), StuckAt, -CutWay * 130 + FVector(0, 0, 60));
				Sound(TEXT("S_Sword_Out"), .55f, .06f);
				Stuck = nullptr;
			}
		}
		if (!bLanded && Next >= Clip->Hit)
		{
			bool bReady = true;
			if (Next < Clip->Hit + .6f) // if the sums need a little longer, it lands a few frames later instead of making the game wait
				for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) bReady &= It->IsReady();
			WaitFor += Real;
			if (bReady || WaitFor > 1)
			{
				bLanded = true;
				Land();
			}
			else
				Next = FMath::Max(ClipT, Clip->Hit - .004f);
		}
		else
			WaitFor = 0;
		ClipT = Next;
		if (bBounce)
		{
			bBounce = false;
			Start(TEXT("Bounce"), 0);
		}
		if (Clip->Name == TEXT("Charge"))
			P = Clip->Sample(FMath::Min(ClipT, Clip->Length()));
		else if (ClipT >= Clip->Length())
		{
			const bool bAway = Clip->Name == TEXT("Away");
			P = Clip->Sample(Clip->Length());
			FadeFrom = P;
			FadeT = 1;
			Clip = nullptr;
			if (bAway) Hand->SetVisibility(false, true);
		}
		else
			P = JfMoves::Roll(Clip->Sample(ClipT), ClipRoll * JfMoves::Turned(*Clip, ClipT));
		if (bQueued && bLanded && (!Clip || ClipT > Clip->Hit + JfChain) && StickLeft <= 0)
		{
			bQueued = false;
			if (bQueuedStab)
				Stab();
			else
				SwingAt(PickAngle(), false);
			bQueuedStab = false;
			if (Clip) P = JfMoves::Roll(Clip->Sample(0), 0);
		}
	}
	else if (bAim) // the blade lies along the line of the cut
	{
		const float A = FMath::DegreesToRadians(AimAngle);
		const FVector S(0, FMath::Cos(A), FMath::Sin(A)), B = (FVector(.45, 0, .2) - S).GetSafeNormal();
		P.At = FVector(44, 4, -17) - S * 17;
		P.Turn = FRotationMatrix::MakeFromZX(B, FVector::ForwardVector * .4 + S).ToQuat();
	}
	if (FadeT < 1)
	{
		FadeT = FMath::Min(1.f, FadeT + Step / JfFadeIn);
		P = FJfPose::Mix(FadeFrom, P, FMath::SmoothStep(0.f, 1.f, FadeT));
	}
	PoseNow = P;
	// breath, steps, and the weight of the blade when he looks around
	const float Busy = Clip ? .25f : 1.f, T = GetWorld()->GetTimeSeconds(),
				Walk = FMath::Clamp(GetVelocity().Size2D() / 420, 0., 1.) * (GetCharacterMovement()->IsMovingOnGround() ? 1 : .2f);
	StepT += Real * 2 * PI * 1.9f * FMath::Max(.0f, Walk);
	Sway = FMath::Lerp(Sway, FVector2D(FMath::Clamp(Drift.X, -9., 9.), FMath::Clamp(Drift.Y, -9., 9.)), 1 - FMath::Exp(-Real * 11));
	Fall = FMath::Lerp(Fall, FMath::Clamp((float)GetVelocity().Z / 420, -1.2f, 1.f), 1 - FMath::Exp(-Real * 9));
	P.At += FVector(0, -Sway.X * .38, -Sway.Y * .30) +
			FVector(0, FMath::Sin(StepT * .5f) * 1.5f * Walk,
					-FMath::Abs(FMath::Cos(StepT * .5f)) * 1.3f * Walk + FMath::Sin(T * 1.7f) * .35f - Fall * 2.2f) *
				Busy;
	P.Turn = FQuat(FVector(1, 0, 0), FMath::DegreesToRadians(-Sway.X * .9f + FMath::Sin(StepT * .5f) * 1.6f * Walk)) *
			 FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(Sway.Y * .7f + FMath::Sin(T * 1.7f + .6f) * .5f)) * P.Turn;
	if (Clip && Clip->Name == TEXT("Charge") && ClipT > JfHoldFor)
		P.At += FVector(0, FMath::Sin(T * 47) * .16, FMath::Sin(T * 53 + 1) * .16); // ready to go
	// close to a wall he pulls it in, so it never sticks in the stone
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(JfRoomForSword), false, this);
		for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K) Q.AddIgnoredActor(*K);
		FHitResult H;
		const FVector O = Eye->GetComponentLocation(), F = Eye->GetForwardVector();
		const float Room = GetWorld()->SweepSingleByChannel(H, O, O + F * 100, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(9), Q)
							   ? H.Distance
							   : 100.f;
		Tuck = FMath::Lerp(Tuck, bFilm || (Clip && Clip->Hit > 0 && !bLanded) ? 0.f : FMath::Clamp((88 - Room) / 50, 0.f, 1.f),
						   1 - FMath::Exp(-Real * 12));
		P.At += FVector(-15, 5, -5) * Tuck;
		P.Turn = FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(-34 * Tuck)) * P.Turn;
	}
	const FVector Blade = P.Turn.GetAxisZ(), Edge = P.Turn.GetAxisX();
	Hand->SetRelativeLocationAndRotation(P.At, P.Turn);
	if (bOut && Arms->IsVisible())
	{
		const FJfHandPose R = Arms->Holding(0, P.At, Blade, Edge), L2 = Arms->Holding(1, P.At, Blade, Edge, 12.8f);
		FJfHandPose L = Arms->Empty(1, P.Left + FVector(0, 0, FMath::Sin(T * 1.7f) * .4f), FVector(.9, .35, .25), FVector(.1, .95, -.25), .55f);
		if (P.Two > 0)
		{
			L.Wrist = FMath::Lerp(L.Wrist, L2.Wrist, P.Two);
			if (P.Two > .5f) L.Turn = L2.Turn;
			for (int32 i = 0; i < 5; ++i) L.Curl[i] = FMath::Lerp(L.Curl[i], L2.Curl[i], P.Two);
		}
		Arms->Solve(R, L);
	}
	// the head
	Kick *= FMath::Exp(-Real * 13);
	KickNow = FMath::Lerp(KickNow, Kick, 1 - FMath::Exp(-Real * 45));
	const FVector N = bFilm ? FVector::ZeroVector : (P.Nod + KickNow);
	Eye->ClearAdditiveOffset();
	if (!N.IsNearlyZero(.01)) Eye->AddAdditiveOffset(FTransform(FRotator(N.X, N.Y, N.Z), FVector(FMath::Abs(P.Step) * .25f, 0, 0)), 0);
	// he keeps his eyes on whoever he goes for
	if (LockLeft > 0 && Lock.IsValid() && Controller && !bFilm)
	{
		LockLeft -= Real;
		const float Off =
			FMath::FindDeltaAngleDegrees(GetControlRotation().Yaw, (Lock->GetActorLocation() - Eye->GetComponentLocation()).Rotation().Yaw);
		if (FMath::Abs(Off) < 20) Controller->SetControlRotation(GetControlRotation() + FRotator(0, Off * FMath::Min(1.f, Real * 7), 0));
	}
	MoveTrail(Real, P);
}
/** A flat streak of light where the edge has just been. */
void AJfPlayer::MoveTrail(float Real, const FJfPose& P)
{
	static const float Life = .11f;
	for (FJfStreak& S : Streak) S.Age += Real;
	Streak.RemoveAll([](const FJfStreak& S) { return S.Age > Life; });
	const FTransform E = Eye->GetComponentTransform();
	const bool bFast = Clip && Clip->Hit > 0 && Blow != EBlow::Stab && ClipT > Clip->Hit - .075f && ClipT < Clip->Hit + .085f && Tool == ETool::Sword;
	if (bFast)
	{
		const int32 Steps = 5;
		for (int32 i = 1; i <= Steps; ++i) // the blade moves half a meter per frame, so the path in between is filled in
		{
			const float t = FMath::Lerp(TrailT < 0 ? ClipT : TrailT, ClipT, (float)i / Steps);
			const FJfPose Q = JfMoves::Roll(Clip->Sample(t), ClipRoll * JfMoves::Turned(*Clip, t));
			const FVector B = Q.Turn.GetAxisZ();
			Streak.Add({E.TransformPosition(Q.At + B * 34), E.TransformPosition(Q.At + B * JfTip), Real * (1 - (float)i / Steps)});
		}
		TrailT = ClipT;
	}
	else
		TrailT = -1;
	Trail->SetVisibility(Streak.Num() > 1);
	if (Streak.Num() < 2) return;
	TArray<FVector> V, N;
	TArray<FVector2D> U;
	TArray<int32> T;
	for (const FJfStreak& S : Streak)
	{
		V.Append({S.A, S.B});
		N.Append({FVector::UpVector, FVector::UpVector});
		const float a = FMath::Clamp(S.Age / Life, 0.f, 1.f);
		U.Append({FVector2D(a, 0), FVector2D(a, 1)});
	}
	for (int32 i = 0; i + 1 < Streak.Num(); ++i) T.Append({i * 2, i * 2 + 1, i * 2 + 3, i * 2, i * 2 + 3, i * 2 + 2});
	Trail->SetWorldTransform(FTransform::Identity);
	Trail->CreateMeshSection_LinearColor(0, V, T, N, U, {}, {}, {}, {}, {}, false);
}
float AJfPlayer::Charge() const
{
	return Held < JfHoldStart ? 0.f : FMath::Clamp(Held / JfHoldFor, 0.f, 1.f);
}
void AJfPlayer::Fire()
{
	if (Tool == ETool::Ball)
	{
		ThrowBall();
		return;
	}
	if (Tool == ETool::Hand)
	{
		TakeHold();
		return;
	}
	if (bAim) // an aimed cut is always a heavy one
	{
		if (!Clip || bLanded) SwingAt(AimAngle, true);
		return;
	}
	Held = 0;
}
void AJfPlayer::FireUp()
{
	if (Tool == ETool::Hand) LetGo();
	if (Held < 0) return;
	const bool bHeavy = Held >= JfHoldFor;
	const float Power = PowerOf(Held);
	Held = -1;
	if (Tool != ETool::Sword) return;
	const bool bCharging = Clip && Clip->Name == TEXT("Charge");
	if (!bHeavy && Clip && !bCharging && (!bLanded || ClipT < Clip->Hit + JfChain)) // one click ahead is remembered
	{
		bQueued = true;
		bQueuedStab = false;
		return;
	}
	float A = PickAngle();
	if (bHeavy && Drift.Size() <= 1.2f && !bAim) A = Combo % 2 ? -118.f : -62.f;
	SwingAt(A, bHeavy, Power);
}

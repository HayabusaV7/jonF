// The free hand: it goes where the mouse goes, takes hold of fabric, pulls it, and tears it. Part of AJfPlayer.
// Two ways, key Tab: RIP takes clothes, armor and cloth, never skin or underwear (SAFE-2). TOUCH lays the hand on her, and she decides what she
// makes of that, see JfTouch.cpp.
#include "JfArms.h"
#include "JfFighter.h"
#include "JfGarment.h"
#include "JfPlayer.h"
#include "JfRack.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"

static constexpr float JfNearest = 30.f, JfFarthest = 84.f; // how far the hand can go, in cm from the eyes
static constexpr float JfHold = 1.f;						// how fast it follows the mouse
static constexpr float JfFinger = 8.f;						// from the palm to the fingertips

void AJfPlayer::UseHand()
{
	if (Tool == ETool::Hand)
	{
		SwitchHand();
		return;
	}
	AimOff();
	Held = -1;
	bQueued = false;
	if (Tool == ETool::Sword)
	{
		Start(TEXT("Away"), 0);
		Sound(TEXT("S_Sword_Away"), .5f, .03f);
	}
	Tool = ETool::Hand;
	bBall = false;
	Arms->SetVisibility(!bFilm);
	HandAt = HandNow = FVector(50, 12, -14);
	HandV = FVector::ZeroVector;
	Close = 0;
}
void AJfPlayer::SwitchHand()
{
	if (Tool != ETool::Hand) return;
	LetGo();
	bTouch = !bTouch;
	Feels = nullptr;
	Say(bTouch ? TEXT("Hand: touch") : TEXT("Hand: rip fabric and armor"));
}
/** Skin draws the hand in from a few centimeters away. It then follows her shape, and the mouse moves it over her. True while it is on her. */
bool AJfPlayer::MoveTouch(float Real, const FTransform& E)
{
	TouchOff -= Real;
	if (!bTouch || Tool != ETool::Hand || TouchOff > 0)
	{
		if (bTouch && TouchOff > 0) HandAt = FMath::Lerp(HandAt, FVector(42, 17, -17), 1 - FMath::Exp(-Real * 9)); // he takes it back
		Feels = nullptr;
		return false;
	}
	const FVector Way = E.GetUnitAxis(EAxis::X);
	FVector Want = E.TransformPosition(HandAt);
	AJfFighter* Was = Feels.Get();
	AJfFighter* On = nullptr;
	FVector At = FVector::ZeroVector, Out = FVector::UpVector;
	double Best = 1e9;
	for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K)
	{
		if (!K->IsWhole() || FVector::Dist(K->GetActorLocation(), Want) > 150) continue;
		const FTransform B = K->Body->GetComponentTransform();
		// he only has to point at her: the hand reaches out by itself until it finds her
		for (double X = FMath::Max(HandAt.X - 24, 16.); X <= FMath::Min(HandAt.X + 24, JfFarthest + 4.); X += 4)
		{
			FVector3f P, N;
			const FVector Q = E.TransformPosition(HandAt * (X / FMath::Max(HandAt.X, 1.)));
			if (!K->BodyCloud().Closest(FVector3f(B.InverseTransformPosition(Q)), 24, P, N)) continue;
			const FVector W = B.TransformPosition(FVector(P)), O = B.TransformVectorNoScale(FVector(N)).GetSafeNormal();
			const double D = FVector::Dist(W, Q), Deep = (Q - W) | O;
			if (D > (*K == Was ? 10 : 7) && Deep > 0) continue;
			if (O.X * Way.X + O.Y * Way.Y > .5 || (O | Way) > .8) break; // the far side of her
			if (D + X * .2 < Best)
			{
				Best = D + X * .2;
				On = *K;
				At = W;
				Out = O;
				Want = Q;
			}
			break;
		}
	}
	if (!On)
	{
		Feels = nullptr;
		return false;
	}
	const FString Z = On->ZoneAt(At);
	// the magnet never pulls him to a place where he should not be. He gets there only by himself
	if (On != Was && (Z == TEXT("chest") || Z == TEXT("seat") || Z == TEXT("lap")) && FVector::Dist(Want, E.TransformPosition(HandAt)) > 6)
	{
		Feels = nullptr;
		return false;
	}
	const FTransform B = On->Body->GetComponentTransform();
	if (On != Was)
	{
		FeelOut = Out;
		Local = B.InverseTransformPosition(At);
	}
	// over hair the hand lies higher than the skin under it
	const double Over = (Z == TEXT("head") ? 3.4 : 1.7) - (bGrip ? 1.1 : 0);
	const FVector Old = B.TransformPosition(Local);
	const FVector Now = FMath::Lerp(Old, At, 1 - FMath::Exp(-Real * 22));
	FeelOut = FMath::Lerp(FeelOut, Out, 1 - FMath::Exp(-Real * 14)).GetSafeNormal();
	FeelAt = Now;
	Local = B.InverseTransformPosition(Now);
	if (!On->Touch(Now, FeelOut, (float)FVector::Dist(Old, Now), Real, bGrip)) // she does not want that
	{
		TouchOff = 1.1f;
		Feels = nullptr;
		const FVector Off = E.InverseTransformVectorNoScale(FeelOut);
		HandV = Off * 240 + FVector(-60, 40, -30);
		HandAt += Off * 16;
		HandAt.X = FMath::Clamp(HandAt.X, (double)JfNearest, (double)JfFarthest);
		Kick += FVector(.6f, FMath::FRandRange(-1.2f, 1.2f), .5f);
		Sound(TEXT("S_Cloth_Grab"), .7f, .1f);
		return false;
	}
	Feels = On;
	HandV = FVector::ZeroVector;
	HandNow = FMath::Lerp(HandNow, E.InverseTransformPosition(Now + FeelOut * Over), 1 - FMath::Exp(-Real * 26));
	HandAt.X = FMath::Lerp(HandAt.X, FMath::Clamp(HandNow.X, (double)JfNearest, (double)JfFarthest),
						   1 - FMath::Exp(-Real * 8)); // the depth comes from her shape
	return true;
}
/** The mouse moves the hand. At the edge of his view he turns along. */
bool AJfPlayer::HandMouse(float X, float Y)
{
	if (Tool != ETool::Hand) return false;
	if (X == 0 && Y == 0) return true;
	const float Wide = HandAt.X * .78f, High = HandAt.X * .50f, K = JfHold * HandAt.X / 50;
	HandAt.Y += X * K;
	HandAt.Z += Y * K;
	const float OverX = HandAt.Y - FMath::Clamp(HandAt.Y, -Wide, Wide), OverY = HandAt.Z - FMath::Clamp(HandAt.Z, -High, High * .8);
	HandAt.Y -= OverX;
	HandAt.Z -= OverY;
	AddControllerYawInput(OverX / K * .8f);
	AddControllerPitchInput(-OverY / K * .8f);
	return true;
}
void AJfPlayer::Reach(float V)
{
	if (Tool != ETool::Hand || !V) return;
	if (V < 0 && Feels.IsValid()) TouchOff = .5f; // the wheel takes it off her
	HandAt.X = FMath::Clamp(HandAt.X + V * 4.5, JfNearest, JfFarthest);
}
void AJfPlayer::TakeHold()
{
	bGrip = true;
	if (bTouch) return;
	if (Cloth.IsValid() || Tugging.IsValid()) return;
	const FTransform E = Eye->GetComponentTransform();
	const FVector Palm = E.TransformPosition(HandNow), From = E.GetLocation(), Way = (Palm - From).GetSafeNormal(), Tips = Palm + Way * JfFinger;
	// loose cloth first: what hangs, what lies on the floor, curtains
	AJfGarment* Best = nullptr;
	float Near = 13;
	FVector At = Tips;
	for (TActorIterator<AJfGarment> It(GetWorld()); It; ++It)
	{
		FVector P;
		const float D = It->Near(Tips, Near, P);
		if (D >= Near) continue;
		Near = D;
		Best = *It;
		At = P;
	}
	// what somebody wears
	AJfFighter* Who = nullptr;
	FJfHit Hit;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
	{
		FJfHit H;
		if (!It->IsWhole() || FVector::Dist(It->GetActorLocation(), From) > 260 || !It->Trace(From, Way, H)) continue;
		if (H.Distance > FMath::Min((Tips - From).Size() + 34, JfFarthest + 16) || (Who && H.Distance > Hit.Distance)) continue;
		Who = *It;
		Hit = H;
	}
	const int32 Layer = Who && Who->Info->Parts.IsValidIndex(Hit.Part) ? Who->Info->Parts[Hit.Part].Layer : -1;
	if (Who && Layer >= 0 && Who->Info->Layers[Layer].Order > 0 && (!Best || FVector::Dist(Hit.At, Tips) < Near) && Who->Pull(Hit.At, Layer))
	{
		Tugging = Who;
		TugAt = Hit.At;
		HandAt = E.InverseTransformPosition(Hit.At - Way * (JfFinger - 1)); // the hand goes to what it takes
		return;
	}
	if (Best) Hold(Best, At);
}
void AJfPlayer::Hold(AJfGarment* G, const FVector& At)
{
	if (!G || !G->Grab(At)) return;
	Cloth = G;
	TugOff = (Eye->GetComponentTransform().InverseTransformPosition(At) - HandNow).GetClampedToMaxSize(JfFinger + 2);
	GripTurn = Eye->GetComponentQuat();
	G->OnTear = [this](int32 Threads, bool bOff) { OnTear(Threads, bOff); };
	Sound(TEXT("S_Cloth_Grab"), .5f, .08f);
	if (AJfFighter* F = G->Owner_; F && F->IsWhole() && G->OnBody())
	{
		if (F->Mind) F->Mind->Hold(3);
		F->Notice(Eye->GetComponentLocation(), 3);
	}
}
void AJfPlayer::LetGo()
{
	bGrip = false;
	Tugging = nullptr;
	if (Cloth.IsValid()) Cloth->LetGo();
	Cloth = nullptr;
	Tension = 0;
}
void AJfPlayer::OnTear(int32 Threads, bool bOff)
{
	TornNow += Threads;
	if (bOff)
		Sound(TEXT("S_Cloth_Rip_Off"), .9f, .06f);
	else if (RipWait <= 0)
	{
		Sound(FMath::RandBool() ? TEXT("S_Cloth_Rip_1") : TEXT("S_Cloth_Rip_2"), FMath::Clamp(.35f + Threads * .06f, .35f, .8f), .12f);
		RipWait = .13f;
	}
	Kick += FVector(FMath::FRandRange(-.3f, .3f), FMath::FRandRange(-.3f, .3f), 0) * (bOff ? 3.f : 1.f);
	if (bOff) HandV += (HandAt - HandNow).GetSafeNormal() * 160; // it gives all at once
	if (AJfFighter* F = Cloth.IsValid() ? Cloth->Owner_.Get() : nullptr; F && F->IsWhole())
	{
		F->Face.Feel(TEXT("clothes"));
		F->Shove(Eye->GetForwardVector() * (bOff ? .8 : .1));
	}
	UE_LOG(LogTemp, Display, TEXT("JonF tear %.3f: %d threads%s"), GetWorld()->GetTimeSeconds(), Threads,
		   bOff ? TEXT(", a piece came off") : TEXT(""));
}
void AJfPlayer::MoveHand(float Real)
{
	RipWait -= Real;
	if (Tool != ETool::Hand) return;
	const FTransform E = Eye->GetComponentTransform();
	// the cloth she wears is ready to be held
	if (Tugging.IsValid())
	{
		if (AJfGarment* G = Tugging->Tugged.Get())
		{
			FVector At;
			if (G->Near(TugAt, 14, At) < 14) Hold(G, At);
			Tugging->Tugged = nullptr;
			Tugging = nullptr;
		}
		else if (!Tugging->Tugging())
			Tugging = nullptr;
	}
	if (Cloth.IsValid() && Cloth->InHand.IsValid() && Cloth->InHand.Get() != Cloth.Get())
		Cloth = Cloth->InHand.Get(); // now he holds the piece that came off
	if (Cloth.IsValid() && !Cloth->Net.Held()) Cloth = nullptr;
	const bool bFeels = MoveTouch(Real, E);
	// stretched cloth holds the hand back
	FVector Goal = HandAt;
	const float Pull = Cloth.IsValid() ? Cloth->Net.Pull : 0.f;
	Tension = FMath::Lerp(Tension, Pull, 1 - FMath::Exp(-Real * 18));
	const float Stiff = 190, Damp = 22 + 30 * Tension;
	if (!bFeels) HandV += ((Goal - HandNow) * Stiff * (1 - .55f * Tension) - HandV * Damp) * Real;
	HandNow += HandV * Real;
	// it stops at walls and at skin
	const FVector O = E.GetLocation();
	FVector W = E.TransformPosition(HandNow);
	if (!bFeels)
	{
		FCollisionQueryParams Q(SCENE_QUERY_STAT(JfHandRoom), false, this);
		for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K) Q.AddIgnoredActor(*K);
		FHitResult H;
		if (GetWorld()->SweepSingleByChannel(H, O, W, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(5), Q))
			W = O + (W - O).GetSafeNormal() * FMath::Max(H.Distance, 18.f);
		for (TActorIterator<AJfFighter> K(GetWorld()); K; ++K)
		{
			if (!K->IsWhole() || FVector::Dist(K->GetActorLocation(), W) > 130) continue;
			const FTransform B = K->Body->GetComponentTransform();
			const FJfCloud& C = K->BodyCloud();
			for (int32 i = 0; i < 2; ++i)
			{
				const FVector Tip = W + E.GetUnitAxis(EAxis::X) * (i ? JfFinger * .8f : 0);
				FVector3f At, Out;
				const FVector L = B.InverseTransformPosition(Tip);
				if (!C.Closest(FVector3f(L), 99, At, Out)) continue;
				const float Deep = (FVector3f(L) - At) | Out, Want = 2.6f;
				if (Deep < Want && Deep > -9) W += B.TransformVectorNoScale(FVector(Out)) * (Want - Deep);
			}
		}
		const FVector Back = E.InverseTransformPosition(W);
		if (!Back.Equals(HandNow, .05)) HandV *= FMath::Exp(-Real * 20);
		HandNow = Back;
	}
	if (Cloth.IsValid())
	{
		const FQuat Spin = E.GetRotation() * GripTurn.Inverse();
		Cloth->Carry(E.TransformPosition(HandNow + TugOff), Spin);
		if (AJfFighter* F = Cloth->Owner_; F && F->IsWhole() && Cloth->OnBody())
		{
			// she is pulled along, leans against it, and does not like it
			const FVector D = (E.TransformPosition(HandNow + TugOff) - Cloth->Net.GripHome()).GetSafeNormal2D();
			F->Shove(D * Tension * Real * 5);
			if (F->Mind) F->Mind->Hold(2);
			F->Notice(Eye->GetComponentLocation(), 1.5f);
		}
	}
	Close = FMath::Lerp(Close, Cloth.IsValid() ? 1.f : bFeels ? (bGrip ? .38f : .20f) : bGrip ? .9f : .12f, 1 - FMath::Exp(-Real * 20));
	if (Clip || !Arms->IsVisible()) return; // the sword is still on its way to his back
	const float T = GetWorld()->GetTimeSeconds(), Side = HandNow.Y / FMath::Max(HandNow.X, 20.);
	const FVector Shake = FVector(0, FMath::Sin(T * 61), FMath::Sin(T * 73 + 1)) * .22 * Tension;
	const FVector Fingers =
		(FVector(.84, -.20 + Side * .35, .50 - .25 * Close) + FVector(HandV.X * .0015, HandV.Y * .0025, HandV.Z * .0025)).GetSafeNormal();
	Palming = FMath::Lerp(Palming, bFeels ? 1.f : 0.f, 1 - FMath::Exp(-Real * 14));
	FVector Point = Fingers, Palm(.45, -.42, -.79);
	if (Palming > .01f) // flat on her: the palm faces the skin, the fingers lie along it
	{
		const FVector Off = E.InverseTransformVectorNoScale(FeelOut);
		FVector Along = FVector(.55, -.18 - .3 * Side, .80);
		Along = (Along - Off * (Along | Off)).GetSafeNormal();
		Point = FMath::Lerp(Point, Along, Palming).GetSafeNormal();
		Palm = FMath::Lerp(Palm, -Off, Palming).GetSafeNormal();
	}
	Glow->SetRelativeLocation(HandNow + FVector(-2, 0, 0));
	Glow->SetIntensity(Palming * (.012f + .004f * FMath::Sin(T * 3.1f)));
	Arms->Solve(Arms->Empty(0, HandNow + Shake, Point, Palm, Close),
				Arms->Empty(1, FVector(26, -28, -62), FVector(.9, .3, .2), FVector(.1, .9, -.3), .4f));
}

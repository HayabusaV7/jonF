// What she makes of a hand on her, and where her skin is split. Part of AJfFighter. The hand itself is in JfHand.cpp.
// Everybody here decides who touches her where: a hand may rest on her head, face, arms, back or belly. On her chest, her seat and her lap it does
// not stay. She starts, blushes, and pushes it away, and the second time she is angry (SAFE-2).
#include "JfBlood.h"
#include "JfFighter.h"
#include "JfMind.h"
#include "JfSoft.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

FName AJfFighter::BoneAt(const FVector& At, bool bSoftToo) const
{
	FName Bone = TEXT("Hips");
	double Best = 1e18;
	for (int32 i = 0; i < Body->GetNumBones(); ++i)
	{
		const FName N = Body->GetBoneName(i);
		const FString S = N.ToString();
		if (S.Contains(TEXT("Twist")) || S.Contains(TEXT("Finger")) || S.Contains(TEXT("Thumb")) || S.Contains(TEXT("HandI")) ||
			(!bSoftToo && JfCutter::Helper(N)))
			continue;
		FVector P = Body->GetBoneLocation(N);
		// a limb is a line, not a point
		static const TMap<FString, FName> Next = {{TEXT("LeftUpLeg"), TEXT("LeftLeg")},	   {TEXT("RightUpLeg"), TEXT("RightLeg")},
												  {TEXT("LeftLeg"), TEXT("LeftFoot")},	   {TEXT("RightLeg"), TEXT("RightFoot")},
												  {TEXT("LeftArm"), TEXT("LeftForeArm")},  {TEXT("RightArm"), TEXT("RightForeArm")},
												  {TEXT("LeftForeArm"), TEXT("LeftHand")}, {TEXT("RightForeArm"), TEXT("RightHand")},
												  {TEXT("Spine"), TEXT("Spine1")},		   {TEXT("Spine1"), TEXT("Spine2")},
												  {TEXT("Spine2"), TEXT("Neck")},		   {TEXT("Neck"), TEXT("Head")}};
		if (const FName* B = Next.Find(S)) P = FMath::ClosestPointOnSegment(At, P, Body->GetBoneLocation(*B));
		if (S == TEXT("Head")) P = FMath::ClosestPointOnSegment(At, P, P + FVector(0, 0, 14));
		// the trunk is thicker than a limb
		const double R = S == TEXT("Head") ? 8 : S.StartsWith(TEXT("Spine")) || S == TEXT("Hips") ? 9 : S.Contains(TEXT("UpLeg")) ? 6 : 3;
		if (const double D = FVector::Dist(P, At) - R; D < Best)
		{
			Best = D;
			Bone = N;
		}
	}
	return Bone;
}
/** The name of the place a hand is on. */
FString AJfFighter::ZoneAt(const FVector& At) const
{
	const FTransform T = Body->GetComponentTransform();
	const FVector L = T.InverseTransformPosition(At);
	if (Soft())
	{
		TArray<FVector> Mid;
		TArray<float> Size;
		Soft()->Middles(Mid, Size);
		for (int32 i = 0; i < Mid.Num() && Info && i < Info->Soft.Num(); ++i)
			if (FVector::Dist(Mid[i], At) < FMath::Max(Size[i] * 1.15f, 8.f))
				return Info->Soft[i].Bone.Contains(TEXT("Bust")) ? TEXT("chest") : TEXT("seat");
	}
	const FString B = BoneAt(At, true).ToString();
	if (B.Contains(TEXT("Tail"))) return TEXT("tail");
	if (B.Contains(TEXT("Ear")) || B.Contains(TEXT("Antenna")) || B.Contains(TEXT("Fin")) || B.Contains(TEXT("Horn"))) return TEXT("ear");
	if (B == TEXT("Head") || B.StartsWith(TEXT("Jiggle")))
	{
		const FVector E = T.InverseTransformPosition(EyesAt());
		return L.Z < E.Z + 2.5 && L.Y > E.Y - 9 ? TEXT("cheek") : TEXT("head");
	}
	if (B == TEXT("Neck")) return TEXT("neck");
	if (B.Contains(TEXT("Hand"))) return TEXT("hand");
	if (B.Contains(TEXT("Shoulder"))) return TEXT("shoulder");
	if (B.EndsWith(TEXT("Arm"))) return TEXT("arm");
	const double Hips = T.InverseTransformPosition(Body->GetBoneLocation(TEXT("Hips"))).Z;
	if (B == TEXT("Hips") || B.Contains(TEXT("UpLeg")))
	{
		if (L.Z > Hips + 5) return L.Y > 0 ? TEXT("belly") : TEXT("back");
		return L.Z > Hips - 22 ? TEXT("lap") : TEXT("leg");
	}
	if (B.StartsWith(TEXT("Spine"))) return L.Y > 2 ? (B == TEXT("Spine2") ? TEXT("chest") : TEXT("belly")) : TEXT("back");
	return TEXT("leg");
}
bool AJfFighter::Touch(const FVector& At, const FVector& Out, float Moved, float Real, bool bPress)
{
	if (!IsAlive() || TouchRest > 0) return false;
	const FString Zone = ZoneAt(At);
	if (Zone != TouchZone)
	{
		// the edge between two places must not count as a new touch every time
		TouchT = 0;
		Rub = 0;
		bTouchSaid = false;
		TouchZone = Zone;
		UE_LOG(LogTemp, Display, TEXT("JonF touch %s: %s"), *Who, *Zone);
	}
	TouchT += Real;
	TouchLast = .7f; // a hand that slips for a moment is still the same touch
	Rub += Moved;
	// the skin gives way under the hand for as long as it lies there
	{
		const FVector Push = -Out * (bPress ? 2.6 : 1.1);
		const float T = GetWorld()->GetTimeSeconds() - .0275f;
		for (UMaterialInstanceDynamic* L : {Looks[0].Get(), Looks[1].Get(), Looks[2].Get(), Looks[3].Get(), Looks[4].Get(), InkLook.Get()})
			if (L)
			{
				L->SetVectorParameterValue(TEXT("HitAt2"), FLinearColor(At.X, At.Y, At.Z, T));
				L->SetVectorParameterValue(TEXT("HitPush2"), FLinearColor(Push.X, Push.Y, Push.Z, 5));
			}
		NextHit = NextHit == 2 ? 0 : NextHit;
	}
	auto Say = [&](const TCHAR* Kind, float Wait = .1f)
	{
		if (!bTouchSaid && Voice) Voice->Speak(Kind, true, Wait);
		bTouchSaid = true;
	};
	auto Feel = [&](const TCHAR* Mood, float Seconds)
	{
		if (Face.Set) Face.Show(Face.Set->Find(Mood), Seconds);
	};
	auto PushAway = [&](const TCHAR* Kind) // she takes his hand off her
	{
		++Bother;
		Feel(Bother > 1 ? TEXT("Shout") : TEXT("Surprised"), .45f);
		NextMood = Bother > 1 ? TEXT("Angry") : TEXT("Wary");
		NextMoodIn = .45f;
		BlushTo = 1;
		BlushFor = 5;
		bTouchSaid = false;
		Say(Kind, .25f);
		TouchRest = Bother > 1 ? 2.2f : 1.3f;
		TouchZone.Reset();
		const FVector Back = -Out.GetSafeNormal2D();
		Shove(Back * 1.1);
		if (Mind && !Hurt()) Mind->StepBack(Back, Bother > 1 ? 26 : 14);
		return false;
	};
	if (Mind) Mind->Hold(1.2f);
	Notice(At + Out * 30, .6f);
	if (Hurt())
	{
		if (TouchT > .15f && !bTouchSaid)
		{
			Feel(TEXT("Pain"), .8f);
			Say(TEXT("hurt"));
		}
		return TouchZone != TEXT("chest") && TouchZone != TEXT("seat") && TouchZone != TEXT("lap");
	}
	if (Zone == TEXT("chest") || Zone == TEXT("seat") || Zone == TEXT("lap"))
	{
		if (TouchT < .2f) return true; // it has to be on her for a moment
		if (Zone != TEXT("lap")) Ripple(At, -Out * 1.3, 8);
		return PushAway(TEXT("shy"));
	}
	if (Zone == TEXT("tail") || Zone == TEXT("ear"))
	{
		if (bPress && (Rub > 5 || TouchT > .9f)) return PushAway(TEXT("pull"));
		if (TouchT > .5f && !bTouchSaid)
		{
			BlushTo = .8f;
			BlushFor = 3;
			Feel(TEXT("Surprised"), .5f);
			NextMood = TEXT("Wary");
			NextMoodIn = .5f;
			bTouchSaid = true;
		}
		return true;
	}
	if (Zone == TEXT("head") || Zone == TEXT("cheek"))
	{
		if (TouchT > .5f && (Rub > 5 || TouchT > 1.1f))
		{
			BlushTo = Zone == TEXT("head") ? .9f : 1.f;
			BlushFor = 2.5f;
			if (!bTouchSaid || !Face.Busy()) Feel(Zone == TEXT("head") ? TEXT("Relaxed") : TEXT("Smile"), .8f);
			Say(TEXT("pat"), .3f);
			Bother = 0; // that makes up for a lot
		}
		return true;
	}
	if (Zone == TEXT("belly"))
	{
		if (Rub > 9 && TouchT > .5f && !bTouchSaid)
		{
			Feel(TEXT("Happy"), 1.6f);
			BlushTo = .5f;
			BlushFor = 2;
			Say(TEXT("tickle"), .05f);
			LeanV += FVector2D(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-30.f, 30.f));
		}
		return true;
	}
	if (Zone == TEXT("hand"))
	{
		if (TouchT > .6f && !bTouchSaid)
		{
			Feel(TEXT("Smile"), 1.8f);
			BlushTo = .5f;
			BlushFor = 3;
			bTouchSaid = true;
		}
		return true;
	}
	if (TouchT > .5f && !bTouchSaid) // shoulder, arm, back, neck, leg
	{
		Feel(Zone == TEXT("leg") || Zone == TEXT("neck") ? TEXT("Wary") : TEXT("Calm"), 1.4f);
		bTouchSaid = true;
	}
	if (Zone == TEXT("leg") && TouchT > 2) return PushAway(TEXT("touch"));
	return true;
}
/** What touching leaves behind: red cheeks, and a mood that comes after the first one. */
void AJfFighter::LiveTouch(float Real)
{
	TouchRest = FMath::Max(0.f, TouchRest - Real);
	if ((TouchLast -= Real) <= 0 && !TouchZone.IsEmpty()) TouchZone.Reset();
	if (Bother > 0 && (BotherFor += Real) > 25)
	{
		--Bother;
		BotherFor = 0;
	}
	if (NextMoodIn > 0 && (NextMoodIn -= Real) <= 0 && Face.Set && IsAlive()) Face.Show(Face.Set->Find(NextMood), 2.2f);
	if ((BlushFor -= Real) <= 0) BlushTo = 0;
	if (!IsAlive()) BlushTo = 0;
	const float Was = Blush;
	Blush += (BlushTo - Blush) * (1 - FMath::Exp(-Real * (BlushTo > Blush ? 6 : 1.2f)));
	if (Blush < .01f && Was < .01f) return;
	if (!Looks.IsValidIndex(1) || !Looks[1] || !Soft() || !Face.Set) return;
	const UJfSoftMesh* S = Soft();
	const FQuat Head = S->GetComponentTransform().GetRotation() * S->HeadRaw.GetRotation() * S->HeadRest.GetRotation().Inverse();
	const FVector E = EyesAt();
	const double K = Face.Set->Eye.X;
	for (const double Side : {1., -1.})
	{
		const FVector P = E + Head.RotateVector(FVector(Side * K * 1.12, -1.2, -K * .62));
		Looks[1]->SetVectorParameterValue(Side > 0 ? TEXT("CheekL") : TEXT("CheekR"), FLinearColor(P.X, P.Y, P.Z, K * .62));
	}
	Looks[1]->SetScalarParameterValue(TEXT("Blush"), Blush);
}

// ------------------------------------------------------------------------------------------------ split skin
void AJfFighter::Split(const FJfSplit& In, const FTransform& T, float Depth, const FVector& Way, AJfPiece* On)
{
	// Depth: 0 only scratches her, 1 is as deep as it gets without going through
	const FVector At = T.TransformPosition(In.At), Out = T.TransformVectorNoScale(In.Out).GetSafeNormal();
	FVector Along = T.TransformVectorNoScale(In.Along);
	Along = (Along - Out * (Along | Out)).GetSafeNormal();
	if ((Out ^ Along).Z < 0) Along *= -1; // up is the upper lip
	const FName Bone = BoneAt(At, false);
	const FString B = Bone.ToString();
	const bool bHead = B == TEXT("Head") || B == TEXT("Neck"),
			   bTrunk = B.StartsWith(TEXT("Spine")) || B == TEXT("Hips") || B.Contains(TEXT("Shoulder")), bDeep = Depth > 0;
	if (Gashes.Num() >= 3) // the smallest one closes
	{
		int32 k = 0;
		for (int32 i = 1; i < 3; ++i)
			if (Gashes[i].Open < Gashes[k].Open) k = i;
		Gashes.RemoveAt(k);
	}
	FJfGash& G = Gashes.AddDefaulted_GetRef();
	G.Bone = Bone;
	G.Piece = On;
	G.Seed = FMath::FRandRange(0.f, 9.f);
	G.Half = FMath::Clamp(In.Half * (bDeep ? .94f : .8f), 1.5f, bDeep ? (bTrunk ? 17.f : 9.f) : 8.f);
	const float Limb = bTrunk ? 1.f : .62f;
	G.Open = bDeep ? FMath::Lerp(2.3f, 4.8f, Depth) * Limb : .32f;
	G.Deep = bDeep ? FMath::Lerp(1.1f, 2.6f, Depth) * Limb : .25f;
	G.Band = bDeep ? .85f : .17f;
	G.Loose = bDeep ? 7.5f * Limb : 1.f;
	const FTransform F(FRotationMatrix::MakeFromXZ(Along, Out).ToQuat(), At);
	G.Rel = F.GetRelativeTransform(Body->GetSocketTransform(Bone));
	G.World = G.Was = F;
	G.Drip = .5f;
	AJfSplash::At(this, At, -Way.GetSafeNormal() * 20 + Out * (bDeep ? 120 : 60) + FVector(0, 0, 45), bDeep ? 1.5f : .45f);
	if (bDeep)
	{
		AJfSplash::At(this, At + Along * G.Half * .5, Way.GetSafeNormal() * 130 + Out * 60 + FVector(0, 0, 50), .8f);
		if (AJfGore* Gr = AJfGore::Of(this)) Gr->Cast(At, Way.GetSafeNormal() + Out * .15, 20);
		Stain(Bone, nullptr, INDEX_NONE, At - FVector(0, 0, 2), Out, 4.6f * Limb);
		Ripple(At, -Out * 1.2, 11);
		Shove(Way.GetSafeNormal() * 1.2);
	}
	UE_LOG(LogTemp, Display, TEXT("JonF %s split at %s: %.0f cm long, gapes %.1f cm, %.0f cm2 of flesh in the way"), *Who, *B, G.Half * 2, G.Open,
		   In.Area);
	Suffer(bDeep ? (bHead ? 130.f : bTrunk ? 30 + 22 * Depth : 18.f) : (bHead ? 20.f : bTrunk ? 9.f : 6.f), At, Way, B);
}
void AJfFighter::LiveGash(float Dt)
{
	static const TCHAR* Names[] = {TEXT("GashAt"), TEXT("GashWay"), TEXT("GashOut"), TEXT("GashHang"), TEXT("GashMore")};
	if (!Gashes.Num() && !bGashed) return;
	bGashed = Gashes.Num() > 0;
	const UJfSettings* Set = UJfSettings::Get();
	const bool bBlood = Set && Set->bBlood;
	for (int32 i = 0; i < 3; ++i)
	{
		FLinearColor V[5];
		for (FLinearColor& X : V) X = FLinearColor(0, 0, 0, 0);
		if (Gashes.IsValidIndex(i))
		{
			FJfGash& G = Gashes[i];
			const AJfPiece* P = G.Piece.Get();
			if (!bWhole && P && !P->Life) // that piece does not move by her bones any more
			{
				if (!G.bFixed)
				{
					G.bFixed = true;
					G.Rel = G.World.GetRelativeTransform(P->GetActorTransform());
				}
				G.World = G.Rel * P->GetActorTransform();
			}
			else
				G.World = G.Rel * Body->GetSocketTransform(G.Bone);
			G.Age += Dt;
			// the lower lip hangs by its own weight and swings when she moves
			const FVector Move = (G.World.GetLocation() - G.Was.GetLocation()) / FMath::Max(Dt, .001f);
			G.Was = G.World;
			const FVector Rest_ = FVector(0, 0, -1) * G.Open * .42;
			const FVector Jolt = (Move - G.LastMove).GetClampedToMaxSize(160);
			G.LastMove = Move;
			G.SwingV -= Jolt * .30;
			for (int32 k = FMath::Clamp(FMath::CeilToInt(Dt * 120), 1, 12), n = k; k > 0; --k)
			{
				const float h = Dt / n;
				G.SwingV += ((Rest_ - G.Swing) * 210 - G.SwingV * 7) * h;
				G.Swing += G.SwingV * h;
			}
			G.Swing = G.Swing.GetClampedToMaxSize(G.Open * 1.0);
			const FVector At = G.World.GetLocation(), X = G.World.GetUnitAxis(EAxis::X), Z = G.World.GetUnitAxis(EAxis::Z);
			const float Grow = 1 - FMath::Exp(-G.Age * 7);
			V[0] = FLinearColor(At.X, At.Y, At.Z, G.Half);
			V[1] = FLinearColor(X.X, X.Y, X.Z, G.Open);
			V[2] = FLinearColor(Z.X, Z.Y, Z.Z, G.Deep);
			V[3] = FLinearColor(G.Swing.X, G.Swing.Y, G.Swing.Z, G.Loose);
			V[4] = FLinearColor(bBlood ? Grow : Grow * .98f, G.Seed, G.Band, 0);
			if (G.Open > 1 && bBlood && IsAlive() && (G.Drip -= Dt) <= 0) // she leaves a trail
			{
				G.Drip = FMath::FRandRange(.9f, 2.4f) * (1 + G.Age * .03f);
				AJfSplash::At(this, At - FVector(0, 0, 2), Z * 14, .12f);
			}
		}
		for (int32 k : {0, 7})
			if (Looks.IsValidIndex(k) && Looks[k])
				for (int32 n = 0; n < 5; ++n) Looks[k]->SetVectorParameterValue(*(FString(Names[n]) + FString::FromInt(i)), V[n]);
	}
}

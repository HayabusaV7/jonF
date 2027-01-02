// Two films of level 0. -JfTour=fight: how they are hurt, die and bleed, struck by the real sword. -JfTour=gaits: everybody's two walks, one after
// the other. Pictures in Saved/JfFilm/Tour_<kind>, 30 a second. -JfNoPictures only plays it, and -JfScene=3 shows one scene.
#include "JfPlayer.h"
#include "JfFighter.h"
#include "JfBlood.h"
#include "JfMind.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "UnrealClient.h"

namespace
{
	struct FJfScene
	{
		const TCHAR* Who;
		const TCHAR* Clip; // how she falls, or which walk. Empty: cut in two
		float Angle;	   // of the cut
		int32 Stabs;
		float Side;			// where the camera stands, in degrees from her front
		float Long;			// seconds from the camera
		bool bWall = false; // with her back to a wall
	};
	/** Free from the knees up to the head, everywhere within R. */
	bool Free(const UWorld* W, const FVector& Floor, float R)
	{
		FHitResult H;
		const FVector A = Floor + FVector(0, 0, 95);
		return !W->SweepSingleByObjectType(H, A, A + FVector(0, 0, 1), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
										   FCollisionShape::MakeCapsule(R, FMath::Max(R, 85.f)));
	}
	bool Open(const UWorld* W, const FVector& A, const FVector& B)
	{
		FHitResult H;
		return !W->SweepSingleByObjectType(H, A, B, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(8));
	}
} // namespace
/** The widest free place in the tavern's hall, and the way she should look there so that he has room in front of her. */
FTransform JfWidest(const UWorld* W, float Floor)
{
	FVector At(0, 0, Floor);
	double Best = -1;
	for (int32 x = -440; x <= 440; x += 20)
		for (int32 y = -400; y <= 400; y += 20)
		{
			const FVector Q(x, y, Floor);
			if (!Free(W, Q, 30)) continue;
			float R = 30;
			while (R < 190 && Free(W, Q, R + 10)) R += 10;
			if (const double S = R - .05 * Q.Size2D(); S > Best)
			{
				Best = S;
				At = Q;
			}
		}
	Best = -1;
	float Yaw = 0;
	for (int32 a = 0; a < 360; a += 15)
	{
		const FVector D = FRotator(0, a, 0).Vector();
		double L = 0;
		while (L < 260 && Free(W, At + D * L, 30)) L += 10;
		if (L > Best)
		{
			Best = L;
			Yaw = a;
		}
	}
	return FTransform(FRotator(0, Yaw, 0), At);
}
void AJfGameMode::Show(const FString& Kind)
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	static constexpr int32 Warm = 90;
	const bool bFight = Kind == TEXT("fight");
	static const TArray<FJfScene> Fights = {
		{TEXT("Brawler"), TEXT("Knees"), 0, 3, 50, 6.0f},	   {TEXT("Smith"), TEXT("Back"), 0, 3, 75, 6.0f},
		{TEXT("Scout"), TEXT("Side"), 0, 3, -40, 6.0f},		   {TEXT("Brawler"), TEXT(""), -20, 0, 40, 6.5f, true},
		{TEXT("Smith"), TEXT("Slump"), 0, 3, -60, 6.0f, true}, {TEXT("Scout"), TEXT(""), -170, 0, -35, 6.0f},
		{TEXT("Smith"), TEXT(""), 150, 0, 50, 6.5f, true},	   {TEXT("Brawler"), TEXT(""), -95, 0, -45, 6.0f}};
	static const TArray<FJfScene> Walks = {{TEXT("Brawler"), TEXT("Walk"), 0, 0, 0, 3.6f}, {TEXT("Brawler"), TEXT("Strut"), 0, 0, 0, 3.6f},
										   {TEXT("Smith"), TEXT("Walk"), 0, 0, 0, 3.6f},   {TEXT("Smith"), TEXT("Strut"), 0, 0, 0, 3.6f},
										   {TEXT("Scout"), TEXT("Walk"), 0, 0, 0, 3.6f},   {TEXT("Scout"), TEXT("Strut"), 0, 0, 0, 3.6f}};
	const TArray<FJfScene>& All = bFight ? Fights : Walks;
	static int32 Shown = -1, Now = -1, In = 0, Only = -1, Struck = 0, Until = 0;
	static TMap<FString, AJfFighter*> Who;
	static TMap<FString, FTransform> Home;
	static FVector Free0, Wall0, Wall1, Spot, Lane0, Lane1, Eye, Look;
	static float Floor = 0, Fov = 60, Speed = 110;
	static bool bCam = false;
	static FTransform EyeAt;
	auto Mode = [&](bool bFilm) // his own eyes, or a camera
	{
		P->bFilm = bFilm;
		P->SetActorEnableCollision(!bFilm);
		P->GetCharacterMovement()->StopMovementImmediately();
		P->GetCharacterMovement()->SetMovementMode(bFilm ? MOVE_Flying : MOVE_Walking);
		bCam = bFilm;
		if (bFilm)
			P->UseBall(); // no arms in the picture
		else
			P->UseSword();
	};
	if (Frame < 0)
	{
		Frame = 0;
		FApp::SetUseFixedTimeStep(true);
		FApp::SetFixedDeltaTime(1. / 30);
		P->bClean = true;
		if (UJfSettings* Set = UJfSettings::Get(); Set && FParse::Param(FCommandLine::Get(), TEXT("JfNoBlood")))
			Set->bBlood = false; // to compare. It is not kept
		FJfMind::bOn = false;
		FParse::Value(FCommandLine::Get(), TEXT("JfScene="), Only);
		const FString Dir = FPaths::ProjectSavedDir() / TEXT("JfFilm") / TEXT("Tour_") + Kind;
		UGameViewportClient::OnScreenshotCaptured().AddWeakLambda(
			this,
			[Dir](int32 W, int32 H, const TArray<FColor>& Got)
			{
				TArray<FColor> Px = Got;
				for (FColor& K : Px) K.A = 255;
				FImageUtils::SaveImageByExtension(*(Dir / FString::Printf(TEXT("f_%05d.jpg"), Shown)), FImageView(Px.GetData(), W, H), 93);
			});
		for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		{
			Who.Add(It->Who, *It);
			Home.Add(It->Who, It->GetActorTransform());
			Floor = It->GetActorLocation().Z - 85;
		}
		// the widest free place, and the longest free way through the room
		double Best = -1, Most = -1, WallBest = -1;
		for (int32 x = -440; x <= 440; x += 20)
			for (int32 y = -400; y <= 400; y += 20)
			{
				const FVector Q(x, y, Floor);
				float R = 30;
				while (R < 190 && Free(GetWorld(), Q, R + 10)) R += 10;
				if (const double S = R - .05 * Q.Size2D(); S > Best && Free(GetWorld(), Q, 30))
				{
					Best = S;
					Free0 = Q;
				}
				if (x % 40 == 0 && y % 40 == 0 && Free(GetWorld(), Q, 50))
					for (int32 a = 0; a < 360; a += 90) // a bare wall behind her, and room in front
					{
						const FVector D = FRotator(0, a, 0).Vector();
						FHitResult Lo, Hi;
						if (!GetWorld()->LineTraceSingleByObjectType(Lo, Q + FVector(0, 0, 90), Q + FVector(0, 0, 90) - D * 130,
																	 FCollisionObjectQueryParams(ECC_WorldStatic)) ||
							!GetWorld()->LineTraceSingleByObjectType(Hi, Q + FVector(0, 0, 170), Q + FVector(0, 0, 170) - D * 130,
																	 FCollisionObjectQueryParams(ECC_WorldStatic)))
							continue;
						const FVector Be(-D.Y * 75, D.X * 75, 0);
						if (!Free(GetWorld(), Q + Be, 30) || !Free(GetWorld(), Q - Be, 30)) continue;
						double L = 0;
						while (L < 260 && Free(GetWorld(), Q + D * L, 30)) L += 10;
						if (const double S = L - 3 * FMath::Abs(Lo.Distance - Hi.Distance) - .5 * FMath::Abs(Lo.Distance - 80) - .2 * Q.Size2D();
							L > 150 && S > WallBest)
						{
							WallBest = S;
							Wall0 = Q;
							Wall1 = D;
						}
					}
				if (x % 40 == 0 && y % 40 == 0)
					for (int32 a = 0; a < 360; a += 10)
					{
						const FVector D = FRotator(0, a, 0).Vector();
						double L = 0;
						while (L < 700 && Free(GetWorld(), Q + D * L, 34)) L += 15;
						if (L > Most)
						{
							Most = L;
							Lane0 = Q + D * 10;
							Lane1 = Q + D * (L - 25);
						}
					}
			}
		UE_LOG(LogTemp, Display, TEXT("JonF show: open place %.0f %.0f (%.0f), wall %.0f %.0f (%.0f), way %.0f %.0f to %.0f %.0f (%.0f)"), Free0.X,
			   Free0.Y, Best, Wall0.X, Wall0.Y, WallBest, Lane0.X, Lane0.Y, Lane1.X, Lane1.Y, Most);
		Now = Only >= 0 ? Only - 1 : -1;
		In = Until = 0;
		Mode(true);
	}
	const int32 k = Frame - Warm;
	if (k < 0) // everything loads
	{
		++Frame;
		return;
	}
	if (k == 0) UE_LOG(LogTemp, Display, TEXT("JonF film starts %.3f"), GetWorld()->GetRealTimeSeconds());
	if (In >= Until) // the next scene
	{
		++Now;
		if (!All.IsValidIndex(Now) || (Only >= 0 && Now > Only))
		{
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
		In = Struck = 0;
		const FJfScene& S = All[Now];
		P->ResetAll();
		for (auto& Q : Who) Q.Value->SetActorTransform(Home[Q.Key]);
		AJfFighter* F = Who.FindRef(S.Who);
		if (!F) return;
		UE_LOG(LogTemp, Display, TEXT("JonF show %.1f: scene %d, %s %s"), k / 30.f, Now, S.Who, *S.Clip ? S.Clip : TEXT("cut"));
		const double Up = F->GetActorLocation().Z;
		if (bFight)
		{
			Until = 1e6;
			double Best = -1;
			const bool bWall = S.bWall && !Wall1.IsNearlyZero();
			Spot = bWall ? Wall0 : Free0;
			for (int32 a = 0; a < 360; a += 15) // he needs room in front of her
			{
				const FVector D = FRotator(0, a, 0).Vector();
				double L = 0;
				while (L < 200 && Free(GetWorld(), Spot + D * L, 30)) L += 10;
				if (bWall ? (D | Wall1) > .99 : L > Best)
				{
					Best = L;
					F->SetActorLocationAndRotation(FVector(Spot.X, Spot.Y, Up), FRotator(0, a, 0));
				}
			}
			int32 i = 0;
			for (auto& Q : Who) // the others stand by, and do not get in the way
				if (Q.Value != F && FVector::Dist2D(Q.Value->GetActorLocation(), Spot) < 170)
					Q.Value->SetActorLocation(FVector(Spot.X, Spot.Y, Up) +
											  FRotator(0, F->GetActorRotation().Yaw + (i++ ? 130 : -130), 0).Vector() * 210);
			Mode(false);
			P->Eye->SetFieldOfView(90);
			const FVector D = F->GetActorForwardVector(), To = F->GetActorLocation() + D * FMath::Min(Best, 165.);
			P->SetActorLocation(FVector(To.X, To.Y, Up + 4));
			C->SetControlRotation((F->GetActorLocation() + FVector(0, 0, S.Stabs ? 32 : 40) - (To + FVector(0, 0, 70))).Rotation());
			AJfFighter::WantDeath = S.Clip;
		}
		else
		{
			Until = FMath::RoundToInt(S.Long * 30 * 2);
			F->SetActorRotation((Lane1 - Lane0).Rotation());
			for (auto& Q : Who)
				if (Q.Value != F)
					Q.Value->SetActorLocation(Home[Q.Key].GetLocation() +
											  FVector(0, 0,
													  FMath::PointDistToSegment(Home[Q.Key].GetLocation() * FVector(1, 1, 0),
																				Lane0 * FVector(1, 1, 0), Lane1 * FVector(1, 1, 0)) < 70
														  ? -2000
														  : 0));
			if (const FJfMove* M = F->Mind ? F->Mind->Find(S.Clip) : nullptr)
			{
				Speed = M->Speed;
				F->Blend(0);
				F->Body->PlayAnimation(F->MoveClips[M->Clip], true);
			}
		}
	}
	const FJfScene& S = All[Now];
	AJfFighter* F = Who.FindRef(S.Who);
	if (bFight)
	{
		const int32 Blows = S.Stabs ? S.Stabs : 1, Gap = 36, First = 34;
		for (int32 b = 0; b < Blows; ++b)
			if (In == First + b * Gap)
			{
				if (S.Stabs)
					P->Stab();
				else
					P->SwingAt(S.Angle, true);
			}
		const bool bHit = S.Stabs ? F->IsDead() : !F->InOne();
		if (bHit && !Struck) Struck = In;
		if (!bHit && In > First + Blows * Gap + 20) // it did not reach her: on with the next one
		{
			UE_LOG(LogTemp, Display, TEXT("JonF show: scene %d MISSED"), Now);
			Until = In;
		}
		if (Struck && In == Struck + 9)
		{
			Until = Struck + 9 + FMath::RoundToInt(S.Long * 30);
			Mode(true);
			const FVector Mid = FVector(Spot.X, Spot.Y, Floor + 70);
			double Best = -1e9;
			for (int32 a = 0; a < 360; a += 15)
				for (const double Far : {230., 280., 330.})
				{
					const FVector D = FRotator(0, F->GetActorRotation().Yaw + S.Side + a, 0).Vector(), At = Mid + D * Far + FVector(0, 0, 85);
					double Q = -FMath::Abs(FMath::UnwindDegrees((float)a)) + Far * .1;
					if (!Open(GetWorld(), Mid, At)) Q -= 400;
					if (!Open(GetWorld(), Mid - FVector(0, 0, 45), At)) Q -= 250; // a table in the way
					if (!Free(GetWorld(), FVector(At.X, At.Y, Floor), 34)) Q -= 120;
					for (auto& O : Who)
						if (O.Value != F && FMath::PointDistToSegment(O.Value->GetActorLocation() * FVector(1, 1, 0), Mid * FVector(1, 1, 0),
																	  At * FVector(1, 1, 0)) < 85)
							Q -= 300;
					if (Q > Best)
					{
						Best = Q;
						Eye = At;
					}
				}
			Look = Mid;
			Fov = 66;
		}
		if (bCam) // it follows her down
		{
			FVector At = F->Body->GetBoneLocation(TEXT("Hips"));
			if (!F->InOne())
			{
				int32 Most = 0;
				for (const AJfPiece* Q : F->Pieces)
					if (IsValid(Q) && Q->Shape->Spread.Num() > Most)
					{
						Most = Q->Shape->Spread.Num();
						FVector Sum = FVector::ZeroVector;
						for (const FVector& V : Q->Shape->Spread) Sum += V / Most;
						At = Q->GetActorTransform().TransformPosition(Sum);
					}
			}
			At.Z = FMath::Max(At.Z, Floor + 30.);
			Look = FMath::Lerp(Look, At, .06);
		}
	}
	else if (F)
	{
		const int32 Half = Until / 2;
		const double Long = FVector::Dist2D(Lane0, Lane1), Gone = FMath::Min((In % Half) / 30. * Speed, Long);
		FVector At = FMath::Lerp(Lane0, Lane1, Gone / Long);
		At.Z = F->GetActorLocation().Z;
		F->SetActorLocation(At);
		const FVector D = (Lane1 - Lane0).GetSafeNormal2D(), R(-D.Y, D.X, 0);
		if (In < Half) // from the front, then from the side
		{
			Eye = FVector(Lane1.X, Lane1.Y, Floor + 128) + D * 20 + R * 55;
			Look = FVector(At.X, At.Y, Floor + 88);
		}
		else
		{
			if (In == Half)
			{
				const FVector Mid = (Lane0 + Lane1) * .5 + FVector(0, 0, 95);
				double Best = -1e9;
				for (const double G : {1., -1.})
					for (double Far = 150; Far < 330; Far += 20)
					{
						const FVector Q = Mid + R * G * Far + FVector(0, 0, 25);
						const double W = Far - (Open(GetWorld(), Lane0 + FVector(0, 0, 95), Q) ? 0 : 300) -
										 (Open(GetWorld(), Lane1 + FVector(0, 0, 95), Q) ? 0 : 300) - (Open(GetWorld(), Mid, Q) ? 0 : 600);
						if (W > Best)
						{
							Best = W;
							Eye = Q;
						}
					}
			}
			Look = FVector(At.X, At.Y, Floor + 88);
		}
		Fov = FMath::Clamp(FMath::RadiansToDegrees(2 * FMath::Atan(165. / FVector::Dist(Eye, Look))), 30., 92.);
	}
	if (bCam)
	{
		P->SetActorLocation(Eye - FVector(0, 0, 66));
		C->SetControlRotation((Look - Eye).Rotation());
		P->Eye->SetFieldOfView(Fov);
	}
	if (In == Until - 2)
		UE_LOG(LogTemp, Display, TEXT("JonF show: %.1f ms on the graphics card at the end of scene %d"),
			   FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), Now);
	static const bool bNone = FParse::Param(FCommandLine::Get(), TEXT("JfNoPictures"));
	if (!bNone)
	{
		++Shown;
		FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
	}
	++In;
	++Frame;
}

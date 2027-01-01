#include "JfPlayer.h"
#include "JfFighter.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "UnrealClient.h"

struct FJfView
{
	FVector At, Look;
	float Fov;
};
/** Pictures of level 0. "stills" waits at every view until the light has settled, saves one picture and logs how long a frame takes.
 * "film" flies past all of them, 30 pictures a second. "life" follows the characters one after another while they do what they like, and "mind" lets
 * them live for a while without pictures and writes down what they do. -JfSeconds= says how long. "check" looks along the floor and at every corner, to find things that float. */
void AJfGameMode::Tour(const FString& Kind)
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	static const TArray<FJfView> Stills = {{{-455, 30, 168}, {250, -20, 150}, 88},	  {{-330, 290, 165}, {120, -300, 140}, 86}, {{-120, -250, 165}, {430, 60, 165}, 82},
										   {{-130, 40, 150}, {20, -400, 125}, 74},	  {{60, -150, 165}, {-60, 400, 150}, 84},	{{405, 185, 185}, {-420, -150, 110}, 88},
										   {{25, -70, 150}, {215, -35, 118}, 58},	  {{-70, -110, 152}, {98, -245, 116}, 60},	{{50, 60, 155}, {102, 272, 116}, 60},
										   {{-430, 250, 62}, {300, -160, 300}, 92}};
	static const TArray<FJfView> Check = {{{-440, 0, 22}, {400, 60, 30}, 80}, {{0, 330, 25}, {-60, -400, 40}, 85}, {{150, -300, 25}, {150, 400, 45}, 85}, {{-300, -180, 120}, {-440, -330, 50}, 80},
										  {{400, 250, 160}, {250, -300, 60}, 85}, {{0, 0, 120}, {1, 0, 500}, 100}, {{-200, 0, 190}, {-500, 40, 140}, 85}, {{380, -300, 150}, {490, 60, 150}, 85},
										  {{100, 90, 130}, {100, 200, 78}, 70}, {{-215, 60, 125}, {-215, 195, 78}, 70}, {{200, 60, 140}, {330, 60, 105}, 80}, {{-330, 160, 130}, {-440, 330, 40}, 80}};
	static const TArray<FJfView> Path = {{{-462, 30, 166}, {200, -10, 150}, 82}, {{-300, 60, 164}, {120, -130, 140}, 82}, {{-150, 20, 156}, {30, -390, 118}, 74}, {{-60, -70, 152}, {98, -250, 120}, 62},
										 {{0, -60, 152}, {220, -40, 122}, 62}, {{40, -10, 156}, {460, 20, 190}, 76}, {{50, 40, 156}, {102, 270, 122}, 64}, {{0, -40, 162}, {-60, 400, 160}, 80},
										 {{140, -90, 175}, {-300, 130, 130}, 86}, {{385, -90, 190}, {-300, 40, 130}, 88}};
	static const TArray<FJfView> Rooms = {{{-230, -460, 165}, {-420, -950, 100}, 85},
										  {{55, -1050, 170}, {-60, -500, 90}, 85},
										  {{-145, -720, 160}, {90, -490, 90}, 85},
										  {{720, -760, 175}, {280, -480, 90}, 88},
										  {{210, -740, 170}, {730, -640, 90}, 88},
										  {{200, -895, 165}, {720, -1030, 90}, 85},
										  {{-440, -500, 490}, {450, -510, 450}, 78},
										  {{-350, -595, 490}, {-160, -1020, 390}, 88},
										  {{-65, -595, 490}, {100, -1020, 380}, 88},
										  {{220, -600, 490}, {420, -1000, 390}, 88},
										  {{230, -990, 490}, {440, -620, 400}, 85},
										  {{730, -1020, 490}, {560, -460, 410}, 85},
										  {{520, -470, 490}, {700, -1050, 380}, 85},
										  {{-320, -1020, -155}, {30, -490, -230}, 88},
										  {{20, -650, -150}, {-300, -1060, -220}, 88},
										  {{-230, -360, -145}, {80, 350, -230}, 88},
										  {{120, 340, -140}, {-220, -300, -225}, 88},
										  {{175, -730, -155}, {650, -760, -270}, 92},
										  {{620, -990, -150}, {320, -560, -280}, 88},
										  {{-360, -120, 165}, {-410, -600, 130}, 75},
										  {{390, -80, 165}, {405, -600, 130}, 75}};
	const bool bWalk = Kind == TEXT("walk");
	const bool bLife = Kind == TEXT("life") || Kind == TEXT("mind");
	const bool bFilmIt = Kind == TEXT("film") || bLife || bWalk;
	const TArray<FJfView>& V = Kind == TEXT("check") ? Check : Kind == TEXT("rooms") ? Rooms : Stills;
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("JfFilm") / TEXT("Tour_") + Kind;
	static int32 Shown = -1;
	static double Since = 0, Gpu = 0;
	static int32 Count = 0;
	if (Frame < 0)
	{
		Frame = 0;
		P->bFilm = true;
		if (!bWalk)
		{
			P->SetActorEnableCollision(false);
			P->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
		}
		P->UseBall();
		if (bFilmIt)
		{
			FApp::SetUseFixedTimeStep(true);
			FApp::SetFixedDeltaTime(1. / 30);
		}
		UGameViewportClient::OnScreenshotCaptured().AddWeakLambda(this,
																  [this, Dir](int32 W, int32 H, const TArray<FColor>& Got)
																  {
																	  TArray<FColor> Px = Got;
																	  for (FColor& K : Px) K.A = 255;
																	  FImageUtils::SaveImageByExtension(*(Dir / FString::Printf(TEXT("f_%05d.jpg"), Shown)), FImageView(Px.GetData(), W, H), 94);
																  });
	}
	auto Cam = [&](const FVector& At, const FVector& Look, float Fov)
	{
		P->SetActorLocation(At - FVector(0, 0, 66));
		C->SetControlRotation((Look - At).Rotation());
		P->Eye->SetFieldOfView(Fov);
	};
	if (bWalk) // through the whole house on foot, with real collision: every door and both stairs have to work
	{
		struct FWay
		{
			double X, Y;
			FVector Look; // where to look while standing there
			int32 Stay;
		};
		static const TArray<FWay> Way = {{-425, 0, {}, 0},
										 {-390, -150, {}, 0},
										 {-400, -330, {}, 0},
										 {-390, -480, {}, 0},
										 {-290, -620, {}, 0},
										 {-290, -900, {}, 0},
										 {-320, -1005, {}, 0},
										 {-442, -1025, {}, 0},
										 {-442, -510, {}, 0},
										 {-302, -505, {}, 0},
										 {-300, -655, {-180, -950, 410}, 45},
										 {-302, -505, {}, 0},
										 {-16, -505, {}, 0},
										 {-16, -640, {80, -950, 400}, 45},
										 {-16, -505, {}, 0},
										 {270, -505, {}, 0},
										 {272, -655, {430, -940, 430}, 50},
										 {270, -505, {}, 0},
										 {430, -511, {}, 0},
										 {560, -511, {}, 0},
										 {585, -630, {630, -960, 410}, 30},
										 {575, -620, {635, -460, 450}, 45},
										 {560, -511, {}, 0},
										 {400, -511, {}, 0},
										 {-320, -505, {}, 0},
										 {-442, -500, {}, 0},
										 {-442, -1055, {}, 0},
										 {-320, -1005, {}, 0},
										 {-285, -720, {}, 0},
										 {-110, -720, {0, -460, 110}, 45},
										 {75, -745, {-20, -930, 80}, 30},
										 {80, -695, {}, 0},
										 {168, -640, {}, 0},
										 {260, -640, {540, -690, 120}, 30},
										 {350, -530, {}, 0},
										 {400, -410, {}, 0},
										 {405, -260, {150, 150, 140}, 45},
										 {330, -255, {}, 0},
										 {170, -150, {}, 0},
										 {-90, -60, {}, 0},
										 {-330, -110, {}, 0},
										 {-400, -330, {}, 0},
										 {-395, -440, {}, 0},
										 {-442, -485, {}, 0},
										 {-442, -1050, {}, 0},
										 {-300, -950, {-60, -720, -210}, 40},
										 {-270, -850, {}, 0},
										 {-70, -825, {}, 0},
										 {30, -755, {}, 0},
										 {113, -755, {}, 0},
										 {195, -750, {540, -750, -260}, 60},
										 {113, -755, {}, 0},
										 {30, -755, {}, 0},
										 {-70, -655, {}, 0},
										 {-235, -610, {}, 0},
										 {-235, -415, {}, 0},
										 {-230, -330, {60, 100, -220}, 40},
										 {0, -310, {}, 0},
										 {0, -250, {}, 0},
										 {0, -90, {30, 390, -190}, 60}};
		static int32 Next = 0, Stay = 0, Slow = 0, Stuck = 0;
		static FVector Was(0);
		static FRotator Turn(0);
		constexpr int32 Warm = 120;
		const int32 k = Frame - Warm;
		++Frame;
		const FVector At = P->GetActorLocation();
		if (k < 0)
		{
			Turn = FRotator(-3, 60, 0);
			C->SetControlRotation(FRotator(-3, -60, 0));
			Turn = C->GetControlRotation();
			P->GetCharacterMovement()->MaxWalkSpeed = 290;
			P->Eye->SetFieldOfView(84);
			return;
		}
		if (Next >= Way.Num())
		{
			UE_LOG(LogTemp, Display, TEXT("JonF walk done, stuck %d times"), Stuck);
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
		if (k == 0) UE_LOG(LogTemp, Display, TEXT("JonF film starts %.3f"), GetWorld()->GetTimeSeconds());
		const FWay& W = Way[Next];
		const FVector To(W.X, W.Y, At.Z);
		const double Far = FVector::Dist2D(At, To);
		FVector Look = To;
		if (Far < 30)
		{
			if (Stay == 0) UE_LOG(LogTemp, Display, TEXT("JonF walk %d of %d at %.0f %.0f height %.0f"), Next + 1, Way.Num(), At.X, At.Y, At.Z - 89);
			if (++Stay > W.Stay)
			{
				Stay = 0;
				++Next;
			}
		}
		else if (Stay == 0) P->AddMovementInput((To - At).GetSafeNormal2D(), 1);
		const FVector Eye = P->Eye->GetComponentLocation();
		FRotator Goal = Turn;
		if (W.Stay > 0 && Far < 120) Goal = (W.Look - Eye).Rotation();
		else if (Far > 30) // along the way, and a little up or down the stairs
			Goal = FRotator(FMath::Clamp(P->GetVelocity().Z * .09, -24., 16.) - 3, (To - At).Rotation().Yaw, 0);
		const FRotator D = (Goal - Turn).GetNormalized();
		Turn += FRotator(FMath::Clamp(D.Pitch * .10, -3., 3.), FMath::Clamp(D.Yaw * .11, -6.5, 6.5), 0);
		C->SetControlRotation(Turn);
		Slow = Far >= 30 && FVector::Dist(At, Was) < 1.5 ? Slow + 1 : 0;
		Was = At;
		if (Slow > 45)
		{
			++Stuck;
			FHitResult H;
			FCollisionQueryParams Q;
			Q.AddIgnoredActor(P);
			const FVector Ahead = (To - At).GetSafeNormal2D();
			GetWorld()->SweepSingleByChannel(H, At, At + Ahead * 30, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(34, 80), Q);
			UE_LOG(LogTemp, Display, TEXT("JonF walk STUCK before %d at %.0f %.0f height %.0f on %s"), Next + 1, At.X, At.Y, At.Z - 89, H.GetActor() ? *H.GetActor()->GetName() : TEXT("nothing"));
			P->SetActorLocation(To + FVector(0, 0, 5));
			Slow = 0;
		}
		Shown = k;
		FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
		return;
	}
	if (bLife)
	{
		constexpr int32 Warm = 90, Each = 180; // pictures before the film starts, and on one person
		static float Seconds = 45;
		static TArray<AJfFighter*> All;
		static TArray<FString> Did;
		static FVector Eye(0), Look(0);
		static int32 Who = -1, Cut = 0, Hidden = 0;
		static TArray<int32> DidAt;
		if (Frame == 0)
		{
			FParse::Value(FCommandLine::Get(), TEXT("JfSeconds="), Seconds);
			for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) All.Add(*It);
			Did.SetNum(All.Num());
			DidAt.SetNumZeroed(All.Num());
		}
		const int32 k = Frame - Warm;
		if (!All.Num() || k > Seconds * 30)
		{
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
		if (k == 0) UE_LOG(LogTemp, Display, TEXT("JonF film starts %.3f"), GetWorld()->GetTimeSeconds());
		for (int32 i = 0; i < All.Num(); ++i)
			if (All[i]->Mind && All[i]->Mind->Doing() != Did[i])
			{
				Did[i] = All[i]->Mind->Doing();
				DidAt[i] = Frame;
				const FVector L = All[i]->GetActorLocation();
				UE_LOG(LogTemp, Display, TEXT("JonF life %.1f %s %s at %.0f %.0f turned %.0f"), k / 30.f, *All[i]->Who, *Did[i], L.X, L.Y, All[i]->GetActorRotation().Yaw);
			}
		if (static const bool bCuts = FParse::Param(FCommandLine::Get(), TEXT("JfCuts")); bCuts && k > 0) // the sword on people who are busy, and back together
		{
			AJfFighter* Poor = All[(k / 180) % All.Num()];
			const int32 In = k % 180;
			if (In >= 54 && In <= 60) // the eyes follow a moment after the pawn, so she is faced first
			{
				const FVector D = Poor->GetActorForwardVector(), To = Poor->Body->GetBoneLocation(TEXT("Hips")) + D * 150;
				P->UseSword();
				P->SetActorLocation(FVector(To.X, To.Y, Poor->GetActorLocation().Z + 4));
				C->SetControlRotation(FRotator(-6.f - (k / 180 * 7) % 20, (-D).Rotation().Yaw, 0));
			}
			if (In == 60)
			{
				UE_LOG(LogTemp, Display, TEXT("JonF life %.1f swing at %s during %s"), k / 30.f, *Poor->Who, *Poor->Mind->Doing());
				P->SwingAt(float((k / 180 * 37) % 360), true);
			}
			if (In == 90) UE_LOG(LogTemp, Display, TEXT("JonF life %.1f %s is %s"), k / 30.f, *Poor->Who, Poor->IsWhole() ? TEXT("whole") : TEXT("cut"));
			if (In == 170) P->ResetAll();
			if (In >= 54 && In <= 75)
			{
				++Frame;
				return; // the camera is the sword hand for a moment
			}
		}
		auto Between = [&](const AJfFighter* F, const FVector& A, const FVector& B) // somebody stands in the picture
		{
			for (const AJfFighter* O : All)
			{
				const double Z = O->GetActorLocation().Z;
				if (O != F && FMath::PointDistToSegment(O->GetActorLocation(), FVector(A.X, A.Y, Z), FVector(B.X, B.Y, Z)) < 45) return true;
			}
			return false;
		};
		if (Who >= 0) Hidden = Between(All[Who], All[Who]->GetActorLocation(), Eye) ? Hidden + 1 : 0;
		bool bCut = Who < 0 || k == 0 || Frame - Cut >= Each || (Hidden > 8 && Frame - Cut > 45);
		// stay until she is done, but not for long
		if (bCut && Who >= 0 && k > 0 && Hidden <= 8 && Did[Who] != TEXT("Idle") && Frame - DidAt[Who] < 150 && Frame - Cut < Each + 90) bCut = false;
		if (bCut)
		{
			int32 Pick = 0;
			double Top = -1e9;
			for (int32 i = 0; i < All.Num(); ++i)
			{
				double S = (i == Who ? -60 : 0) + (Did[i] == TEXT("Idle") ? -50 : 0) - FMath::Min(Frame - DidAt[i], 300) * .2;
				if (All[i]->Mind && All[i]->Mind->Down()) S += 20;
				if (S > Top)
				{
					Top = S;
					Pick = i;
				}
			}
			Who = Pick;
			Cut = Frame;
			Hidden = 0;
		}
		AJfFighter* F = All[Who];
		const FVector Mid = F->Body->GetBoneLocation(TEXT("Spine1"));
		if (bCut) // a new place for the camera: in front of her if it can be, with nothing between
		{
			double Best = -1e9;
			for (int32 a = 0; a < 24; ++a)
				for (const double Far : {230., 300., 370.})
				{
					const FVector D = FRotator(0, a * 15, 0).Vector(), At = FVector(Mid.X, Mid.Y, F->GetActorLocation().Z + 55) + D * Far;
					FHitResult H;
					FCollisionQueryParams Q(SCENE_QUERY_STAT(JfLife), true, P);
					for (AJfFighter* O : All) Q.AddIgnoredActor(O);
					double S = (D | F->GetActorForwardVector()) * 100 + Far * .15;
					if (GetWorld()->SweepSingleByChannel(H, Mid, At, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12), Q)) S -= 1000 - H.Distance;
					if (Between(F, F->GetActorLocation(), At)) S -= 300;
					for (const AJfFighter* O : All)
						if (O != F && FVector::Dist2D(O->GetActorLocation(), At) < 130) S -= 150; // or she walks into the camera
					if (S > Best)
					{
						Best = S;
						Eye = At;
					}
				}
			Look = Mid;
		}
		Look = FMath::Lerp(Look, Mid, .10);
		Cam(Eye, Look, FMath::Clamp(FMath::RadiansToDegrees(2 * FMath::Atan(185. / FVector::Dist(Eye, Look))), 48., 84.));
		if (k >= 0 && Kind == TEXT("life"))
		{
			Shown = k;
			FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
		}
		++Frame;
		return;
	}
	if (bFilmIt)
	{
		constexpr int32 Warm = 120, Each = 85;
		const int32 k = FMath::Max(0, Frame - Warm), Last = Each * (Path.Num() - 1);
		if (k > Last)
		{
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
		const float x = Path.Num() > 1 ? FMath::Min(float(k) / Each, Path.Num() - 1.001f) : 0;
		const int32 i = FMath::FloorToInt(x);
		const float u = x - i;
		auto Q = [&](int32 n) -> const FJfView& { return Path[FMath::Clamp(n, 0, Path.Num() - 1)]; };
		auto Curve = [&](auto Get) { return .5 * (2. * Get(Q(i)) + (Get(Q(i + 1)) - Get(Q(i - 1))) * u + (2. * Get(Q(i - 1)) - 5. * Get(Q(i)) + 4. * Get(Q(i + 1)) - Get(Q(i + 2))) * u * u +
												  (3. * Get(Q(i)) - Get(Q(i - 1)) - 3. * Get(Q(i + 1)) + Get(Q(i + 2))) * u * u * u); };
		Cam(Curve([](const FJfView& W) { return W.At; }), Curve([](const FJfView& W) { return W.Look; }), FMath::Lerp(Q(i).Fov, Q(i + 1).Fov, u));
		if (Frame >= Warm)
		{
			Shown = k;
			FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
		}
		++Frame;
		return;
	}
	constexpr double Wait = 3.;
	static int32 Now = -1;
	static bool bAsked = false;
	const double T0 = FPlatformTime::Seconds();
	if (Now < 0 || (bAsked && T0 - Since > Wait + .3))
	{
		if (Now >= 0)
			UE_LOG(LogTemp, Display, TEXT("JonF view %d: %.1f ms on the graphics card, %.1f ms per frame"), Now, Gpu / FMath::Max(1, Count), 1000 * 2. / FMath::Max(1, Count));
		if (++Now >= V.Num())
		{
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
		Since = T0 + (Now == 0 ? 9 : 0);
		bAsked = false;
		Gpu = 0;
		Count = 0;
	}
	Cam(V[Now].At, V[Now].Look, V[Now].Fov);
	if (T0 - Since > 1 && T0 - Since <= Wait)
	{
		Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		++Count;
	}
	if (!bAsked && T0 - Since > Wait)
	{
		bAsked = true;
		Shown = Now;
		FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
	}
}

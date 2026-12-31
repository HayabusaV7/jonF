#include "JfPlayer.h"
#include "JfFighter.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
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
 * "film" flies past all of them, 30 pictures a second. "check" looks along the floor and at every corner, to find things that float. */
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
	const bool bFilmIt = Kind == TEXT("film");
	const TArray<FJfView>& V = Kind == TEXT("check") ? Check : Stills;
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("JfFilm") / TEXT("Tour_") + Kind;
	static int32 Shown = -1;
	static double Since = 0, Gpu = 0;
	static int32 Count = 0;
	if (Frame < 0)
	{
		Frame = 0;
		P->bFilm = true;
		P->SetActorEnableCollision(false);
		P->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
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

// Shows off and tests the sword and the hand by itself: -JfTour=sword or -JfTour=hand in the level Slash_Test. Pictures in Saved/JfFilm/Tour_<kind>.
#include "JfPlayer.h"
#include "JfFighter.h"
#include "JfGarment.h"
#include "JfRack.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "GameFramework/PawnMovementComponent.h"
#include "UnrealClient.h"

void AJfGameMode::Arena(const FString& Kind)
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	static constexpr int32 Warm = 120, Rate = 60;
	struct FStep
	{
		float At;
		TFunction<void()> Do;
	};
	struct FMove // for the hand, seen from the eyes
	{
		float From, To;
		FVector A, B;
	};
	static TArray<FStep> S;
	static TArray<FMove> H;
	static int32 Next = 0, Shown = -1;
	static TMap<FString, AJfFighter*> Who;
	static float End = 1;
	if (Frame < 0)
	{
		Frame = 0;
		FApp::SetUseFixedTimeStep(true);
		FApp::SetFixedDeltaTime(1. / Rate);
		P->bClean = true;
		const FString Dir = FPaths::ProjectSavedDir() / TEXT("JfFilm") / TEXT("Tour_") + Kind;
		UGameViewportClient::OnScreenshotCaptured().AddWeakLambda(
			this,
			[Dir](int32 W, int32 Hi, const TArray<FColor>& Got)
			{
				TArray<FColor> Px = Got;
				for (FColor& K : Px) K.A = 255;
				FImageUtils::SaveImageByExtension(*(Dir / FString::Printf(TEXT("f_%05d.jpg"), Shown)), FImageView(Px.GetData(), W, Hi), 92);
			});
		for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It) Who.Add(It->Who, *It);
		float t = 0;
		auto Add = [&](float Wait, TFunction<void()> D)
		{
			t += Wait;
			S.Add({t, MoveTemp(D)});
		};
		auto Stand = [=](const FVector& Target, const FVector& From, float Up) // in front of something, looking at it
		{
			P->SetActorLocation(FVector(From.X, From.Y, 89));
			P->GetMovementComponent()->StopMovementImmediately();
			const FVector E(From.X, From.Y, 89 + 66);
			C->SetControlRotation((Target + FVector(0, 0, Up) - E).Rotation());
		};
		auto Face = [=](const TCHAR* N, float Back, float Turn, float Up)
		{
			if (const AJfFighter* F = Who.FindRef(N))
				Stand(F->GetActorLocation(), F->GetActorLocation() + F->GetActorForwardVector().RotateAngleAxis(Turn, FVector::UpVector) * Back, Up);
		};
		if (Kind == TEXT("sword"))
		{
			Add(0, [=] { Face(TEXT("Brawler"), 235, 8, 25); });
			Add(.1f, [=] { P->UseBall(); });
			Add(.5f, [=] { P->UseSword(); });
			Add(1.3f, [=] { P->SwingAt(-155, false); });
			Add(.40f, [=] { P->SwingAt(-25, false); });
			Add(.40f, [=] { P->SwingAt(-90, false); });
			Add(1.5f,
				[=]
				{
					P->ResetAll();
					Face(TEXT("Smith"), 290, -6, 20);
				});
			Add(.9f, [=] { P->Press(true); });
			Add(.75f, [=] { P->Press(false); });
			Add(2.6f,
				[=]
				{
					P->ResetAll();
					Face(TEXT("Scout"), 250, 4, 22);
				});
			Add(.9f, [=] { P->Stab(); });
			Add(1.6f,
				[=]
				{
					P->ResetAll();
					Face(TEXT("Brawler"), 300, 0, 10);
				});
			Add(.7f, [=] { P->Press(true); });
			Add(.6f, [=] { P->SwingAt(-168, true); });
			Add(2.4f, [=] { Stand(FVector(60, -430, 130), FVector(40, -310, 0), 0); });
			Add(.8f, [=] { P->SwingAt(-150, false); });
			Add(.45f, [=] { P->SwingAt(-20, false); });
			Add(1.4f, [=] { P->Press(true); });
			Add(.6f, [=] { P->SwingAt(-95, true); });
			Add(2.f,
				[=]
				{
					Stand(FVector(900 * FMath::Cos(.26f), 900 * FMath::Sin(.26f), 140), FVector(790 * FMath::Cos(.26f), 790 * FMath::Sin(.26f), 0),
						  0);
				});
			Add(.7f, [=] { P->SwingAt(-25, false); });
			Add(1.2f, [] {});
		}
		else
		{
			auto Go = [&](float Seconds, const FVector& A, const FVector& B) { H.Add({t, t + Seconds, A, B}); };
			Add(0, [=] { Stand(FVector(60, -430, 128), FVector(62, -352, 0), 0); });
			Add(.1f, [=] { P->UseHand(); });
			Add(.5f, [] {});
			Go(.7f, FVector(50, 12, -14), FVector(66, -10, -2)); // free over the cloth
			Add(.7f, [] {});
			Go(.6f, FVector(66, -10, -2), FVector(70, 16, -8));
			Add(.65f, [=] { P->TakeHold(); });
			Add(.25f, [] {});
			Go(.8f, FVector(70, 16, -8), FVector(58, 20, -14)); // a tug, and back
			Add(.9f, [] {});
			Go(.5f, FVector(58, 20, -14), FVector(68, 17, -9));
			Add(.8f, [] {});
			Go(1.6f, FVector(68, 17, -9), FVector(34, 6, -26)); // until it gives
			Add(2.2f, [=] { P->LetGo(); });
			Add(1.2f,
				[=]
				{
					P->ResetAll();
					Face(TEXT("Scout"), 86, 150, 30);
				});
			for (const TCHAR* N : {TEXT("Scout"), TEXT("Smith"), TEXT("Brawler")})
			{
				const bool bCape = FString(N) == TEXT("Scout"), bApron = FString(N) == TEXT("Smith");
				Add(.2f, [=] { Face(N, bCape ? 84 : bApron ? 70 : 80, bCape ? 155 : bApron ? 14 : 62, bCape ? 18 : bApron ? 6 : 26); });
				Go(.1f, FVector(44, 14, -12), FVector(44, 14, -12));
				Add(.6f, [] {});
				Go(.6f, FVector(44, 14, -12), FVector(72, 2, -1));
				Add(.75f, [=] { P->TakeHold(); });
				Add(.35f, [] {});
				Go(.9f, FVector(72, 2, -1), FVector(54, 14, -8));
				Add(1.1f, [] {});
				Go(1.5f, FVector(54, 14, -8), FVector(32, 20, -20));
				Add(2.1f, [=] { P->LetGo(); });
				Add(1.3f, [] {});
			}
		}
		End = t + .5f;
	}
	const int32 k = Frame - Warm;
	const float Now = (float)k / Rate;
	if (k == 0) UE_LOG(LogTemp, Display, TEXT("JonF film starts %.3f"), GetWorld()->GetRealTimeSeconds());
	while (k >= 0 && Next < S.Num() && Now >= S[Next].At)
	{
		UE_LOG(LogTemp, Display, TEXT("JonF arena %.2f step %d"), Now, Next);
		S[Next++].Do();
	}
	for (const FMove& M : H)
		if (Now >= M.From && Now <= M.To + .02f)
			P->HandAt = FMath::Lerp(M.A, M.B, FMath::SmoothStep(0.f, 1.f, FMath::Clamp((Now - M.From) / (M.To - M.From), 0.f, 1.f)));
	if (Now > End)
	{
		C->ConsoleCommand(TEXT("quit"));
		return;
	}
	if (k >= 0 && !FParse::Param(FCommandLine::Get(), TEXT("JfNoPictures")))
	{
		Shown = k;
		FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false);
	}
	++Frame;
}

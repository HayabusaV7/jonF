// Shows off and tests the sword and the hand by itself: -JfTour=sword or -JfTour=hand in the level Slash_Test, and in the tavern or the yard
// -JfTour=touch (a hand on them, and what they make of it) and -JfTour=wound (scratches, gashes, lost limbs, how they go on, crouching).
// Pictures in Saved/JfFilm/Tour_<kind>.
#include "JfPlayer.h"
#include "JfFighter.h"
#include "JfGarment.h"
#include "JfMind.h"
#include "JfVoice.h"
#include "Components/SkeletalMeshComponent.h"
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

FTransform JfWidest(const UWorld* W, float Floor);
void AJfGameMode::Arena(const FString& Kind)
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	static constexpr int32 Warm = 120;
	const bool bNew = Kind == TEXT("touch") || Kind == TEXT("wound") || Kind == TEXT("meet");
	const int32 Rate = bNew ? 30 : 60;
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
	struct FAim // for the hand, on her: from one place to another, in centimeters from a bone (to the front, to her left, up)
	{
		float From, To;
		AJfFighter* On;
		FName A, B;
		FVector Oa, Ob;
		float Rubs;
	};
	struct FTurn // the camera goes round somebody
	{
		float From, To;
		AJfFighter* On;
		float A, B, Far0, Far1, Up0, Up1;
	};
	static TArray<FTurn> R;
	static TArray<FAim> G;
	static AJfFighter* Watch = nullptr;
	static float Ground = 0, Low = 0;
	static TMap<FString, FTransform> Home;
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
		for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		{
			Who.Add(It->Who, *It);
			Home.Add(It->Who, It->GetActorTransform());
			Ground = It->GetActorLocation().Z - 85;
		}
		float t = 0;
		auto Add = [&](float Wait, TFunction<void()> D)
		{
			t += Wait;
			S.Add({t, MoveTemp(D)});
		};
		auto Stand = [=](const FVector& Target, const FVector& From, float Up) // in front of something, looking at it
		{
			P->SetActorLocation(FVector(From.X, From.Y, Ground + 89));
			P->GetMovementComponent()->StopMovementImmediately();
			const FVector E(From.X, From.Y, Ground + 89 + 66);
			C->SetControlRotation((Target + FVector(0, 0, Up) - E).Rotation());
		};
		auto Face = [=](const TCHAR* N, float Back, float Turn, float Up)
		{
			if (const AJfFighter* F = Who.FindRef(N))
				Stand(F->GetActorLocation(), F->GetActorLocation() + F->GetActorForwardVector().RotateAngleAxis(Turn, FVector::UpVector) * Back, Up);
		};
		if (bNew)
		{
			FJfMind::bOn = false;
			const bool bInn = GetWorld()->GetMapName().Contains(TEXT("Tavern"));
			const FTransform Place = bInn ? JfWidest(GetWorld(), Ground) : FTransform::Identity;
			auto Bring = [=](const TCHAR* N) // one of them comes to the free place, the others go back to theirs
			{
				P->ResetAll();
				Watch = nullptr;
				Low = 0;
				P->bLow = false;
				FJfMind::bOn = false;
				AJfFighter* F = Who.FindRef(N);
				if (!F || !bInn) return;
				const FVector At(Place.GetLocation().X, Place.GetLocation().Y, Ground + 85), D = Place.GetRotation().GetForwardVector();
				for (auto& Q : Who)
				{
					Q.Value->SetActorTransform(Home[Q.Key]);
					if (Q.Value != F && FVector::Dist2D(Home[Q.Key].GetLocation(), At + D * 60) < 170)
						Q.Value->SetActorLocation(At - D.RotateAngleAxis(Q.Key < F->Who ? 40 : -40, FVector::UpVector) * 190);
				}
				F->SetActorLocationAndRotation(At, Place.GetRotation());
			};
			auto Rub = [&](float Seconds, const TCHAR* N, const TCHAR* A, const FVector& Oa, const TCHAR* B, const FVector& Ob, float Rubs = 0)
			{
				G.Add({t, t + Seconds, Who.FindRef(N), A, B, Oa, Ob, Rubs});
				t += Seconds;
			};
			auto Free = [&](float Seconds, const FVector& A, const FVector& B)
			{
				H.Add({t, t + Seconds, A, B});
				t += Seconds;
			};
			const FVector Off(40, 16, -16);
			if (Kind == TEXT("meet")) // the new ones: once round her, her face, a word, and her walk
			{
				FString Only;
				FParse::Value(FCommandLine::Get(), TEXT("JfWho="), Only);
				for (const TCHAR* N : {TEXT("Singer"), TEXT("Seer")})
				{
					AJfFighter* F = Who.FindRef(N);
					if (!F || (!Only.IsEmpty() && Only != N)) continue;
					auto Round = [&](float Seconds, float A, float B, float Far0, float Far1, float Up0, float Up1)
					{
						R.Add({t, t + Seconds, F, A, B, Far0, Far1, Up0, Up1});
						t += Seconds;
					};
					Add(0,
						[=]
						{
							Bring(N);
							Face(N, 200, 0, 0);
							P->UseBall();
							P->bFilm = true;
							P->SetActorEnableCollision(false);
						});
					Round(1.2f, -20, -20, 205, 205, -2, -2);
					Round(7, -20, 340, 205, 205, -2, -2);
					Add(0,
						[=]
						{
							if (F->Voice) F->Voice->Speak(TEXT("talk"), true, .6f);
						});
					Round(3.2f, 20, -14, 86, 80, 60, 62);
					Add(0,
						[=]
						{
							if (F->Voice) F->Voice->Speak(TEXT("notice"), true, .5f);
						});
					Round(3.2f, -14, 24, 80, 92, 62, 50);
					Add(0,
						[=]
						{
							if (!F->Mind) return; // she has no clips yet
							FJfMind::bOn = true;
							F->Mind->Gait = 2;
							for (int32 a = 0; a < 24; ++a)
								if (F->Mind->GoTo(F->GetActorLocation() +
												  FRotator(0, F->GetActorRotation().Yaw + (a % 2 ? -1 : 1) * (60 + (a % 12) * 9), 0).Vector() *
													  (a < 12 ? 330 : 220)))
									break;
							Watch = F;
						});
					t += 6.5f;
				}
			}
			else if (Kind == TEXT("touch"))
			{
				Add(0,
					[=]
					{
						Bring(TEXT("Brawler"));
						Face(TEXT("Brawler"), 66, 4, 44);
						P->UseHand();
					});
				const TCHAR* N = TEXT("Brawler");
				Free(.8f, Off, FVector(50, 14, -14));
				Rub(1.1f, N, TEXT("LeftForeArm"), FVector(8, 2, 0), TEXT("LeftForeArm"), FVector(5, 2, 2));
				Rub(1.7f, N, TEXT("LeftForeArm"), FVector(5, 2, 2), TEXT("LeftArm"), FVector(7, 3, 1));
				Free(.6f, FVector(50, 6, 2), FVector(46, 10, 12));
				Rub(3.6f, N, TEXT("Head"), FVector(6, 5, 17), TEXT("Head"), FVector(6, -5, 17), 3);
				Free(.9f, FVector(52, 8, 10), FVector(44, 16, -12));
				Add(.8f, [=] { Face(TEXT("Brawler"), 66, 4, 30); });
				Rub(3.2f, N, TEXT("Spine1"), FVector(9, 6, -2), TEXT("Spine1"), FVector(9, -6, -2), 5);
				Free(.5f, FVector(50, 6, -16), FVector(44, 12, -16));
				Add(1.2f, [] {});
				Rub(1.3f, N, TEXT("Spine1"), FVector(15, 5, 0), TEXT("Spine2"), FVector(12, 5, 7)); // a slip, and she does not like it
				Free(.5f, FVector(44, 14, -14), FVector(42, 18, -18));
				Add(2.1f, [=] { Face(TEXT("Brawler"), 66, 4, 30); });
				Rub(1.2f, N, TEXT("Spine1"), FVector(15, 5, 0), TEXT("Spine2"), FVector(12, 5, 7));
				Free(.5f, FVector(44, 14, -14), FVector(42, 18, -18));
				Add(2.7f,
					[=]
					{
						Bring(TEXT("Scout"));
						Face(TEXT("Scout"), 64, -6, 50);
					});
				N = TEXT("Scout");
				Free(.6f, Off, FVector(50, 14, 0));
				Rub(1.4f, N, TEXT("Head"), FVector(9, 5, 4), TEXT("Head"), FVector(9, 5, 2), 1); // her cheek
				Rub(2.4f, N, TEXT("Head"), FVector(6, 5, 16), TEXT("Head"), FVector(6, -5, 16), 2);
				Free(.8f, FVector(52, 8, 10), FVector(46, 16, -6));
				Rub(.8f, N, TEXT("LeftHand"), FVector(7, 0, 0), TEXT("LeftHand"), FVector(6, 0, 0));
				Rub(1.6f, N, TEXT("LeftHand"), FVector(6, 0, 0), TEXT("LeftForeArm"), FVector(6, 2, 0));
				Add(.8f,
					[=]
					{
						Bring(TEXT("Smith"));
						Face(TEXT("Smith"), 62, 8, 54);
					});
				N = TEXT("Smith");
				Free(.6f, Off, FVector(50, 14, 4));
				Rub(.9f, N, TEXT("Head"), FVector(5, 5, 20), TEXT("Head"), FVector(5, 2, 20));
				Rub(2.2f, N, TEXT("Head"), FVector(6, 5, 17), TEXT("Head"), FVector(6, -5, 17), 2);
				Free(1.4f, FVector(52, 6, 8), Off);
			}
			else
			{
				Add(0,
					[=]
					{
						Bring(TEXT("Brawler"));
						Face(TEXT("Brawler"), 118, 2, 14);
						P->UseSword();
					});
				Add(1.f, [=] { P->SwingAt(-35, false); });
				Add(1.8f, [=] { P->SwingAt(-172, true, 200); }); // a short heavy blow: a gash
				Add(2.4f, [=] { Face(TEXT("Brawler"), 62, -24, 6); });
				Add(2.2f, [=] { Face(TEXT("Brawler"), 74, 6, 30); });
				Add(1.8f,
					[=]
					{
						P->UseHand();
						P->HandAt = FVector(44, 14, -14);
					});
				Rub(1.1f, TEXT("Brawler"), TEXT("LeftForeArm"), FVector(8, 2, 0), TEXT("LeftArm"), FVector(7, 3, 0));
				Free(.6f, FVector(50, 14, -6), Off);
				Add(.5f,
					[=]
					{
						Face(TEXT("Brawler"), 185, 20, 10);
						P->UseBall();
						Watch = Who.FindRef(TEXT("Brawler"));
						if (Watch && Watch->Mind) Watch->Mind->Hold(0);
						FJfMind::bOn = true; // she walks on, as well as she can
						if (Watch && Watch->Mind)
							for (int32 a = 0; a < 24; ++a) // the longest way there is
							{
								const FVector D = FRotator(0, Watch->GetActorRotation().Yaw + (a % 2 ? -1 : 1) * (70 + (a % 12) * 9), 0).Vector();
								if (Watch->Mind->GoTo(Watch->GetActorLocation() + D * (a < 12 ? 300 : 190))) break;
							}
					});
				Add(9.f,
					[=]
					{
						Bring(TEXT("Smith"));
						Face(TEXT("Smith"), 118, -24, 24);
						P->UseSword();
					});
				Add(.9f, [=] { P->SwingAt(-62, true, 125); }); // an arm
				Add(4.2f,
					[=]
					{
						Face(TEXT("Smith"), 128, 6, -30);
						P->bLow = true; // he ducks, and cuts low
						Watch = Who.FindRef(TEXT("Smith"));
						Low = -22;
					});
				Add(1.3f, [=] { P->SwingAt(-170, true, 330); });
				Add(1.6f,
					[=]
					{
						Low = 0;
						Face(TEXT("Smith"), 190, 25, -30);
						P->bLow = false;
					});
				Add(5.5f,
					[=]
					{
						Bring(TEXT("Scout"));
						Face(TEXT("Scout"), 122, 0, 26);
					});
				Add(.9f, [=] { P->SwingAt(-170, true, 170); }); // the same cut: first a split belly
				Add(3.4f, [=] { Face(TEXT("Scout"), 122, 0, 26); });
				Add(.3f, [=] { P->SwingAt(-170, true); }); // then all the way
				Add(1.5f, [=] { Face(TEXT("Scout"), 190, 10, -75); });
				Add(13.f, [] {}); // and what is left of her clothes goes
			}
		}
		else if (Kind == TEXT("sword"))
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
			Add(.1f,
				[=]
				{
					P->UseHand();
					P->bTouch = false;
				});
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
	const FTransform Eyes = P->Eye->GetComponentTransform();
	for (const FAim& M : G)
		if (Now >= M.From && Now <= M.To && M.On)
		{
			const FTransform T_(M.On->GetActorRotation());
			const float u = (Now - M.From) / (M.To - M.From),
						a = M.Rubs > 0 ? .5f - .5f * FMath::Cos(u * M.Rubs * 2 * PI) : FMath::SmoothStep(0.f, 1.f, u);
			auto Spot = [&](FName Bone, const FVector& O) { return M.On->Body->GetBoneLocation(Bone) + T_.TransformVector(FVector(O.X, -O.Y, O.Z)); };
			const FVector Q = Eyes.InverseTransformPosition(FMath::Lerp(Spot(M.A, M.Oa), Spot(M.B, M.Ob), a));
			P->HandAt = FMath::Lerp(P->HandAt, Q, M.Rubs > 0 ? .5 : .22);
		}
	for (const FTurn& M : R)
		if (Now >= M.From && Now < M.To)
		{
			const float u = FMath::SmoothStep(0.f, 1.f, (Now - M.From) / (M.To - M.From));
			const FVector Mid = M.On->GetActorLocation() + FVector(0, 0, FMath::Lerp(M.Up0, M.Up1, u)),
						  W = Mid +
							  M.On->GetActorForwardVector().RotateAngleAxis(FMath::Lerp(M.A, M.B, u), FVector::UpVector) *
								  FMath::Lerp(M.Far0, M.Far1, u) +
							  FVector(0, 0, 8);
			P->GetMovementComponent()->StopMovementImmediately();
			P->SetActorLocation(W - (Eyes.GetLocation() - P->GetActorLocation()));
			C->SetControlRotation((Mid - W).Rotation());
		}
	if (Watch)
	{
		const FRotator To = (Watch->GetActorLocation() + FVector(0, 0, Low ? Low : Watch->OnFloor() ? -45 : 18) - Eyes.GetLocation()).Rotation();
		C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), To, 1.f / Rate, 5));
	}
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

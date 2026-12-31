#include "JfPlayer.h"
#include "JfFighter.h"
#include "JfSoft.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "ImageUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

/** Physics film: movement, a ball, a test pad, an invisible wall, cut clothes, torn clothes and a cut body. Every frame is one thirtieth of a second
 * and one picture in Saved/JfFilm/<Who>, however long the PC needs for it. chapters.txt says at which picture each part starts. */
void AJfGameMode::Film(const FString& Who)
{
	AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	APlayerController* C = UGameplayStatics::GetPlayerController(this, 0);
	if (!P || !C) return;
	AJfFighter* A = nullptr;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		if (It->Who == Who) A = *It;
	if (!A) return;
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("JfFilm") / Who;
	static TWeakObjectPtr<AStaticMeshActor> Pad, Pane;
	static FString Chapters;
	static float Free = 0;
	static constexpr int32 Warm = 90; // the first three seconds are not kept
	if (Frame < 0)
	{
		for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
			if (*It != A)
			{
				It->SetActorLocation(FVector(0, 6000, 85));
				It->SetActorHiddenInGame(true);
			}
		A->SetActorLocation(FVector(0, 0, A->GetActorLocation().Z));
		P->bFilm = true;
		P->SetActorEnableCollision(false);
		P->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
		P->UseBall(); // no sword in the picture
		FApp::SetUseFixedTimeStep(true);
		FApp::SetFixedDeltaTime(1. / 30);
		auto Thing = [&](const TCHAR* Mesh, const TCHAR* Look)
		{
			AStaticMeshActor* M = GetWorld()->SpawnActor<AStaticMeshActor>();
			M->SetMobility(EComponentMobility::Movable);
			M->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, Mesh));
			if (UMaterialInterface* L = LoadObject<UMaterialInterface>(nullptr, Look)) M->GetStaticMeshComponent()->SetMaterial(0, L);
			M->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			M->GetStaticMeshComponent()->SetCastShadow(false);
			M->SetActorHiddenInGame(true);
			M->SetActorEnableCollision(false);
			M->SetActorLocation(FVector(0, 0, -5000)); // out of the way until it is needed
			return M;
		};
		Pad = Thing(TEXT("/Engine/BasicShapes/Cube.Cube"), TEXT("/Game/JonF/Materials/M_JF_Glass.M_JF_Glass")); // clear, so one sees what it does
		Pane = Thing(TEXT("/Engine/BasicShapes/Plane.Plane"), TEXT("/Game/JonF/Materials/M_JF_Glass.M_JF_Glass"));
		Frame = 0;
		UGameViewportClient::OnScreenshotCaptured().AddWeakLambda(this,
																  [this, Dir](int32 W, int32 H, const TArray<FColor>& Got)
																  {
																	  TArray<FColor> Px = Got;
																	  for (FColor& K : Px) K.A = 255;
																	  FImageUtils::SaveImageByExtension(*(Dir / FString::Printf(TEXT("f_%05d.jpg"), Frame - Warm)),
																										FImageView(Px.GetData(), W, H), 93);
																  });
	}
	if (Frame >= Warm) FScreenshotRequest::RequestScreenshot(TEXT("film"), false, false); // drawn this frame, saved by the lines above
	const FVector Ahead = A->GetActorForwardVector(), Right = A->GetActorRightVector(), Up = FVector::UpVector, O = A->GetActorLocation();
	/** Back: cm away. Turn: degrees round her, 0 is in front. High: height of the camera over the floor. Look: height it looks at. */
	auto Cam = [&](float Back, float Turn, float High, float Look, float Fov, float Aside = 0)
	{
		const FVector D = Ahead.RotateAngleAxis(Turn, Up), At(O.X + D.X * Back, O.Y + D.Y * Back, O.Z - 85 + High);
		const FVector To = FVector(O.X, O.Y, O.Z - 85 + Look) + FVector::CrossProduct(Up, D) * Aside;
		P->SetActorLocation(At - FVector(0, 0, 66));
		C->SetControlRotation((To - At).Rotation());
		P->Eye->SetFieldOfView(Fov);
	};
	auto Mix = [](float a, float b, float x) { return FMath::Lerp(a, b, FMath::SmoothStep(0.f, 1.f, FMath::Clamp(x, 0.f, 1.f))); };
	auto Slow = [&](bool b)
	{
		if (P->bSlow != b) P->ToggleSlow();
	};
	auto Show = [&](AStaticMeshActor* M, const FVector& At, const FVector& Way, const FVector& Size)
	{
		M->SetActorHiddenInGame(false);
		M->SetActorLocationAndRotation(At, FRotationMatrix::MakeFromZX(Way, FVector::UpVector).ToQuat());
		M->SetActorScale3D(Size / 100);
	};
	const bool bSmith = Who == TEXT("Smith");
	const float Chest = bSmith ? 131.f : 113.f, Seat = bSmith ? 92.f : 80.f, Tall = bSmith ? 178.f : 157.f, Mid = Tall * .52f, Big = Tall / 157;
	/** Moves something flat toward her until it presses In cm deep. From: where it starts. The skin is found first, so the numbers are real. */
	float t = 0;
	const float Now = FMath::Max(0, Frame - Warm) / 30.f, Before = Now - 1.f / 30;
	struct FPart
	{
		const TCHAR* Name;
		float Long;
		TFunction<void(float, float)> Do; // seconds since it began, and the same one frame ago
	};
	auto When = [](float u, float b, float At) { return u >= At && b < At; };
	auto Reset = [&]
	{
		Slow(false);
		P->ResetAll();
		P->UseBall();
		for (AStaticMeshActor* M : {Pad.Get(), Pane.Get()})
		{
			M->SetActorHiddenInGame(true);
			M->SetActorLocation(FVector(0, 0, -5000));
		}
	};
	/** How far the wall is behind the first touch. Depth over time in, wall position out. */
	auto PushFlat = [&](AStaticMeshActor* M, bool bPad, const FVector& Way, float High, float Half, float Wide, float Depth, bool bFirst)
	{
		if (bFirst) // where does it touch her first
		{
			Free = 0;
			for (float z : {-6.f, -3.f, 0.f, 3.f, 6.f})
				for (float y = -14; y <= 14; y += 3.5f)
				{
					const FVector From = FVector(O.X, O.Y, O.Z - 85 + High + z) + (Up ^ Way) * y - Way * 60;
					if (FJfHit H; A->Trace(From, Way, H)) Free = FMath::Max(Free, 60 - H.Distance);
				}
			UE_LOG(LogTemp, Display, TEXT("JonF film %s: first touch %.1f cm in front of her middle"), *Who, Free);
		}
		const FVector At = FVector(O.X, O.Y, O.Z - 85 + High) - Way * (Free - Depth);
		Show(M, bPad ? At - Way * 2 : At, Way, bPad ? FVector(Half * 2, Wide, 4) : FVector(Half * 2, Wide, 1));
		return Depth > -1.5f ? A->SetWall(At, Way, Half) : 0.f;
	};
	static float Pose = 1.17f; // where in the stretch she holds still: arms level to the side
	FParse::Value(FCommandLine::Get(), TEXT("JfPose="), Pose);
	static FString Only; // -JfPart=Squeeze films that part alone
	FParse::Value(FCommandLine::Get(), TEXT("JfPart="), Only);
	const TArray<FPart> Parts = {
		{TEXT("Movement: hop and landing"), 9.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0)) Reset();
			 Cam(330 * Big, 24, Mid + 22, Mid + 16, 53);
			 if (When(u, b, .6f)) A->DoHop();
			 if (When(u, b, 3.6f)) Slow(true);
			 if (When(u, b, 8.f)) Slow(false);
		 }},
		{TEXT("Foam balls"), 5.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0)) Reset();
			 const float High = u < 2.4f ? Chest : Seat + 20;
			 Cam(230 * Big, u < 2.4f ? 18 : 40, High + 14, High, 60);
			 if (When(u, b, .5f)) P->ThrowBall();
			 if (When(u, b, .55f)) Slow(true);
			 if (When(u, b, 1.9f)) Slow(false);
			 if (When(u, b, 3.f)) P->ThrowBall();
		 }},
		{TEXT("Squeeze test: soft pad at three pressures"), 11.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0))
			 {
				 Reset();
				 A->HoldPose(Pose);
			 }
			 Cam(235, 66, Chest + 16, Chest + 10, 45);
			 if (u < .4f) return;
			 const float D = u < 1.6f   ? Mix(-22, 0, (u - .4f) / 1.2f)
							 : u < 3.f  ? Mix(0, 1.2f, (u - 1.6f) / .5f)
							 : u < 4.5f ? Mix(1.2f, 2.4f, (u - 3.f) / .5f)
							 : u < 6.4f ? Mix(2.4f, 3.8f, (u - 4.5f) / .6f)
										: Mix(3.8f, -26, (u - 6.4f) / .45f);
			 if (When(u, b, 6.3f)) Slow(true);
			 if (When(u, b, 9.6f)) Slow(false);
			 const float Deep = PushFlat(Pad.Get(), true, -Ahead, Chest, 13, 36, D, When(u, b, .4f));
			 if (Frame % 15 == 0) UE_LOG(LogTemp, Display, TEXT("JonF film %s: pad %.1f cm, soft parts %.1f cm"), *Who, D, Deep);
			 if (D < -3 && u > 6.4f) A->NoWall();
		 }},
		{TEXT("Invisible wall: she leans on it"), 8.5f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0))
			 {
				 Reset();
				 A->HoldPose(Pose);
			 }
			 Cam(255, Mix(16, 62, (u - 3.6f) / 1.6f), Chest + 14, Chest + 6, 50);
			 // the wall stands still 1.5 cm in front of her, and she leans into it from her feet
			 A->Tilt = u < 1.4f ? 0 : u < 5.8f ? Mix(0, 2.6f, (u - 1.4f) / 1.4f) + .25f * FMath::Sin((u - 2.8f) * 3) * Mix(0, 1, (u - 2.8f)) : Mix(2.6f, -1.f, (u - 5.8f) / .6f);
			 if (u > 7.f) A->Tilt = Mix(-1, 0, (u - 7.f) / .8f);
			 if (u >= .4f) PushFlat(Pane.Get(), false, -Ahead, Chest - 4, 22, 84, -1.4f, When(u, b, .4f));
			 if (u > 6.3f) A->NoWall();
		 }},
		{TEXT("Invisible wall: leaning back"), 7.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0))
			 {
				 Reset();
				 A->HoldPose(Pose);
			 }
			 Cam(300 * Big, Mix(150, 112, (u - 2.8f) / 1.6f), Seat + 28, Seat + 16, 54);
			 A->Tilt = u < 1.2f ? 0 : u < 4.8f ? -Mix(0, 3.2f, (u - 1.2f) / 1.4f) : -Mix(3.2f, -1.f, (u - 4.8f) / .6f);
			 if (u > 6.f) A->Tilt = Mix(1, 0, (u - 6.f) / .8f);
			 if (u >= .4f) PushFlat(Pane.Get(), false, Ahead, Seat, 27, 100, -1.4f, When(u, b, .4f));
			 if (u > 5.4f) A->NoWall();
		 }},
		{TEXT("Cutting only the clothes"), 13.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0))
			 {
				 Reset();
				 P->UseSword();
			 }
			 struct FCut
			 {
				 float At, Turn, Look, Aside, Angle;
			 };
			 const TArray<FCut> Cuts = bSmith ? TArray<FCut>{{.8f, 12, 112, 0, -12}, {3.f, 5, 84, 0, -165}, {5.2f, -14, 62, 0, -20}, {7.4f, 10, 46, 0, -160}}
											  : TArray<FCut>{{.8f, 12, 101, 8, -7}, {3.f, -12, 60, 0, -20}, {5.2f, 10, 44, 0, -160}, {7.4f, -14, 32, 0, -10}};
			 int32 k = 0;
			 while (k + 1 < Cuts.Num() && u > Cuts[k + 1].At - .7f) ++k;
			 if (u < 9.2f)
				 Cam(165, Cuts[k].Turn, Tall * .93f, Cuts[k].Look, 78, Cuts[k].Aside);
			 else
				 Cam(300 * Big, Mix(Cuts.Last().Turn, 30, (u - 9.2f) / 1.f), Mid + 25, Mid + 14, 54);
			 for (const FCut& K : Cuts)
				 if (When(u, b, K.At)) P->SwingAt(K.Angle, false);
			 if (When(u, b, 9.2f)) P->UseBall();
			 if (When(u, b, 9.7f)) A->DoHop(); // cut clothes in motion
		 }},
		{TEXT("Clothes wearing out in two steps"), 5.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0)) Reset();
			 Cam(300 * Big, Mix(-28, 32, u / 5), Mid + 14, Mid + 8, 56);
			 if (When(u, b, 1.2f) || When(u, b, 2.8f)) A->HarmAll();
		 }},
		{TEXT("Cutting the body"), 11.f,
		 [&](float u, float b)
		 {
			 if (When(u, b, 0))
			 {
				 Reset();
				 P->UseSword();
			 }
			 if (u < 5.f)
				 Cam(Mix(170, 215, (u - 1.6f) / 1.f), 14, Tall * .93f, u < 1.2f ? Tall * .60f : Mix(Tall * .60f, 55, (u - 1.2f) / .9f), 78);
			 else
				 Cam(200, 14, Tall * .93f, u < 6.4f ? 48 : Mix(48, 22, (u - 6.4f) / .6f), 74);
			 if (When(u, b, .7f)) P->SwingAt(-14, true);
			 if (When(u, b, .85f)) Slow(true);
			 if (When(u, b, 3.6f)) Slow(false);
			 if (When(u, b, 5.6f)) P->SwingAt(-160, true);
			 if (When(u, b, 7.f)) P->UseBall();
			 if (u > 7.f) Cam(230, Mix(14, 60, (u - 7.f) / 4.f), 165, 22, 60);
		 }},
		{TEXT("Her body has not noticed yet"), 21.f, // three deadly cuts: neck, waist, and the neck again in the middle of a stretch
		 [&](float u, float b)
		 {
			 const float v = FMath::Fmod(u, 7.f), w = b < 0 ? -1.f : FMath::Fmod(b, 7.f);
			 const bool bFirst = b < 0 || w > v;
			 const int32 k = FMath::Min(2, (int32)(u / 7));
			 if (bFirst)
			 {
				 Reset();
				 P->UseSword();
				 if (k == 2) A->DoStretch();
			 }
			 const float Hit = k == 2 ? 1.6f : .8f, High = k == 1 ? Tall * .66f : Tall * .81f;
			 Cam(Mix(165, 390 * Big, (v - Hit - .25f) / .5f), 20 + 10 * k, Mix(Tall * .93f, Mid + 30, (v - Hit - .25f) / .5f), Mix(High, Mid - 16, (v - Hit - .25f) / .5f),
				 Mix(76, 56, (v - Hit - .25f) / .5f));
			 if (v >= Hit && (bFirst || w < Hit)) P->SwingAt(k == 1 ? -8 : -5, true);
			 if (v >= Hit + .6f && (bFirst || w < Hit + .6f)) P->UseBall();
		 }},
	};
	if (Frame >= Warm)
	{
		bool bDone = true;
		for (const FPart& Q : Parts)
		{
			if (!Only.IsEmpty() && !FString(Q.Name).Contains(Only)) continue;
			if (Now < t + Q.Long)
			{
				if (Before < t || Frame == Warm) Chapters += FString::Printf(TEXT("%d|%s\n"), Frame - Warm + 1, Q.Name);
				Q.Do(Now - t, Frame == Warm ? -1.f : Before < t ? -1.f : Before - t);
				bDone = false;
				break;
			}
			t += Q.Long;
		}
		if (bDone)
		{
			FFileHelper::SaveStringToFile(Chapters + FString::Printf(TEXT("%d|end\n"), Frame - Warm), *(Dir / TEXT("chapters.txt")));
			C->ConsoleCommand(TEXT("quit"));
			return;
		}
	}
	else
		Cam(330, 24, Mid + 22, Mid + 16, 62);
	if (Frame % 60 == 0 && FParse::Param(FCommandLine::Get(), TEXT("JfSolid"))) // names everything solid around her, to find out what holds something up
	{
		TArray<FOverlapResult> R;
		FCollisionObjectQueryParams All(FCollisionObjectQueryParams::AllObjects);
		GetWorld()->OverlapMultiByObjectType(R, FVector(O.X, O.Y, 30), FQuat::Identity, All, FCollisionShape::MakeBox(FVector(120, 120, 22)));
		for (const FOverlapResult& H : R)
			if (H.GetComponent())
				UE_LOG(LogTemp, Display, TEXT("JonF solid %d: %s %s, kind %d, box %s to %s"), Frame, *GetNameSafe(H.GetActor()), *H.GetComponent()->GetName(),
					   (int32)H.GetComponent()->GetCollisionObjectType(), *H.GetComponent()->Bounds.GetBox().Min.ToCompactString(), *H.GetComponent()->Bounds.GetBox().Max.ToCompactString());
	}
	++Frame;
}

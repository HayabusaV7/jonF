#include "JfRoom.h"
#include "JfFighter.h"
#include "JfPlayer.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

AJfRoom::AJfRoom()
{
	PrimaryActorTick.bCanEverTick = true;
}
void AJfRoom::BeginPlay()
{
	Super::BeginPlay();
	for (const FString& Line : Zones)
	{
		TArray<FString> A, N;
		if (Line.ParseIntoArray(A, TEXT(";")) != 3 || A[1].ParseIntoArray(N, TEXT(",")) != 6) continue;
		FZone& Z = Parts.AddDefaulted_GetRef();
		Z.Name = A[0];
		Z.Box = FBox(FVector(FCString::Atof(*N[0]), FCString::Atof(*N[1]), FCString::Atof(*N[2])), FVector(FCString::Atof(*N[3]), FCString::Atof(*N[4]), FCString::Atof(*N[5])));
		A[2].ParseIntoArray(Z.Sees, TEXT(","));
	}
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TArray<ULightComponent*> L;
		It->GetComponents(L);
		for (ULightComponent* C : L)
			if (C->IsA<UPointLightComponent>() || C->IsA<UDirectionalLightComponent>())
				Lamps.Add({C, C->Intensity, FMath::FRandRange(0.f, 100.f), It->ActorHasTag(TEXT("Flicker")), C->IsA<UDirectionalLightComponent>(), C->IsA<UDirectionalLightComponent>() ? -1 : ZoneAt(C->GetComponentLocation())});
	}
}
int32 AJfRoom::ZoneAt(const FVector& P) const
{
	return Parts.IndexOfByPredicate([&](const FZone& Z) { return Z.Box.IsInsideOrOn(P); });
}
void AJfRoom::Tick(float Dt)
{
	Super::Tick(Dt);
	if (AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0)); P && !bCamera)
	{
		bCamera = true;
		P->Eye->PostProcessSettings.BloomIntensity = Bloom;
		P->Eye->PostProcessSettings.VignetteIntensity = Vignette;
		if (!Title.IsEmpty()) P->Say(Title);
	}
	const float T = GetWorld()->GetTimeSeconds();
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const int32 Here = Cam ? ZoneAt(Cam->GetCameraLocation()) : -1;
	for (FLamp& L : Lamps)
	{
		if (!L.Light.IsValid()) continue;
		const float Was = L.On;
		L.On = FMath::FInterpConstantTo(L.On, Here < 0 || L.Zone < 0 || Parts[Here].Sees.Contains(Parts[L.Zone].Name) ? 1 : 0, Dt, 3);
		if (L.On != Was) L.Light->SetVisibility(L.On > 0);
		if (L.On <= 0 || (!L.bFlicker && L.On == Was)) continue;
		const float Lick = L.bFlicker ? .10f * FMath::PerlinNoise1D(T * 1.7f + L.Seed) + .13f * FMath::PerlinNoise1D(T * 7.3f + L.Seed * 3) : 0; // slow breathing with small quick licks
		L.Light->SetIntensity(L.Full * L.On * (1 + Lick));
	}
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
	{
		FSeen& S = Seen.FindOrAdd(*It);
		const FVector At = It->GetActorLocation() + FVector(0, 0, 45);
		S.Look -= Dt;
		FVector Sum = FVector::ZeroVector;
		FLinearColor Hue = FLinearColor::Black;
		float All = 0;
		for (const FLamp& L : Lamps)
		{
			if (!L.Light.IsValid() || !L.Light->IsVisible()) continue;
			FVector To;
			float W = 0;
			if (L.bSun)
			{
				To = -L.Light->GetComponentTransform().GetUnitAxis(EAxis::X);
				if (S.Look <= 0) // does it come in through a window right here
				{
					FCollisionQueryParams Q;
					Q.AddIgnoredActor(*It);
					S.bSun = !GetWorld()->LineTraceTestByChannel(At, At + To * 3000, ECC_Visibility, Q);
				}
				W = S.bSun ? 1.2f : 0;
			}
			else
			{
				const UPointLightComponent* C = CastChecked<UPointLightComponent>(L.Light.Get());
				To = C->GetComponentLocation() - At;
				const float D = To.Size(), R = FMath::Max(C->AttenuationRadius, 1.f);
				if (D >= R) continue;
				To /= FMath::Max(D, 1.f);
				W = L.Light->Intensity * FMath::Square(1 - FMath::Square(FMath::Square(D / R))) / FMath::Square(FMath::Max(D, 60.f) / 100);
			}
			Sum += To * W;
			Hue += FLinearColor(L.Light->GetLightColor()) * W;
			All += W;
		}
		if (S.Look <= 0) S.Look = .25f;
		FVector Way = Sum.GetSafeNormal();
		if (Cam) // a little light always comes from the side of the camera, or a face in front of a window would be all shade
			Way = (Way + .45 * ((Cam->GetCameraLocation() - At).GetSafeNormal() + FVector(0, 0, .5)).GetSafeNormal()).GetSafeNormal(1e-4, FVector(.82, .36, .46));
		Hue *= 1 / FMath::Max(Hue.GetMax(), 1e-4f);
		const float Level = FMath::Lerp(Dark, Bright, All / (All + 2.2f));
		FLinearColor Key = FMath::Lerp(FLinearColor::White, Hue, All > 0 ? Color : 0) * Level;
		const float k = S.bFirst ? 1 : 1 - FMath::Exp(-6 * Dt);
		S.bFirst = false;
		S.Way = FMath::Lerp(S.Way, Way, k).GetSafeNormal();
		S.Key = FMath::Lerp(S.Key, Key, FMath::Max(k, .5f));
		if (!S.Spot.IsValid())
			if (UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")))
			{
				UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
				C->SetStaticMesh(Plane);
				C->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/JonF/World/Materials/M_JF_Contact.M_JF_Contact")));
				C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				C->SetCastShadow(false);
				C->SetUsingAbsoluteLocation(true);
				C->RegisterComponent();
				S.Spot = C;
			}
		if (UStaticMeshComponent* C = S.Spot.Get())
		{
			FHitResult Floor;
			const FVector Feet = It->GetActorLocation();
			const bool bFloor = GetWorld()->LineTraceSingleByObjectType(Floor, Feet, Feet - FVector(0, 0, 140), FCollisionObjectQueryParams(ECC_WorldStatic));
			C->SetVisibility(bFloor && It->IsAlive() && !It->IsHidden());
			if (bFloor) C->SetWorldLocation(Floor.ImpactPoint + FVector(0, 0, .6));
			C->SetWorldScale3D(FVector(.95, .95, 1));
		}
		It->SetLight(S.Way, S.Key, Shade * FMath::Lerp(.9f, 1.1f, All / (All + 2.2f)), Real, Self);
	}
}

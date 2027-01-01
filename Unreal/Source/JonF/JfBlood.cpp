#include "JfBlood.h"
#include "HAL/IConsoleManager.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

static const TCHAR* JfSettingsSlot = TEXT("JonF_Settings");
UJfSettings* UJfSettings::Get()
{
	static TWeakObjectPtr<UJfSettings> Now;
	if (Now.IsValid()) return Now.Get();
	UJfSettings* S = Cast<UJfSettings>(UGameplayStatics::LoadGameFromSlot(JfSettingsSlot, 0));
	if (!S) S = Cast<UJfSettings>(UGameplayStatics::CreateSaveGameObject(UJfSettings::StaticClass()));
	if (S) S->AddToRoot(); // one for the whole run
	Now = S;
	return S;
}
void UJfSettings::Keep()
{
	UGameplayStatics::SaveGameToSlot(this, JfSettingsSlot, 0);
}
/** Hands the graphics choices to Unreal. Works while the game runs. */
void UJfSettings::Apply()
{
	for (const TCHAR* N : {TEXT("r.Lumen.HardwareRayTracing"), TEXT("r.RayTracing.Shadows"), TEXT("r.Lumen.HardwareRayTracing.LightingMode")})
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N)) V->Set(bRays ? 1 : 0, ECVF_SetByGameSetting);
}
AJfSplash::AJfSplash()
{
	PrimaryActorTick.bCanEverTick = true;
	Drops = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Drops"));
	RootComponent = Drops;
	Drops->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Drops->SetCastShadow(false);
}
void AJfSplash::At(AActor* Owner, const FVector& Where, const FVector& Way)
{
	const UJfSettings* S = UJfSettings::Get();
	if (!Owner || !S || !S->bBlood) return;
	FActorSpawnParameters Sp;
	Sp.Owner = Owner;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AJfSplash* A = Owner->GetWorld()->SpawnActor<AJfSplash>(AJfSplash::StaticClass(), FTransform(Where), Sp);
	if (!A) return;
	A->Floor = (float)(Owner->GetActorLocation().Z - 85 - Where.Z);
	for (int32 i = 0; i < 12; ++i)
	{
		FDrop& D = A->All.AddDefaulted_GetRef();
		D.P = FVector::ZeroVector;
		D.V = Way * FMath::FRandRange(.4f, 1.3f) +
			  FVector(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(0.f, 130.f));
		D.Size = FMath::FRandRange(.8f, 2.4f);
	}
	A->Draw(true);
}
void AJfSplash::Sparks(AActor* Owner, const FVector& Where, const FVector& Way)
{
	FActorSpawnParameters Sp;
	Sp.Owner = Owner;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AJfSplash* A = Owner ? Owner->GetWorld()->SpawnActor<AJfSplash>(AJfSplash::StaticClass(), FTransform(Where), Sp) : nullptr;
	if (!A) return;
	A->bSpark = true;
	A->Floor = -400;
	for (int32 i = 0; i < 16; ++i)
	{
		FDrop& D = A->All.AddDefaulted_GetRef();
		D.P = FVector::ZeroVector;
		D.V = (Way * FMath::FRandRange(.3f, 1.2f) + FMath::VRand() * .8f) * FMath::FRandRange(120.f, 330.f);
		D.Size = FMath::FRandRange(.18f, .5f);
	}
	A->Draw(true);
}
void AJfSplash::Draw(bool bFirst)
{
	// every drop is a diamond with eight sides. On the floor it is pressed flat and wide. The rim is the same shape, larger and a hair lower
	for (int32 Rim = 0; Rim < 2; ++Rim)
	{
		TArray<FVector> V, N;
		TArray<int32> T;
		for (const FDrop& D : All)
		{
			const int32 B = V.Num();
			const double R = D.Size * (D.bDown ? 2.6 : 1) + (Rim ? .35 : 0), H = D.bDown ? .05 : D.Size * 1.5 + (Rim ? .4 : 0);
			const FVector C = D.P + FVector(0, 0, D.bDown ? (Rim ? .12 : .2) : 0);
			for (const FVector& O :
				 {FVector(0, 0, H), FVector(0, 0, -H), FVector(R, 0, 0), FVector(0, R * .8, 0), FVector(-R, 0, 0), FVector(0, -R * .8, 0)})
			{
				V.Add(C + O);
				N.Add(O.GetSafeNormal());
			}
			for (int32 k = 0; k < 4; ++k)
			{
				const int32 a = B + 2 + k, b = B + 2 + (k + 1) % 4;
				if (Rim && !D.bDown) // inside out, so only the far side shows, like an ink line
					T.Append({B, a, b, B + 1, b, a});
				else
					T.Append({B, b, a, B + 1, a, b});
			}
		}
		if (!bFirst)
		{
			Drops->UpdateMeshSection(Rim, V, N, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
			continue;
		}
		Drops->CreateMeshSection_LinearColor(Rim, V, T, N, {}, {}, {}, {}, {}, {}, false);
		Drops->SetMaterial(Rim, LoadObject<UMaterialInterface>(nullptr, bSpark ? TEXT("/Game/JonF/Weapons/Materials/M_JF_Spark.M_JF_Spark") : Rim ? TEXT("/Game/JonF/Materials/M_JF_Blood_Ink.M_JF_Blood_Ink")
																			: TEXT("/Game/JonF/Materials/M_JF_Blood.M_JF_Blood")));
	}
}
void AJfSplash::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	if (bSpark)
	{
		for (FDrop& D : All) D.Size *= FMath::Exp(-Dt * 5);
		if (Age > .45f)
		{
			Destroy();
			return;
		}
	}
	bool bAir = false;
	for (FDrop& D : All)
	{
		if (D.bDown) continue;
		D.V.Z -= 981 * Dt;
		D.P += D.V * Dt;
		if (D.P.Z <= Floor)
		{
			D.P.Z = Floor;
			D.bDown = true;
		}
		bAir |= !D.bDown;
	}
	Draw(false);
	if (!bAir) SetActorTickEnabled(false); // the stains stay and cost nothing
}

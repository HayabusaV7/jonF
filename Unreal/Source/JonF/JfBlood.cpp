#include "JfBlood.h"
#include "HAL/IConsoleManager.h"
#include "Components/DecalComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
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
	if (S && S->Made < 1) // blood was off at first. Since 0.1.35 it is on until somebody turns it off
	{
		S->bBlood = true;
		S->Made = 1;
	}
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
void AJfSplash::At(AActor* Owner, const FVector& Where, const FVector& Way, float Amount)
{
	const UJfSettings* S = UJfSettings::Get();
	if (!Owner || !S || !S->bBlood) return;
	FActorSpawnParameters Sp;
	Sp.Owner = Owner;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AJfSplash* A = Owner->GetWorld()->SpawnActor<AJfSplash>(AJfSplash::StaticClass(), FTransform(Where), Sp);
	if (!A) return;
	const float Wide = 60 + 40 * FMath::Sqrt(Amount);
	for (int32 i = FMath::Clamp(FMath::RoundToInt(13 * Amount), 5, 44); i > 0; --i)
	{
		FDrop& D = A->All.AddDefaulted_GetRef();
		D.P = FVector::ZeroVector;
		D.V = Way * FMath::FRandRange(.35f, 1.5f) +
			  FVector(FMath::FRandRange(-Wide, Wide), FMath::FRandRange(-Wide, Wide), FMath::FRandRange(-10.f, Wide * 1.35f));
		D.Size = FMath::Pow(FMath::FRand(), 2.2f) * 1.25f + .25f; // many small ones, a few big ones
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
	// every drop is a small body with six sides, drawn out along its way. Where it lands it is pressed flat and wide. The rim is the same shape,
	// larger and a hair lower
	for (int32 Rim = 0; Rim < 2; ++Rim)
	{
		TArray<FVector> V, N;
		TArray<int32> T;
		for (const FDrop& D : All)
		{
			if (D.bDown && !bSpark) // nothing is left of it but its stain. It keeps its place in the list, so the mesh stays the same
			{
				for (int32 i = 0; i < 14; ++i)
				{
					V.Add(D.P);
					N.Add(FVector::UpVector);
				}
				T.AddZeroed(72);
				continue;
			}
			const int32 B = V.Num();
			const FVector Up = D.bDown ? D.N : D.V.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			FVector X, Y;
			Up.FindBestAxisVectors(X, Y);
			const double Fast = D.bDown || bSpark ? 0 : FMath::Min(D.V.Size() / 260, 1.6),
						 R = D.Size * (D.bDown ? 2.1 : 1 - .22 * Fast) + (Rim ? .3 : 0), H = D.bDown ? .05 : D.Size * (1.25 + Fast) + (Rim ? .35 : 0);
			const FVector C = D.P + Up * (D.bDown ? (Rim ? .12 : .2) : 0);
			auto Put = [&](const FVector& O)
			{
				V.Add(C + O);
				N.Add(O.GetSafeNormal());
			};
			Put(Up * H);
			Put(Up * -H * (bSpark ? 1 : 1.5)); // a thin tail behind it
			for (const double Z : {.45, -.4})
				for (int32 k = 0; k < 6; ++k)
					Put(Up * H * Z + (X * FMath::Cos(k * UE_PI / 3) + Y * FMath::Sin(k * UE_PI / 3)) * R * (Z > 0 ? .9 : .8));
			for (int32 k = 0; k < 6; ++k)
			{
				const int32 a = B + 2 + k, b = B + 2 + (k + 1) % 6, c = a + 6, d = b + 6;
				if (Rim && !D.bDown) // inside out, so only the far side shows, like an ink line
					T.Append({B, a, b, a, c, d, a, d, b, B + 1, d, c});
				else
					T.Append({B, b, a, a, d, c, a, b, d, B + 1, c, d});
			}
		}
		if (!bFirst)
		{
			Drops->UpdateMeshSection(Rim, V, N, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
			continue;
		}
		Drops->CreateMeshSection_LinearColor(Rim, V, T, N, {}, {}, {}, {}, {}, {}, false);
		Drops->SetMaterial(Rim, LoadObject<UMaterialInterface>(nullptr, bSpark ? TEXT("/Game/JonF/Weapons/Materials/M_JF_Spark.M_JF_Spark")
																		: Rim  ? TEXT("/Game/JonF/Materials/M_JF_Blood_Ink.M_JF_Blood_Ink")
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
		const FVector Was = D.P;
		D.P += D.V * Dt;
		FHitResult H;
		if (bSpark ? D.P.Z < -400 : Age > 4) D.bDown = true;
		if (!bSpark && AJfGore::Surface(GetWorld(), GetActorLocation() + Was, GetActorLocation() + D.P, H))
		{
			D.P = H.ImpactPoint - GetActorLocation();
			D.N = H.ImpactNormal;
			D.bDown = true;
			if (D.Size > .7f || FMath::FRand() < .55f)
				if (AJfGore* G = AJfGore::Of(this))
					G->Splat(H.ImpactPoint, H.ImpactNormal, D.V,
							 D.Size * (D.Size > 1.f ? FMath::FRandRange(10.f, 18.f) : FMath::FRandRange(4.5f, 9.f)));
		}
		bAir |= !D.bDown;
	}
	Draw(false);
	if (!bAir) Destroy(); // what stays belongs to AJfGore
}

// ------------------------------------------------------------------------------------------------ stains
AJfGore::AJfGore()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}
AJfGore* AJfGore::Of(const UObject* World)
{
	const UJfSettings* S = UJfSettings::Get();
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!S || !S->bBlood || !W) return nullptr;
	for (TActorIterator<AJfGore> It(W); It; ++It) return *It;
	return W->SpawnActor<AJfGore>();
}
void AJfGore::Wipe(const UObject* World)
{
	for (TActorIterator<AJfGore> It(World->GetWorld()); It; ++It) It->Clear();
	for (TActorIterator<AJfSplash> It(World->GetWorld()); It; ++It) It->Destroy();
}
void AJfGore::Clear()
{
	for (const FStain& S : Stains)
		if (S.Mark.IsValid()) S.Mark->DestroyComponent();
	Stains.Reset();
	Wet.Reset();
}
bool AJfGore::Surface(const UWorld* W, const FVector& A, const FVector& B, FHitResult& H)
{
	return W && W->LineTraceSingleByObjectType(H, A, B, FCollisionObjectQueryParams(ECC_WorldStatic),
											   FCollisionQueryParams(SCENE_QUERY_STAT(JfGore), false));
}
void AJfGore::Add(const FVector& At, const FVector& Normal, const FVector& Long, float Size, float Stretch, int32 Kind, float Quick)
{
	static const TCHAR* Path = TEXT("/Game/JonF/Materials/M_JF_Blood_Stain.M_JF_Blood_Stain");
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, Path, nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (!M) return;
	while (Stains.Num() > 260) // the oldest goes first
	{
		if (Stains[0].Mark.IsValid()) Stains[0].Mark->DestroyComponent();
		Stains.RemoveAt(0);
	}
	const FVector U = (Long - Normal * (Long | Normal))
						  .GetSafeNormal(UE_SMALL_NUMBER,
										 FMath::Abs(Normal.Z) > .9 ? FVector::ForwardVector : (Normal ^ FVector::UpVector).GetSafeNormal()),
				  V = Normal ^ U;
	UDecalComponent* D = NewObject<UDecalComponent>(this);
	UMaterialInstanceDynamic* L = UMaterialInstanceDynamic::Create(M, this);
	const float Half = Size * Stretch * (Kind == 1 ? 2.2f : 1.f);
	L->SetVectorParameterValue(TEXT("At"), FLinearColor(At.X, At.Y, At.Z, 0));
	L->SetVectorParameterValue(TEXT("Long"), FLinearColor(U.X / (Size * Stretch), U.Y / (Size * Stretch), U.Z / (Size * Stretch), 0));
	L->SetVectorParameterValue(TEXT("Wide"), FLinearColor(V.X / Size, V.Y / Size, V.Z / Size, 0));
	L->SetScalarParameterValue(TEXT("Seed"), FMath::FRandRange(0.f, 50.f));
	L->SetScalarParameterValue(TEXT("Kind"), Kind);
	L->SetScalarParameterValue(TEXT("Cm"), Size);
	L->SetScalarParameterValue(TEXT("Grow"), .05f);
	D->SetDecalMaterial(L);
	D->DecalSize = FVector(Kind == 2 ? 5 : 7, Half, Half);
	D->SetFadeScreenSize(.002f);
	D->SortOrder = Stains.Num() % 100;
	D->SetWorldLocationAndRotation(At, FRotationMatrix::MakeFromXZ(-Normal, U).Rotator());
	D->RegisterComponent();
	FStain& S = Stains.AddDefaulted_GetRef();
	S.Mark = D;
	S.Look = L;
	S.Quick = Quick;
}
void AJfGore::Splat(const FVector& At, const FVector& Normal, const FVector& Way, float Size)
{
	const double In = FMath::Abs(Way.GetSafeNormal() | Normal); // the flatter it comes in, the longer the stain
	const bool bWall = FMath::Abs(Normal.Z) < .5;
	if (bWall && Size > 9) // heavy enough to run down
		Add(At, Normal, FVector(0, 0, -1), Size, 1, 1, .12f);
	else
		Add(At, Normal, Way, Size, (float)FMath::Clamp(1 / FMath::Max(In, .3), 1., 2.6), 0, .10f);
}
void AJfGore::Cast(const FVector& From, const FVector& Way, float Size)
{
	FHitResult H;
	const FVector D = Way.GetSafeNormal();
	if (!Surface(GetWorld(), From, From + D * 260 - FVector(0, 0, 40), H)) return;
	const float Far = (float)H.Distance / 260;
	Splat(H.ImpactPoint, H.ImpactNormal, D, Size * (1 - .45f * Far));
	for (int32 i = 0; i < 4; ++i) // and some around it
	{
		FHitResult K;
		const FVector O = From + (D + FMath::VRand() * .22).GetSafeNormal() * 280 - FVector(0, 0, 40);
		if (Surface(GetWorld(), From, O, K)) Splat(K.ImpactPoint, K.ImpactNormal, O - From, Size * FMath::FRandRange(.2f, .45f));
	}
}
void AJfGore::Pool(TFunction<FVector()> Where, float Delay, float Size)
{
	Wet.Add({MoveTemp(Where), Delay, Size});
}
void AJfGore::Tick(float Dt)
{
	Super::Tick(Dt);
	for (int32 i = Wet.Num() - 1; i >= 0; --i)
		if ((Wet[i].Delay -= Dt) <= 0)
		{
			FHitResult H;
			const FVector P = Wet[i].Where();
			bool bHit = false;
			for (const FVector2D O :
				 {FVector2D(0, 0), FVector2D(6, 2), FVector2D(-2, 6), FVector2D(-6, -2), FVector2D(2, -6)}) // not into a gap between two boards
				if (FHitResult K;
					!P.IsZero() && Surface(GetWorld(), P + FVector(O, 12), P + FVector(O, -130), K) && (!bHit || K.ImpactPoint.Z > H.ImpactPoint.Z))
				{
					H = K;
					bHit = true;
				}
			UE_LOG(LogTemp, Display, TEXT("JonF pool %.0f cm at %.0f %.0f %.0f, floor %s %.1f"), Wet[i].Size, P.X, P.Y, P.Z,
				   bHit ? TEXT("at") : TEXT("none"), H.ImpactPoint.Z);
			if (bHit && H.ImpactNormal.Z > .7) Add(H.ImpactPoint, H.ImpactNormal, FMath::VRand(), Wet[i].Size, 1, 2, 7);
			Wet.RemoveAt(i);
		}
	for (FStain& S : Stains)
	{
		if (S.bDone || !S.Look.IsValid()) continue;
		S.Age += Dt;
		const float a = FMath::Min(1.f, S.Age / S.Quick);
		S.Look->SetScalarParameterValue(TEXT("Grow"), FMath::Max(.05f, 1 - FMath::Square(1 - a)));
		S.Look->SetScalarParameterValue(TEXT("Run"), 1 - FMath::Exp(-S.Age * .9f));
		S.Look->SetScalarParameterValue(TEXT("Dry"), FMath::Min(1.f, S.Age / 80));
		S.bDone = S.Age > 80; // dry stains cost no time
	}
}

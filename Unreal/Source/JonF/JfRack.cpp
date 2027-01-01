#include "JfRack.h"
#include "JfFighter.h"
#include "JfGarment.h"
#include "JfPlayer.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

AJfRack::AJfRack()
{
	PrimaryActorTick.bCanEverTick = true;
	Frame = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));
	RootComponent = Frame;
}
void AJfRack::BeginPlay()
{
	Super::BeginPlay();
	Hang();
}
void AJfRack::Each(TFunctionRef<void(AJfGarment&)> Do)
{
	TArray<TWeakObjectPtr<AJfGarment>> Open;
	if (IsValid(Cloth)) Open.Add(Cloth.Get());
	for (int32 i = 0; i < Open.Num(); ++i)
	{
		if (!Open[i].IsValid()) continue;
		AJfGarment* G = Open[i].Get();
		Open.Append(G->Scraps);
		Do(*G);
	}
}
void AJfRack::Hang()
{
	Each([](AJfGarment& G) { G.Destroy(); });
	static TSharedPtr<FJfInfo> Kinds[2];
	TSharedPtr<FJfInfo>& Info = Kinds[bLeather];
	if (!Info)
	{
		Info = MakeShared<FJfInfo>();
		FJfPart& P = Info->Parts.AddDefaulted_GetRef();
		P.Name = P.Garment = TEXT("Sheet");
		P.Layer = 0;
		P.bWorn = true;
		FJfLayer& L = Info->Layers.AddDefaulted_GetRef();
		L.Name = bLeather ? TEXT("leather sheet") : TEXT("cloth sheet");
		L.Stuff = bLeather ? EJfStuff::Leather : EJfStuff::Cloth;
		L.Order = 1;
	}
	TArray<uint8> Nailed;
	const TSharedPtr<FJfHang> H = FJfHang::Sheet(*Info, Size.X, Size.Y, 4.2f, {0, .2f, .4f, .6f, .8f, 1}, Nailed);
	const FTransform At(GetActorQuat(), GetActorLocation() + FVector(0, 0, Top));
	FActorSpawnParameters Sp;
	Sp.Owner = this;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Cloth = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), At, Sp);
	if (!Cloth) return;
	Cloth->BuildAlone(Info, H, Look, At, Nailed);
	Cloth->Cloth->SetCastShadow(true);
}
int32 AJfRack::Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach)
{
	int32 N = 0;
	Each([&](AJfGarment& G) { N += FVector::Dist(G.Net.Middle(), Eye) < Reach + 200 ? G.Net.Slice(Eye, RayA, RayB, Reach) : 0; });
	return N;
}
void AJfRack::Tick(float Dt)
{
	Super::Tick(Dt);
	// people and the player push it aside
	TArray<FSphere> Near;
	const FBox Box = FBox::BuildAABB(GetActorLocation() + FVector(0, 0, 100), FVector(190, 190, 150));
	auto Add = [&](const FVector& P, float R)
	{
		if (Box.IsInside(P)) Near.Add(FSphere(P, R));
	};
	if (const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0); P && !P->GetActorLocation().ContainsNaN())
		if (const AJfPlayer* J = Cast<AJfPlayer>(P); J && !J->bFilm)
			for (float Z : {-60.f, -25.f, 10.f, 45.f, 75.f}) Add(P->GetActorLocation() + FVector(0, 0, Z), 27);
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
		if (It->IsWhole())
			for (float Z : {-60.f, -25.f, 10.f, 45.f, 70.f}) Add(It->GetActorLocation() + FVector(0, 0, Z), 22);
	for (TActorIterator<AJfBall> It(GetWorld()); It; ++It) Add(It->GetActorLocation(), 8);
	Each(
		[&](AJfGarment& G)
		{
			bool bMoved = G.Net.Bumps.Num() != Near.Num();
			for (int32 i = 0; i < Near.Num() && !bMoved; ++i) bMoved = FVector::DistSquared(Near[i].Center, G.Net.Bumps[i].Center) > .05;
			G.Net.Bumps = Near;
			if (bMoved && G.Net.bAsleep) G.Net.Wake();
		});
}

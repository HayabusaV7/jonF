#include "JfGarment.h"
#include "JfFighter.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

AJfGarment::AJfGarment()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics; // after the pieces have moved
	Cloth = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Cloth"));
	RootComponent = Cloth;
	Cloth->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Ink"));
	Ink->SetupAttachment(Cloth);
	Ink->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink->SetCastShadow(false);
}
FString AJfGarment::Title() const
{
	return Owner_ && Owner_->Info && Owner_->Info->Layers.IsValidIndex(Hang->Isle.Layer) ? Owner_->Info->Layers[Hang->Isle.Layer].Name
																						 : FString(TEXT("skin"));
}
FTransform AJfGarment::Frame() const
{
	if (!Hang->Isle.bHeld) return Fixed;
	if (IsValid(Piece)) return Piece->GetActorTransform();
	return Owner_ ? Owner_->Body->GetComponentTransform() : Fixed;
}
void AJfGarment::Home(TArray<FVector>& Out, const FTransform& At)
{
	Out.Init(FVector::ZeroVector, Hang->Isle.Net.Num());
	if (!Rides())
	{
		for (int32 i = 0; i < Out.Num(); ++i) Out[i] = At.TransformPosition(FVector(Hang->Isle.Net.Home[i]));
		return;
	}
	for (int32 i = 0; i < Hang->Own.Num(); ++i)
		if (Hang->Own[i] >= 0) Out[Hang->Own[i]] += Now[i] / FMath::Max(1, Hang->Count[Hang->Own[i]]);
}
void AJfGarment::Touching(TArray<FJfTouch>& Out) const
{
	if (!Owner_) return;
	if (IsValid(Piece)) Out.Add({&Piece->CloudNow(), Piece->GetActorTransform()});
	if (Owner_->IsWhole())
		Out.Add({&Owner_->BodyCloud(), Owner_->Body->GetComponentTransform()});
	else if (!Hang->Isle.bHeld)
		for (const TObjectPtr<AJfPiece>& P : Owner_->Pieces)
			if (IsValid(P) && P->Shape->Cloud.Num() &&
				P->CloudNow().Box.ExpandBy(120).IsInside(P->GetActorTransform().InverseTransformPosition(Net.Middle())))
				Out.Add({&P->CloudNow(), P->GetActorTransform()});
}
void AJfGarment::Build(AJfFighter* From, const TSharedPtr<FJfHang>& In, AJfPiece* InPiece, const FTransform& Space, const FVector& Push)
{
	Owner_ = From;
	Hang = In;
	Piece = InPiece;
	bOnPiece = InPiece != nullptr;
	Fixed = Space;
	const FJfIsle& Is = Hang->Isle;
	for (const FJfSection& F : Hang->Faces)
	{
		Cloth->CreateMeshSection_LinearColor(F.Slot, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false);
		if (From->Looks[F.Slot]) Cloth->SetMaterial(F.Slot, From->Looks[F.Slot]);
	}
	if (Hang->Ink.T.Num())
	{
		const FJfSection& F = Hang->Ink;
		Ink->CreateMeshSection_LinearColor(0, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false);
		if (From->InkLook) Ink->SetMaterial(0, From->InkLook);
	}
	if (Rides())
	{
		Follow.Init(From->Body, Hang->Src);
		AddTickPrerequisiteActor(From);
		if (Piece) AddTickPrerequisiteActor(Piece);
	}
	const FTransform At = Frame();
	SetActorTransform(At);
	if (Piece) AttachToActor(Piece, FAttachmentTransformRules::KeepWorldTransform);
	for (const FVector& P : Hang->Pos) Now.Add(At.TransformPosition(P));
	FloorZ = (float)From->GetActorLocation().Z - 85;
	if (Hang->bSoft)
	{
		// home is where it would hang, start is where it is
		TArray<FVector> H, Start = Now;
		if (OnBody())
			for (int32 i = 0; i < Hang->Worn.Num(); ++i) Now[i] = At.TransformPosition(FVector(Hang->Worn[i]));
		Home(H, At);
		TArray<FVector> S0;
		S0.Init(FVector::ZeroVector, H.Num());
		for (int32 i = 0; i < Hang->Own.Num(); ++i)
			if (Hang->Own[i] >= 0) S0[Hang->Own[i]] += Start[i] / FMath::Max(1, Hang->Count[Hang->Own[i]]);
		for (int32 i = 0; i < H.Num(); ++i)
			if (!Hang->Count[i]) S0[i] = H[i];
		const FJfLayer& L = From->Info->Layers[Hang->Isle.Layer];
		Net.Begin(Is, L.Stuff, L.Order, H, S0, Push);
	}
	else
		SetActorTickEnabled(Rides());
}
bool AJfGarment::Rides() const
{
	return OnBody() || (Hang->Isle.bHeld && IsValid(Piece) && Piece->Life.IsValid());
}
void AJfGarment::Freeze()
{
	if (OnBody() || !Rides()) return;
	TArray<FVector3f> P;
	Follow.Now(Owner_->Body, Piece->Life->Mats, P);
	if (P.Num() == Hang->Worn.Num()) Hang->Worn = P;
	TArray<FVector3f>& H = Hang->Isle.Net.Home;
	TArray<FVector3f> S;
	S.Init(FVector3f::ZeroVector, H.Num());
	for (int32 i = 0; i < Hang->Own.Num(); ++i)
		if (Hang->Own[i] >= 0) S[Hang->Own[i]] += P[i] / FMath::Max(1, Hang->Count[Hang->Own[i]]);
	for (int32 i = 0; i < H.Num(); ++i)
		if (Hang->Count[i]) H[i] = S[i];
	if (Hang->bSoft) return;
	const FTransform At = Frame();
	for (int32 i = 0; i < P.Num(); ++i) Now[i] = At.TransformPosition(FVector(P[i]));
	Draw(At, false);
	SetActorTickEnabled(false);
}
void AJfGarment::Draw(const FTransform& At, bool bPlaced)
{
	TArray<FVector> IV, IN_;
	for (const FJfSection& F : Hang->Faces)
	{
		TArray<FVector> V, N;
		V.SetNumUninitialized(F.Point.Num());
		N.SetNumUninitialized(F.Point.Num());
		for (int32 i = 0; i < F.Point.Num(); ++i)
		{
			const int32 p = F.Point[i];
			V[i] = At.InverseTransformPosition(Now[p]);
			const FVector W = At.TransformVectorNoScale(FVector(F.Way[i]));
			N[i] = At.InverseTransformVectorNoScale(bPlaced ? Net.Facing(Hang->Bind[p], W) : W);
		}
		Cloth->UpdateMeshSection(F.Slot, V, N, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
		if (F.Slot >= 6) continue;
		IV.Append(V);
		IN_.Append(N);
	}
	if (IV.Num()) Ink->UpdateMeshSection(0, IV, IN_, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
}
void AJfGarment::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Owner_ || !Now.Num()) return;
	if (bOnPiece && !IsValid(Piece)) // the piece it hung on fell out of the level
	{
		Destroy();
		return;
	}
	const FTransform At = Frame();
	if (!Rides() && Net.bAsleep)
	{
		if (!Piece || (FVector::Dist(Fixed.GetLocation(), At.GetLocation()) < .8 && Fixed.GetRotation().AngularDistance(At.GetRotation()) < .03))
			return; // lies still and costs nothing
		Net.Wake();
	}
	if (Rides())
	{
		TArray<FVector3f> P;
		Follow.Now(Owner_->Body, OnBody() ? Owner_->BoneMats() : Piece->Life->Mats, P);
		if (OnBody()) SetActorTransform(At);
		for (int32 i = 0; i < P.Num(); ++i) Now[i] = At.TransformPosition(FVector(P[i]));
	}
	if (!Hang->bSoft)
	{
		Draw(At, false);
		return;
	}
	if (!Rides())
		for (int32 i = 0; i < Hang->Worn.Num(); ++i) Now[i] = At.TransformPosition(FVector(Hang->Worn[i]));
	TArray<FVector> H;
	Home(H, At);
	TArray<FJfTouch> Touch;
	Touching(Touch);
	FloorWait -= Dt;
	if (FloorWait <= 0)
	{
		FloorWait = .3f;
		FHitResult Hit;
		const FVector C = Net.Middle();
		FCollisionQueryParams How(SCENE_QUERY_STAT(JfClothFloor), false, Owner_);
		How.bFindInitialOverlaps = false; // something she stands in is not a floor
		if (GetWorld()->LineTraceSingleByObjectType(Hit, C + FVector(0, 0, 60), C - FVector(0, 0, 400), FCollisionObjectQueryParams(ECC_WorldStatic), How))
		{
			if (Hit.ImpactPoint.Z > C.Z + 30 && !bLogged)
				UE_LOG(LogTemp, Warning, TEXT("JonF cloth: %s takes %s for a floor, %.0f cm over it"), *Title(), *GetNameSafe(Hit.GetActor()), Hit.ImpactPoint.Z - C.Z);
			FloorZ = (float)Hit.ImpactPoint.Z;
		}
	}
	const bool bSlept = Net.bAsleep;
	Net.Step(Dt, H, Touch, FloorZ);
	Net.Turn();
	Net.PlaceRides(Hang->Isle.Rides);
	TArray<FVector> Way;
	Way.SetNumUninitialized(Now.Num());
	for (int32 i = 0; i < Now.Num(); ++i)
	{
		Way[i] = Net.Facing(Hang->Bind[i], At.TransformVectorNoScale(FVector(Hang->Out[i])));
		Now[i] = Net.Place(Hang->Bind[i], Now[i]);
	}
	Net.KeepOut(Now, Way, Hang->Bind, Touch, FloorZ);
	Draw(At, true);
	if (Net.bAsleep && !bSlept)
	{
		if (Piece) Fixed = At;
		if (!bLogged)
			UE_LOG(LogTemp, Display,
				   TEXT("JonF cloth %s %s: %s, %d points, %d of them free, last step %.2f ms, longest %.2f ms, asleep after %.1f s, stretch %.2f"),
				   *Owner_->Who, *Title(), Hang->Isle.bHeld ? TEXT("held") : TEXT("loose"), Hang->Isle.Net.Num(), Net.Free, Net.Ms, Net.Worst,
				   Net.Age, Net.Stretch());
		bLogged = true;
	}
}
void AJfGarment::Current(const FTransform& Space, FJfMesh& Out)
{
	FJfMesh M = Hang->Isle.Mesh;
	TArray<FVector3f> P;
	if (Rides()) Follow.Now(Owner_->Body, OnBody() ? Owner_->BoneMats() : Piece->Life->Mats, P);
	M.Flat.SetNumUninitialized(M.Num());
	for (int32 v = 0; v < M.Num(); ++v)
	{
		M.Pos[v] = FVector3f(Space.InverseTransformPosition(Now[Hang->PointOf[v]]));
		M.Flat[v] = Rides() ? P[Hang->PointOf[v]] : Hang->Worn[Hang->PointOf[v]];
	}
	Out.Append(M, false);
}

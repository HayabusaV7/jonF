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
	Cloth->SetReceivesDecals(false);
	Cloth->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Ink"));
	Ink->SetupAttachment(Cloth);
	Ink->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink->SetCastShadow(false);
}
FString AJfGarment::Title() const
{
	return Info && Info->Layers.IsValidIndex(Hang->Isle.Layer) ? Info->Layers[Hang->Isle.Layer].Name : FString(TEXT("skin"));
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
	if (Owner_->InOne())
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
	Info = From->Info;
	const FJfIsle& Is = Hang->Isle;
	Dress();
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
	if (!Info || !Now.Num()) return;
	if (bOnPiece && !IsValid(Piece)) // the piece it hung on fell out of the level
	{
		Destroy();
		return;
	}
	if (Loose() && !Net.Nailed.Contains(1)) // it fell off somebody
	{
		if (Net.Held())
			Ground = 0;
		else if (Net.bAsleep || Net.Middle().Z < FloorZ + 14)
			Ground += Dt;
		if (Ground > 0 && JfMelt(Owner_, Cloth, Ink, Ground, Melting))
		{
			Destroy();
			return;
		}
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
		if (GetWorld()->LineTraceSingleByObjectType(Hit, C + FVector(0, 0, 60), C - FVector(0, 0, 400), FCollisionObjectQueryParams(ECC_WorldStatic),
													How))
		{
			if (Hit.ImpactPoint.Z > C.Z + 30 && !bLogged)
				UE_LOG(LogTemp, Warning, TEXT("JonF cloth: %s takes %s for a floor, %.0f cm over it"), *Title(), *GetNameSafe(Hit.GetActor()),
					   Hit.ImpactPoint.Z - C.Z);
			FloorZ = (float)Hit.ImpactPoint.Z;
		}
	}
	const bool bSlept = Net.bAsleep;
	Net.Step(Dt, H, Touch, FloorZ);
	if (Net.Tears) Torn();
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
				   Owner_ ? *Owner_->Who : TEXT("-"), *Title(), Hang->Isle.bHeld ? TEXT("held") : TEXT("loose"), Hang->Isle.Net.Num(), Net.Free,
				   Net.Ms, Net.Worst, Net.Age, Net.Stretch());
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

// ------------------------------------------------------------------------------------------------ cloth nobody wears, and hands
/** Makes the drawn sections, or makes them again after a tear. */
void AJfGarment::Dress()
{
	for (const FJfSection& F : Hang->Faces)
	{
		Cloth->CreateMeshSection_LinearColor(F.Slot, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false);
		UMaterialInterface* L = Owner_ ? (UMaterialInterface*)Owner_->Looks[F.Slot].Get() : Plain.Get();
		if (L) Cloth->SetMaterial(F.Slot, L);
	}
	const FJfSection& F = Hang->Ink;
	if (!Owner_ || !F.V.Num()) return;
	Ink->CreateMeshSection_LinearColor(0, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false);
	if (Owner_->InkLook) Ink->SetMaterial(0, Owner_->InkLook);
}
void AJfGarment::BuildAlone(const TSharedPtr<FJfInfo>& InInfo, const TSharedPtr<FJfHang>& In, UMaterialInterface* Look, const FTransform& Space,
							const TArray<uint8>& Nailed)
{
	Info = InInfo;
	Hang = In;
	Plain = Look;
	Fixed = Space;
	SetActorTransform(Space);
	Dress();
	for (const FVector& P : Hang->Pos) Now.Add(Space.TransformPosition(P));
	FloorZ = (float)Space.GetLocation().Z - 400;
	TArray<FVector> H, Start;
	for (const FVector3f& P : Hang->Isle.Net.Home) H.Add(Space.TransformPosition(FVector(P)));
	Start.Init(FVector::ZeroVector, H.Num());
	for (int32 i = 0; i < Hang->Own.Num(); ++i)
		if (Hang->Own[i] >= 0) Start[Hang->Own[i]] += Now[i] / FMath::Max(1, Hang->Count[Hang->Own[i]]);
	for (int32 i = 0; i < H.Num(); ++i)
		if (!Hang->Count[i]) Start[i] = H[i];
	const FJfLayer& L = Info->Layers[Hang->Isle.Layer];
	Net.Nailed = Nailed;
	Net.Begin(Hang->Isle, L.Stuff, L.Order, H, Start, FVector::ZeroVector);
	SetActorTickEnabled(Hang->bSoft);
}
float AJfGarment::Near(const FVector& From, float Reach, FVector& At) const
{
	if (!Info || !Info->Layers.IsValidIndex(Hang->Isle.Layer) || Info->Layers[Hang->Isle.Layer].Order == 0 || !Hang->Isle.Net.Num() || Melting.Num()) return 1e9f;
	if (!Cloth->Bounds.GetBox().ExpandBy(Reach).IsInside(From)) return 1e9f;
	double Best = Reach * Reach;
	bool bAny = false;
	for (const FVector& P : Now)
		if (const double D = FVector::DistSquared(P, From); D < Best)
		{
			Best = D;
			At = P;
			bAny = true;
		}
	return bAny ? (float)FMath::Sqrt(Best) : 1e9f;
}
bool AJfGarment::Grab(const FVector& At)
{
	if (!Info || !Info->Layers.IsValidIndex(Hang->Isle.Layer) || Info->Layers[Hang->Isle.Layer].Order == 0 || !Hang->Isle.Net.Num()) return false;
	if (!Hang->bSoft) // it was cut but nothing of it hung loose until now
	{
		Hang->bSoft = Hang->Isle.bMoves = true;
		const FTransform F = Frame();
		TArray<FVector> H;
		Home(H, F);
		const FJfLayer& L = Info->Layers[Hang->Isle.Layer];
		Net.Begin(Hang->Isle, L.Stuff, L.Order, H, {}, FVector::ZeroVector);
		SetActorTickEnabled(true);
	}
	if (!Net.Grab(At, 12, 4.2f)) return false;
	InHand = this;
	return true;
}
void AJfGarment::LetGo()
{
	Net.LetGo();
	OnTear = nullptr;
	InHand = nullptr;
}
/** Threads have torn: open the cloth there, and let go of what no longer hangs on anything. */
void AJfGarment::Torn()
{
	const int32 Threads = Net.Tears;
	Net.Tears = 0;
	TArray<int32> Of, NewPoint;
	TArray<bool> Hangs;
	const int32 N = Net.Groups(Of, Hangs);
	const FTransform At = Frame();
	TArray<FVector3f> Here;
	const TArray<int32> Grip = Net.GripPoints();
	const int32 Mine = Grip.Num() ? Of[Grip[0]] : -1;
	TArray<int32> Many;
	Many.SetNumZeroed(N);
	for (int32 o : Of) ++Many[o];
	bool bOff = false;
	TSet<int32> Went;
	const bool bHeld = Hang->Isle.bHeld;
	int32 Biggest = 0;
	for (int32 g = 1; g < N; ++g)
		if (Many[g] > Many[Biggest]) Biggest = g;
	const bool bRipped = Hang->Rip(Net, Of);
	AJfGarment* Got = nullptr;
	for (int32 g = 0; g < N; ++g)
	{
		if (bHeld ? Hangs[g] : g == (Mine >= 0 ? Mine : Biggest)) continue;
		if (!Here.Num())
			for (const FVector& P : Now) Here.Add(FVector3f(At.InverseTransformPosition(P)));
		TSet<int32> Gone;
		const TSharedPtr<FJfHang> Off = Hang->Off(*Info, Net, Of, g, Here, Gone, NewPoint);
		Went.Append(Gone);
		for (int32 i = 0; i < Of.Num(); ++i)
			if (Of[i] == g) Net.Bury(i);
		if (!Off || (Many[g] < 5 && g != Mine)) continue; // a few threads, nobody sees them fall
		FActorSpawnParameters Sp;
		Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Sp.Owner = Owner_;
		AJfGarment* G = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), At, Sp);
		if (!G) continue;
		if (Owner_)
		{
			G->Build(Owner_, Off, nullptr, At, FVector::ZeroVector);
			Owner_->Wear.Add(G);
		}
		else
			G->BuildAlone(Info, Off, Plain, At, {});
		Scraps.Add(G);
		bOff = true;
		if (g != Mine) continue;
		TArray<int32> Held;
		for (int32 i : Grip)
			if (NewPoint[i] >= 0) Held.Add(NewPoint[i]);
		G->Net.TakeOver(Net, Grip, Held);
		G->InHand = G;
		Got = G;
	}
	if (bOff || Went.Num()) // the triangles of what came off are no longer ours
	{
		TArray<bool> Keep;
		for (int32 o : Of) Keep.Add(bHeld ? Hangs[o] : o == (Mine >= 0 ? Mine : Biggest));
		Hang->Only(Keep);
	}
	if (bRipped || bOff) Dress();
	if (OnTear) OnTear(Threads, Got != nullptr);
	if (Got)
	{
		Got->OnTear = OnTear;
		Net.LetGo();
		InHand = Got;
	}
	if (Owner_ && Went.Num() && OnBody()) Owner_->Bare(Went);
}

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
	return Owner_ && Owner_->Info && Owner_->Info->Layers.IsValidIndex(Isle.Layer) ? Owner_->Info->Layers[Isle.Layer].Name : FString(TEXT("skin"));
}
FTransform AJfGarment::Frame() const
{
	if (!Isle.bHeld) return Fixed;
	if (IsValid(Piece)) return Piece->GetActorTransform();
	return Owner_ ? Owner_->Body->GetComponentTransform() : Fixed;
}
void AJfGarment::Home(TArray<FVector>& Out, const FTransform& At)
{
	Out.Init(FVector::ZeroVector, Isle.Net.Num());
	if (!OnBody())
	{
		for (int32 i = 0; i < Out.Num(); ++i) Out[i] = At.TransformPosition(FVector(Isle.Net.Home[i]));
		return;
	}
	for (int32 i = 0; i < Own.Num(); ++i)
		if (Own[i] >= 0) Out[Own[i]] += Now[i] / FMath::Max(1, Count[Own[i]]);
}
void AJfGarment::Touching(TArray<FJfTouch>& Out) const
{
	if (!Owner_) return;
	if (IsValid(Piece)) Out.Add({&Piece->Cloud, Piece->GetActorTransform()});
	if (Owner_->IsWhole())
		Out.Add({&Owner_->BodyCloud(), Owner_->Body->GetComponentTransform()});
	else if (!Isle.bHeld)
		for (const TObjectPtr<AJfPiece>& P : Owner_->Pieces)
			if (IsValid(P) && P->Cloud.Num() && P->Cloud.Box.ExpandBy(120).IsInside(P->GetActorTransform().InverseTransformPosition(Net.Middle())))
				Out.Add({&P->Cloud, P->GetActorTransform()});
}
void AJfGarment::Build(AJfFighter* From, FJfIsle&& In, AJfPiece* InPiece, const FTransform& Space, const FVector& Push)
{
	Owner_ = From;
	Isle = MoveTemp(In);
	Piece = InPiece;
	bOnPiece = InPiece != nullptr;
	Fixed = Space;
	const FJfInfo& Info = *From->Info;
	const FJfMesh& M = Isle.Mesh;
	bSoft = Isle.bMoves && Isle.Net.Num() > 0;
	// each place once
	TMap<int64, int32> Seen;
	TArray<FVector> Pos;
	TArray<FJfMix> Src;
	for (int32 v = 0; v < M.Num(); ++v)
	{
		const int64 K = (int64)M.Weld[v] * 1024 + (M.Rim[v] == JfRimFiller ? 512 : 0) + M.Part[v];
		int32* P = Seen.Find(K);
		if (!P)
		{
			P = &Seen.Add(K, Worn.Num());
			Worn.Add(M.Worn(v));
			Pos.Add(FVector(M.Pos[v]));
			Out_.Add(FVector3f::ZeroVector);
			Bind.Add(Isle.Bind.IsValidIndex(v) ? Isle.Bind[v] : FJfBind());
			Own.Add(Isle.Own.IsValidIndex(v) ? Isle.Own[v] : -1);
			Src.Add(M.Src.IsValidIndex(v) ? M.Src[v] : FJfMix());
		}
		PointOf.Add(*P);
	}
	Count.SetNumZeroed(Isle.Net.Num());
	for (int32 o : Own)
		if (o >= 0) ++Count[o];
	// shading: smooth across every seam, flat on hard parts
	TArray<FVector3f> Flat;
	Flat.Init(FVector3f::ZeroVector, M.Num());
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const int32 a = M.Tri[t * 3], b = M.Tri[t * 3 + 1], c = M.Tri[t * 3 + 2];
		const FVector3f F = (M.Worn(c) - M.Worn(a)) ^ (M.Worn(b) - M.Worn(a));
		for (int32 v : {a, b, c})
		{
			Flat[v] += F;
			Out_[PointOf[v]] += F;
		}
	}
	TArray<FVector2D> I0, I1, I2;
	TArray<int32> IT;
	TArray<FVector> IV, IN_;
	for (int32 S = 0; S < 7; ++S)
	{
		FFace F;
		F.Slot = S;
		TArray<FVector> V, N;
		TArray<int32> T;
		TArray<FVector2D> A, B, C, D;
		TMap<int32, int32> Map;
		for (int32 t = 0; t < M.Slot.Num(); ++t)
			if (M.Slot[t] == S)
				for (int32 k = 0; k < 3; ++k)
				{
					const int32 v = M.Tri[t * 3 + k];
					if (const int32* Q = Map.Find(v))
					{
						T.Add(*Q);
						continue;
					}
					const FVector3f Nm = (Info.Parts[M.Part[v]].bSmooth ? Out_[PointOf[v]] : Flat[v]).GetSafeNormal(1e-12f);
					T.Add(Map.Add(v, V.Add(FVector(M.Pos[v]))));
					N.Add(FVector(Nm));
					F.Point.Add(PointOf[v]);
					F.Normal.Add(Nm);
					A.Add(FVector2D(M.UV0[v]));
					B.Add(FVector2D(M.UV1[v].X + (Isle.bHeld && bSoft ? 4 : 8),
									M.UV1[v].Y)); // read by the materials, see HIDE in import_unreal.py: 4 and up is never hidden, 4 to 8 is also
												  // drawn a little closer
					C.Add(FVector2D(M.UV2[v]));
					D.Add(FVector2D(M.UV3[v]));
				}
		if (!T.Num()) continue;
		Cloth->CreateMeshSection_LinearColor(S, V, T, N, A, B, C, D, {}, {}, false);
		if (From->Looks[S]) Cloth->SetMaterial(S, From->Looks[S]);
		if (S < 6)
		{
			const int32 B0 = IV.Num();
			IV.Append(V);
			IN_.Append(N);
			I0.Append(A);
			I1.Append(B);
			I2.Append(C);
			for (int32 i : T) IT.Add(B0 + i);
		}
		Faces.Add(MoveTemp(F));
	}
	if (IT.Num())
	{
		Ink->CreateMeshSection_LinearColor(0, IV, IT, IN_, I0, I1, I2, {}, {}, {}, false);
		if (From->InkLook) Ink->SetMaterial(0, From->InkLook);
	}
	if (OnBody())
	{
		Follow.Init(From->Body, Src);
		AddTickPrerequisiteActor(From);
	}
	const FTransform At = Frame();
	SetActorTransform(At);
	if (Piece) AttachToActor(Piece, FAttachmentTransformRules::KeepWorldTransform);
	for (const FVector& P : Pos) Now.Add(At.TransformPosition(P));
	FloorZ = (float)From->GetActorLocation().Z - 85;
	if (bSoft)
	{
		// home is where it would hang, start is where it is
		TArray<FVector> H, Start = Now;
		if (OnBody())
			for (int32 i = 0; i < Worn.Num(); ++i) Now[i] = At.TransformPosition(FVector(Worn[i]));
		Home(H, At);
		TArray<FVector> S0;
		S0.Init(FVector::ZeroVector, H.Num());
		for (int32 i = 0; i < Own.Num(); ++i)
			if (Own[i] >= 0) S0[Own[i]] += Start[i] / FMath::Max(1, Count[Own[i]]);
		for (int32 i = 0; i < H.Num(); ++i)
			if (!Count[i]) S0[i] = H[i];
		const FJfLayer& L = Info.Layers[Isle.Layer];
		Net.Begin(Isle, L.Stuff, L.Order, H, S0, Push);
	}
	else
		SetActorTickEnabled(OnBody());
}
void AJfGarment::Draw(const FTransform& At, bool bPlaced)
{
	TArray<FVector> IV, IN_;
	for (const FFace& F : Faces)
	{
		TArray<FVector> V, N;
		V.SetNumUninitialized(F.Point.Num());
		N.SetNumUninitialized(F.Point.Num());
		for (int32 i = 0; i < F.Point.Num(); ++i)
		{
			const int32 p = F.Point[i];
			V[i] = At.InverseTransformPosition(Now[p]);
			const FVector W = At.TransformVectorNoScale(FVector(F.Normal[i]));
			N[i] = At.InverseTransformVectorNoScale(bPlaced ? Net.Facing(Bind[p], W) : W);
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
	if (!OnBody() && Net.bAsleep)
	{
		if (!Piece || (FVector::Dist(Fixed.GetLocation(), At.GetLocation()) < .8 && Fixed.GetRotation().AngularDistance(At.GetRotation()) < .03))
			return; // lies still and costs nothing
		Net.Wake();
	}
	if (OnBody())
	{
		TArray<FVector3f> P;
		Follow.Now(Owner_->Body, Owner_->BoneMats(), P);
		SetActorTransform(At);
		for (int32 i = 0; i < P.Num(); ++i) Now[i] = At.TransformPosition(FVector(P[i]));
	}
	if (!bSoft)
	{
		Draw(At, false);
		return;
	}
	if (!OnBody())
		for (int32 i = 0; i < Worn.Num(); ++i) Now[i] = At.TransformPosition(FVector(Worn[i]));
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
		if (GetWorld()->LineTraceSingleByObjectType(Hit, C + FVector(0, 0, 60), C - FVector(0, 0, 400), FCollisionObjectQueryParams(ECC_WorldStatic)))
			FloorZ = (float)Hit.ImpactPoint.Z;
	}
	const bool bSlept = Net.bAsleep;
	Net.Step(Dt, H, Touch, FloorZ);
	Net.Turn();
	Net.PlaceRides(Isle.Rides);
	TArray<FVector> Way;
	Way.SetNumUninitialized(Now.Num());
	for (int32 i = 0; i < Now.Num(); ++i)
	{
		Way[i] = Net.Facing(Bind[i], At.TransformVectorNoScale(FVector(Out_[i])));
		Now[i] = Net.Place(Bind[i], Now[i]);
	}
	Net.KeepOut(Now, Way, Bind, Touch, FloorZ);
	Draw(At, true);
	if (Net.bAsleep && !bSlept)
	{
		if (Piece) Fixed = At;
		if (!bLogged)
			UE_LOG(LogTemp, Display,
				   TEXT("JonF cloth %s %s: %s, %d points, %d of them free, last step %.2f ms, longest %.2f ms, asleep after %.1f s, stretch %.2f"),
				   *Owner_->Who, *Title(), Isle.bHeld ? TEXT("held") : TEXT("loose"), Isle.Net.Num(), Net.Free, Net.Ms, Net.Worst, Net.Age,
				   Net.Stretch());
		bLogged = true;
	}
}
void AJfGarment::Current(const FTransform& Space, FJfMesh& Out)
{
	FJfMesh M = Isle.Mesh;
	TArray<FVector3f> P;
	if (OnBody()) Follow.Now(Owner_->Body, Owner_->BoneMats(), P);
	M.Flat.SetNumUninitialized(M.Num());
	for (int32 v = 0; v < M.Num(); ++v)
	{
		M.Pos[v] = FVector3f(Space.InverseTransformPosition(Now[PointOf[v]]));
		M.Flat[v] = OnBody() ? P[PointOf[v]] : Worn[PointOf[v]];
	}
	Out.Append(M, false);
}

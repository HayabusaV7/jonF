// What happens to her clothes after a slash (CHR-10). JfLayers says what still holds, JfGarment hangs it up or lets it fall.
#include "JfFighter.h"
#include "JfGarment.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

static constexpr int32 JfMostSoft = 14; // garments that may move at once. More than that, and the ones that fell first go to sleep
static constexpr float JfShown = .15f;	// how loose cloth must be before what is under it is drawn

int32 AJfFighter::FleshPart(int32 Weld) const
{
	const FJfSewn* S = JfCutter::Sewn(Body);
	return S && S->Flesh.IsValidIndex(Weld) ? S->Part[S->Flesh[Weld]] : -1;
}
FVector AJfFighter::PartAt(const FString& Part, const FVector& AtRest)
{
	FJfMesh M;
	int32 W;
	const FJfSewn* S = JfCutter::Sewn(Body);
	if (!S || !JfCutter::ReadPose(Body, *Info, M, W)) return GetActorLocation();
	int32 Best = -1;
	for (int32 i = 0; i < M.Num(); ++i)
		if (Info->Parts[M.Part[i]].Name == Part &&
			(Best < 0 || FVector::DistSquared(FVector(S->Rest[M.Weld[i]]), AtRest) < FVector::DistSquared(FVector(S->Rest[M.Weld[Best]]), AtRest)))
			Best = i;
	return Best < 0 ? GetActorLocation() : Body->GetComponentTransform().TransformPosition(FVector(M.Pos[Best]));
}
const TArray<FMatrix44f>& AJfFighter::BoneMats()
{
	if (MatsAt != GFrameCounter || !PoseMats.Num())
	{
		MatsAt = GFrameCounter;
		Body->GetCurrentRefToLocalMatrices(PoseMats, 0);
	}
	return PoseMats;
}
const FJfCloud& AJfFighter::BodyCloud()
{
	if (!bCloud && Info)
	{
		// her skin, underwear, and the clothes that are still in place
		FJfMesh M;
		int32 W;
		if (JfCutter::ReadPose(Body, *Info, M, W))
		{
			Cloud_.Build(*Info, M, Displaced);
			CloudFollow = FJfFollow();
			CloudFollow.Init(Body, Cloud_.Src);
			bCloud = true;
			CloudAt = 0;
		}
	}
	if (bCloud && CloudAt != GFrameCounter)
	{
		CloudAt = GFrameCounter;
		TArray<FVector3f> P;
		CloudFollow.Now(Body, BoneMats(), P);
		Cloud_.Move(P);
	}
	return Cloud_;
}
bool AJfFighter::Cut(const FJfMesh& M, const TArray<FJfCap>& Caps, const TArray<FJfBone>& Bones, const FTransform& At, const FVector& Eye,
					 const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy, TArray<FJfChunk>& Chunks, TArray<FJfIsle>& Isles,
					 FVector& Normal)
{
	const FJfSewn* S = JfCutter::Sewn(Body);
	FJfWear Cloth;
	if (!S || !JfCutter::Cut(M, Caps, Bones, *Info, Eye, RayA, RayB, Reach, bHeavy, Welds, Chunks, Cloth, Normal)) return false;
	const double T0 = FPlatformTime::Seconds();
	JfLayers::Judge(*Info, *S, Cloth, Bones, Isles);
	UE_LOG(LogTemp, Display, TEXT("JonF timing: judging the clothes %.0f ms"), (FPlatformTime::Seconds() - T0) * 1000);
	Note(Isles);
	return true;
}
void AJfFighter::Note(const TArray<FJfIsle>& Isles)
{
	const FJfSewn* S = JfCutter::Sewn(Body);
	if (!S) return;
	for (const FJfIsle& I : Isles)
	{
		if (I.bWhole()) continue;
		int32 Free = 0;
		for (float a : I.Alive) Free += a > .02f;
		UE_LOG(LogTemp, Display, TEXT("JonF layer %s %s: %s (%s), %d points, %d of them free, %d small parts"), *Who, *Info->Layers[I.Layer].Name,
			   I.bHeld ? TEXT("held") : TEXT("loose"), *I.Why, I.Net.Num(), Free, I.Rides.Num());
		if (!I.bMoves) continue;
		for (int32 v = 0; v < I.Mesh.Num(); ++v)
			if (I.Mesh.Weld[v] < S->Welds && (!I.bHeld || (I.Own[v] >= 0 && I.Alive[I.Own[v]] > JfShown))) Displaced.Add(I.Mesh.Weld[v]);
	}
}
AJfGarment* AJfFighter::AddGarment(FJfIsle& I, AJfPiece* On, const FTransform& At, const FVector& Push)
{
	FActorSpawnParameters Sp;
	Sp.Owner = this;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AJfGarment* G = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), At, Sp);
	if (!G) return nullptr;
	G->Build(this, MoveTemp(I), On, At, Push);
	Wear.Add(G);
	// not too many at once
	TArray<AJfGarment*> Busy;
	for (AJfGarment* W : Wear)
		if (IsValid(W) && !W->Asleep() && W->Net.Age > 2.5f) Busy.Add(W);
	Busy.Sort([](const AJfGarment& a, const AJfGarment& b) { return a.Net.Age > b.Net.Age; });
	for (int32 i = 0; i < Busy.Num() - JfMostSoft; ++i) Busy[i]->Settle();
	return G;
}
/** On: the piece whose clothes go, or null for everything she wears. bFloorToo: also what lies on the floor. */
void AJfFighter::DropWear(AJfPiece* On, bool bFloorToo)
{
	for (AJfGarment* G : TArray<TObjectPtr<AJfGarment>>(Wear))
		if (IsValid(G) && (On ? G->Piece == On : bFloorToo || !G->Loose())) G->Destroy();
	Wear.RemoveAll([](const TObjectPtr<AJfGarment>& G) { return !IsValid(G); });
	if (On) return;
	if (IsValid(Under)) Under->Destroy();
	Under = nullptr;
	bCloud = false;
}
/** Takes the clothes that were cut before out of the fresh pose, and puts in how they hang now. */
void AJfFighter::Undress(FJfMesh& M)
{
	if (!Taken.Contains(true)) return;
	TArray<int32> Tri;
	TArray<uint8> Slot;
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		if (Taken[M.Part[M.Tri[t * 3]]]) continue;
		for (int32 k = 0; k < 3; ++k) Tri.Add(M.Tri[t * 3 + k]);
		Slot.Add(M.Slot[t]);
	}
	M.Tri = MoveTemp(Tri);
	M.Slot = MoveTemp(Slot);
	for (AJfGarment* G : Wear)
		if (IsValid(G) && G->OnBody()) G->Current(Body->GetComponentTransform(), M);
}
/** She is still in one piece: hang up what was cut, and let the rest fall. */
void AJfFighter::Redress(TArray<FJfIsle>& Isles, const FTransform& At, const FVector& Swipe)
{
	TSet<int32> Now;
	for (const FJfIsle& I : Isles)
		if (!I.bWhole()) Now.Add(I.Layer);
	for (AJfGarment* G : TArray<TObjectPtr<AJfGarment>>(Wear))
		if (IsValid(G) && G->OnBody() && Now.Contains(G->Isle.Layer)) G->Destroy();
	Wear.RemoveAll([](const TObjectPtr<AJfGarment>& G) { return !IsValid(G); });
	Taken.SetNum(Info->Parts.Num());
	for (int32 p = 0; p < Taken.Num(); ++p) Taken[p] = Taken[p] || (Info->Parts[p].bWorn && Now.Contains(Info->Parts[p].Layer));
	HideParts();
	bCloud = false;
	for (int32 i = Isles.Num() - 1; i >= 0; --i)
		if (!Now.Contains(Isles[i].Layer)) Isles.RemoveAt(i);
	HangOn(Isles, {}, At, Swipe, FVector::ZeroVector);
	ShowUnder();
}
/** She came apart: clothes that did not move go into the piece they belong to. */
void AJfFighter::Dress(TArray<FJfChunk>& Chunks, TArray<FJfIsle>& Isles)
{
	const FJfSewn* S = JfCutter::Sewn(Body);
	for (int32 i = Isles.Num() - 1; i >= 0; --i)
	{
		FJfIsle& I = Isles[i];
		if (!I.bHeld || I.bMoves || !Chunks.IsValidIndex(I.Host)) continue;
		Chunks[I.Host].Mesh.Append(I.Mesh, true);
		Isles.RemoveAt(i);
	}
	if (S)
		for (FJfChunk& C : Chunks) JfLayers::Uncover(*Info, *S, Displaced, C.Mesh);
}
/** Spawns what hangs and what falls. On: the pieces of her, by chunk. Empty: she is whole. */
void AJfFighter::HangOn(TArray<FJfIsle>& Isles, const TArray<AJfPiece*>& On, const FTransform& At, const FVector& Swipe, const FVector& Vel)
{
	const FVector Along = Swipe.GetSafeNormal();
	for (FJfIsle& I : Isles)
	{
		if (!I.Mesh.Slot.Num()) continue;
		AJfPiece* P = On.IsValidIndex(I.Host) ? On[I.Host] : nullptr;
		if (I.bHeld && (P || bWhole))
		{
			AddGarment(I, P, At, Vel);
			continue;
		}
		// a slight push: along the blade, off her, and a little up
		FVector Mid = FVector::ZeroVector;
		for (const FVector3f& V : I.Mesh.Pos) Mid += FVector(V) / I.Mesh.Num();
		const FVector Away = (At.TransformPosition(Mid) - GetActorLocation()).GetSafeNormal2D(),
					  Push = Vel + Along * 35 + Away * 30 + FVector(0, 0, 15);
		if (!I.bHard)
		{
			I.bHeld = false;
			I.bMoves = true;
			for (float& a : I.Alive) a = 1;
			AddGarment(I, nullptr, At, Push);
			continue;
		}
		if (I.Mesh.Slot.Num() < 4) continue; // plates and small hard parts fall like any other solid thing
		FJfChunk C;
		C.Mesh = MoveTemp(I.Mesh);
		C.Mesh.Flat.Reset();
		FActorSpawnParameters Sp;
		Sp.Owner = this;
		Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AJfPiece* H = GetWorld()->SpawnActor<AJfPiece>(AJfPiece::StaticClass(), At, Sp);
		if (!H) continue;
		H->Build(this, MoveTemp(C), {});
		Pieces.Add(H);
		H->Release(Push, (FVector::UpVector ^ Along) * 60);
	}
}
/** Skin and underwear under clothes that moved are not part of the drawn body, so they get a mesh of their own that follows her. */
void AJfFighter::ShowUnder()
{
	if (IsValid(Under)) Under->Destroy();
	Under = nullptr;
	const FJfSewn* S = JfCutter::Sewn(Body);
	FJfMesh M;
	int32 W;
	if (!S || !Displaced.Num() || !JfCutter::ReadPose(Body, *Info, M, W)) return;
	const TArray<uint8> Was = M.Slot;
	if (!JfLayers::Uncover(*Info, *S, Displaced, M)) return;
	TArray<int32> Tri;
	TArray<uint8> Slot;
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		if (M.Slot[t] == Was[t]) continue;
		for (int32 k = 0; k < 3; ++k) Tri.Add(M.Tri[t * 3 + k]);
		Slot.Add(M.Slot[t]);
	}
	M.Tri = MoveTemp(Tri);
	M.Slot = MoveTemp(Slot);
	FJfIsle I;
	I.Mesh.Append(M, true);
	I.bHeld = true;
	FActorSpawnParameters Sp;
	Sp.Owner = this;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FTransform At = Body->GetComponentTransform();
	Under = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), At, Sp);
	if (Under) Under->Build(this, MoveTemp(I), nullptr, At, FVector::ZeroVector);
}
/** Tells the materials which parts the body itself no longer draws. 22 parts fit in each number. */
void AJfFighter::HideParts()
{
	float Bits[12] = {0};
	for (int32 p = 0; p < FMath::Min(Taken.Num(), 264); ++p)
		if (Taken[p]) Bits[p / 22] += (float)(1 << (p % 22));
	bool bKnown = true;
	auto Tell = [&](UMaterialInstanceDynamic* L)
	{
		if (!L) return;
		const TCHAR* Names[] = {TEXT("HideA"), TEXT("HideB"), TEXT("HideC")};
		for (int32 k = 0; k < 3; ++k)
		{
			FLinearColor Old;
			bKnown &= L->GetVectorParameterValue(FHashedMaterialParameterInfo(Names[k]), Old);
			L->SetVectorParameterValue(Names[k], FLinearColor(Bits[k * 4], Bits[k * 4 + 1], Bits[k * 4 + 2], Bits[k * 4 + 3]));
		}
	};
	for (UMaterialInstanceDynamic* L : Looks) Tell(L);
	Tell(InkLook);
	if (!bKnown)
		UE_LOG(LogTemp, Error,
			   TEXT("JonF: the materials cannot hide parts yet, so cut clothes show twice. Run import_unreal.py with JONF_ONLY=level"));
}
/** Clothes that lie on the floor can be cut again. */
bool AJfFighter::CutLoose(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach, const FVector& Swipe,
						  const TArray<AJfGarment*>& Which)
{
	bool bAny = false;
	for (AJfGarment* G : Which)
	{
		if (!IsValid(G)) continue;
		const FTransform T = G->Space();
		FJfMesh M;
		G->Current(T, M);
		TArray<FJfChunk> Ch;
		TArray<FJfIsle> Isles;
		FVector N;
		if (!Cut(M, {}, {}, T, T.InverseTransformPosition(Eye), T.InverseTransformVectorNoScale(RayA), T.InverseTransformVectorNoScale(RayB), Reach,
				 true, Ch, Isles, N))
			continue;
		Wear.Remove(G);
		G->Destroy();
		for (FJfIsle& I : Isles)
		{
			I.bHeld = false;
			I.Host = -1;
			if (!I.Net.Num()) I.bHard = true;
		}
		HangOn(Isles, {}, T, Swipe * .3, FVector::ZeroVector);
		bAny = true;
	}
	return bAny;
}

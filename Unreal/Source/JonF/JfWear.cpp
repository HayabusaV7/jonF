// What happens to her clothes after a slash (CHR-10). JfLayers says what still holds, JfGarment hangs it up or lets it fall.
#include "JfFighter.h"
#include "Misc/ScopeExit.h"
#include "JfGarment.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

static constexpr float JfLies = 10, JfMelts = 1.4f; // how long things lie on the floor, and how long they take to melt away, in seconds
bool JfMelt(AJfFighter* Who, UProceduralMeshComponent* Skin, UProceduralMeshComponent* Ink, float Age,
			TArray<TObjectPtr<UMaterialInstanceDynamic>>& Own)
{
	if (Age < JfLies) return false;
	if (!Own.Num()) // from now on it has materials of its own that can have holes
	{
		static const TCHAR* Slots[] = {TEXT("Skin"),  TEXT("Face"), TEXT("Cloth"), TEXT("Hair"),
									   TEXT("Metal"), TEXT("Glow"), TEXT("Mask"),  TEXT("Hidden")};
		for (int32 i = 0; Who && i < Skin->GetNumMaterials(); ++i)
			for (int32 k = 0; k < Who->Looks.Num(); ++k)
				if (Who->Looks[k] && Skin->GetMaterial(i) == Who->Looks[k])
					if (UMaterialInterface* F = LoadObject<UMaterialInterface>(
							nullptr, *FString::Printf(TEXT("/Game/JonF/Characters/%s/MI_%s_%s_Fade"), *Who->Who, *Who->Who, Slots[k]), nullptr,
							LOAD_Quiet | LOAD_NoWarn))
					{
						UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(F, Skin);
						M->CopyParameterOverrides(Who->Looks[k]);
						Skin->SetMaterial(i, M);
						Own.Add(M);
					}
		if (Ink && Who && Who->InkMaterial)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Who->InkMaterial, Ink);
			if (Who->InkLook) M->CopyParameterOverrides(Who->InkLook);
			Ink->SetMaterial(0, M);
			Own.Add(M);
		}
		if (!Own.Num()) Own.Add(nullptr); // cloth nobody wore just goes
	}
	const float a = (Age - JfLies) / JfMelts;
	for (UMaterialInstanceDynamic* M : Own)
		if (M) M->SetScalarParameterValue(TEXT("Fade"), FMath::Clamp(a, .01f, 1.f));
	return a >= 1;
}

static constexpr int32 JfMostSoft = 14; // garments that may move at once. More than that, and the ones that fell first go to sleep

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
AJfGarment* AJfFighter::AddGarment(const TSharedPtr<FJfHang>& I, AJfPiece* On, const FTransform& At, const FVector& Push)
{
	FActorSpawnParameters Sp;
	Sp.Owner = this;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AJfGarment* G = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), At, Sp);
	if (!G) return nullptr;
	G->Build(this, I, On, At, Push);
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
/** She is still in one piece: hang up what was cut, and let the rest fall. */
void AJfFighter::Redress(FJfJob& J, const FVector& Swipe)
{
	for (AJfGarment* G : TArray<TObjectPtr<AJfGarment>>(Wear))
		if (IsValid(G) && G->OnBody() && J.Again.Contains(G->Isle().Layer)) G->Destroy();
	Wear.RemoveAll([](const TObjectPtr<AJfGarment>& G) { return !IsValid(G); });
	Taken.SetNum(Info->Parts.Num());
	for (int32 p = 0; p < Taken.Num(); ++p) Taken[p] = Taken[p] || (Info->Parts[p].bWorn && J.Again.Contains(Info->Parts[p].Layer));
	HideParts();
	bCloud = J.Cloud.IsValid();
	if (bCloud)
	{
		Cloud_ = MoveTemp(*J.Cloud);
		CloudFollow = FJfFollow();
		CloudFollow.Init(Body, Cloud_.Src);
		CloudAt = 0;
	}
	HangOn(J.Loose, {}, J.T, Swipe, FVector::ZeroVector);
	// skin and underwear under clothes that moved are not part of the drawn body, so they get a mesh of their own that follows her
	if (IsValid(Under)) Under->Destroy();
	Under = nullptr;
	if (!J.Under) return;
	FActorSpawnParameters Sp;
	Sp.Owner = this;
	Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Under = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), J.T, Sp);
	if (Under) Under->Build(this, J.Under, nullptr, J.T, FVector::ZeroVector);
}
/** Spawns what hangs and what falls. On: the pieces of her, by chunk. Empty: she is whole. */
void AJfFighter::HangOn(const TArray<FJfLoose>& Things, const TArray<AJfPiece*>& On, const FTransform& At, const FVector& Swipe, const FVector& Vel)
{
	const FVector Along = Swipe.GetSafeNormal();
	const double T0 = FPlatformTime::Seconds();
	double Worst = 0, Last = T0;
	int32 Soft = 0, Solid = 0;
	ON_SCOPE_EXIT
	{
		const double Ms = (FPlatformTime::Seconds() - T0) * 1000;
		if (Ms > 8)
			UE_LOG(LogTemp, Display, TEXT("JonF hanging %s: %.0f ms for %d soft and %d solid things, the slowest %.0f ms"), *Who, Ms, Soft, Solid,
				   Worst * 1000);
	};
	for (const FJfLoose& I : Things)
	{
		ON_SCOPE_EXIT
		{
			const double T = FPlatformTime::Seconds();
			Worst = FMath::Max(Worst, T - Last);
			Last = T;
			++(I.Cloth ? Soft : Solid);
		};
		if (I.bHeld)
		{
			AddGarment(I.Cloth, On.IsValidIndex(I.Host) ? On[I.Host] : nullptr, At, Vel);
			continue;
		}
		// a slight push: along the blade, off her, and a little up
		const FVector Away = (At.TransformPosition(I.Middle) - GetActorLocation()).GetSafeNormal2D(),
					  Push = Vel + Along * 35 + Away * 30 + FVector(0, 0, 15);
		if (I.Cloth)
		{
			AddGarment(I.Cloth, nullptr, At, Push);
			continue;
		}
		FActorSpawnParameters Sp;
		Sp.Owner = this;
		Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AJfPiece* H = GetWorld()->SpawnActor<AJfPiece>(AJfPiece::StaticClass(), At, Sp);
		if (!H) continue;
		H->Build(this, I.Hard, {});
		Pieces.Add(H);
		H->Release(Push, (FVector::UpVector ^ Along) * 60);
	}
}
/** Parts that are in the mesh but not in use: the other damage states of what she wears, and her bones. */
TArray<bool> AJfFighter::Asleep() const
{
	TArray<bool> O;
	if (!Info) return O;
	O.SetNumZeroed(Info->Parts.Num());
	for (int32 p = 0; p < O.Num(); ++p) O[p] = Info->Parts[p].bInside;
	for (const auto& D : Info->Damage)
	{
		const int32 Now = FMath::Min(Harmed.IsValidIndex(D.Key) ? (int32)Harmed[D.Key] : 0, D.Value.Num() - 1);
		for (int32 k = 0; k < D.Value.Num(); ++k) O[D.Value[k]] = k != Now;
	}
	return O;
}
void AJfFighter::Harm(int32 Layer, int32 State)
{
	const TArray<int32>* Row = Info ? Info->Damage.Find(Layer) : nullptr;
	if (!Row || !bWhole || !Row->Num() || (Taken.IsValidIndex((*Row)[0]) && Taken[(*Row)[0]])) return;
	Harmed.SetNumZeroed(Info->Layers.Num());
	const uint8 Next = (uint8)FMath::Clamp(State, 0, Row->Num() - 1);
	if (Harmed[Layer] == Next) return;
	Harmed[Layer] = Next;
	bCloud = false;
	Plan.Reset(); // a cut that was worked out before belongs to the old state
	Body->bPauseAnims = false;
	HideParts();
}
void AJfFighter::Batter(const FVector& At, const FVector& Way)
{
	FJfHit H;
	const FVector D = Way.GetSafeNormal();
	if (!Info || !Info->Damage.Num() || !bWhole || !Trace(At - D * 25, D, H)) return;
	const int32 L = Info->Parts.IsValidIndex(H.Part) ? Info->Parts[H.Part].Layer : -1;
	if (L >= 0) Harm(L, (Harmed.IsValidIndex(L) ? Harmed[L] : 0) + 1);
}
void AJfFighter::Xray(bool bOn)
{
	bXray = bOn && Info && Info->Parts.ContainsByPredicate([](const FJfPart& P) { return P.bInside; });
	HideParts();
}
void AJfFighter::HarmAll()
{
	if (!Info) return;
	int32 Most = 0;
	for (uint8 h : Harmed) Most = FMath::Max(Most, (int32)h);
	for (const auto& D : Info->Damage) Harm(D.Key, Most >= 2 ? 0 : Most + 1);
}
/** Tells the materials which parts the body itself no longer draws. 22 parts fit in each number. */
void AJfFighter::HideParts()
{
	float Bits[12] = {0};
	const TArray<bool> Off = Asleep();
	// pressed flat against a wall, underwear could show through whole clothes, and nobody can see it there anyway
	bool bNeat = bWall && bWhole && !Taken.Contains(true);
	for (uint8 h : Harmed) bNeat &= h == 0;
	auto Covered = [&](int32 p) { return bNeat && Info->Layers.IsValidIndex(Info->Parts[p].Layer) && Info->Layers[Info->Parts[p].Layer].Order == 0; };
	for (int32 p = 0; p < FMath::Min(Off.Num(), 264); ++p)
		if (bXray && bWhole ? !Info->Parts[p].bInside : Off[p] || Covered(p) || (Taken.IsValidIndex(p) && Taken[p]))
			Bits[p / 22] += (float)(1 << (p % 22));
	bool bThere = true;
	auto Tell = [&](UMaterialInstanceDynamic* L)
	{
		if (!L) return;
		const TCHAR* Names[] = {TEXT("HideA"), TEXT("HideB"), TEXT("HideC")};
		for (int32 k = 0; k < 3; ++k)
		{
			FLinearColor Old;
			bThere &= L->GetVectorParameterValue(FHashedMaterialParameterInfo(Names[k]), Old);
			L->SetVectorParameterValue(Names[k], FLinearColor(Bits[k * 4], Bits[k * 4 + 1], Bits[k * 4 + 2], Bits[k * 4 + 3]));
		}
	};
	for (UMaterialInstanceDynamic* L : Looks) Tell(L);
	Tell(InkLook);
	if (!bThere)
		UE_LOG(LogTemp, Error,
			   TEXT("JonF: the materials cannot hide parts yet, so cut clothes show twice. Run import_unreal.py with JONF_ONLY=level"));
}

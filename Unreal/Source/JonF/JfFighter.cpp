#include "JfFighter.h"
#include "Async/Async.h"
#include "JfGarment.h"
#include "JfBlood.h"
#include "JfSoft.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "ReferenceSkeleton.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

static const TCHAR* JfSlots[] = {TEXT("Skin"), TEXT("Face"), TEXT("Cloth"), TEXT("Hair"), TEXT("Metal"), TEXT("Glow"), TEXT("Mask"), TEXT("Hidden")};

/** The arm shape keys. Tools/unreal/arm_keys.py makes them, and its key_weights() does the same sums as here. Change both or neither.
 * A way is a direction an arm can go. Turn: 0 is straight out to the side, 90 straight ahead, below 0 is behind her. Raise: 0 hanging, 90 level, 180
 * straight up. */
struct FJfWay
{
	const TCHAR* Name;
	float Turn;
	TArray<float> Raise;
};
static const TArray<FJfWay> JfWays = {{TEXT("Back"), -55, {50, 70, 90, 110, 180}},
									  {TEXT("Side"), 6, {60, 75, 90, 130, 150, 170, 180}},
									  {TEXT("Diagonal"), 45, {50, 70, 90, 130, 150, 170, 180}},
									  {TEXT("Front"), 84, {50, 70, 90, 110, 130, 150, 170, 180}}};
/** On top of those come keys for an arm that is rolled around its own length. */
static const TArray<FJfWay> JfRolls = {{TEXT("Side"), 6, {60, 100, 150}}, {TEXT("Front"), 84, {60, 100, 150}}};
static constexpr float JfRaiseStart = 36, JfRaiseFull = 72; // below the first the arm hangs and nothing changes

/** How much of stop i: 1 right at it, falling in a straight line to 0 at the stops before and after it. */
static float JfShare(const TArray<float>& Stops, int32 i, float X)
{
	X = FMath::Clamp(X, Stops[0], Stops.Last());
	if (X < Stops[i]) return i == 0 ? 0.f : FMath::Max(0.f, (X - Stops[i - 1]) / (Stops[i] - Stops[i - 1]));
	if (X > Stops[i]) return i == Stops.Num() - 1 ? 0.f : FMath::Max(0.f, (Stops[i + 1] - X) / (Stops[i + 1] - Stops[i]));
	return 1.f;
}

AJfFighter::AJfFighter()
{
	PrimaryActorTick.bCanEverTick = true;
	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	RootComponent = Capsule;
	Capsule->InitCapsuleSize(26, 85);
	Capsule->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Capsule->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Body = CreateDefaultSubobject<UJfSoftMesh>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetRelativeLocation(FVector(0, 0, -85));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->bCastDynamicShadow = true;
	Ink = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Ink"));
	Ink->SetupAttachment(Body);
	Ink->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink->SetCastShadow(false);
}

void AJfFighter::BeginPlay()
{
	Super::BeginPlay();
	// a clip that was not set in the level is found by its name
	auto Find = [&](TObjectPtr<UAnimSequence>& Clip, const TCHAR* Name)
	{
		if (!Clip) Clip = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/JonF/Characters/%s/AN_%s_%s"), *Who, *Who, Name));
	};
	Find(Idle, TEXT("Idle"));
	Find(Hop, TEXT("Hop"));
	Find(Stretch, TEXT("Stretch"));
	Info = FJfInfo::Load(Who);
	USkeletalMesh* M = Body->GetSkeletalMeshAsset();
	if (!Info || !M) return;
	Rest = Body->GetRelativeTransform();
	Looks.SetNum(8);
	InkLook = InkMaterial ? UMaterialInstanceDynamic::Create(InkMaterial, this) : nullptr;
	Ink->SetSkeletalMeshAsset(M);
	Ink->SetLeaderPoseComponent(Body);
	const TArray<FSkeletalMaterial>& Mats = M->GetMaterials();
	for (int32 i = 0; i < Mats.Num(); ++i)
	{
		int32 K = 2;
		for (int32 k = 0; k < 8; ++k)
			if (Mats[i].MaterialSlotName.ToString().Contains(JfSlots[k])) K = k;
		Looks[K] = Body->CreateAndSetMaterialInstanceDynamic(i);
		Ink->SetMaterial(i, K >= 6 && Looks[7] && K == 7 ? (UMaterialInterface*)Looks[7] : (UMaterialInterface*)InkLook);
		if (K >= 6)
		{
			Ink->ShowMaterialSection(i, i, false, 0);
		}
		if (K == 7) Body->ShowMaterialSection(i, i, false, 0);
	}
	if (Soft())
		Soft()->Setup(Info->Soft);
	else
		UE_LOG(LogTemp, Error, TEXT("JonF soft: %s was saved with the old kind of body. Build the level again with import_unreal.py"), *Who);
	PlayIdle();
	// look at the arms after they have moved, not before
	AddTickPrerequisiteComponent(Body);
	AddTickPrerequisiteComponent(Ink);
	if (!M->FindMorphTarget(TEXT("Arm_L_Side_090")))
		UE_LOG(LogTemp, Warning, TEXT("JonF: %s has no arm shape keys, import her again with import_unreal.py"), *Who);
	// the slow part of the first cut is done here instead, so no swing makes the game hitch
	FJfMesh Warm;
	JfCutter::ReadPose(Body, *Info, Warm, Welds);
}
void AJfFighter::Tick(float Dt)
{
	Super::Tick(Dt);
	if (ClipLeft > 0)
	{
		ClipLeft -= Dt;
		if (ClipLeft <= 0) PlayIdle();
	}
	if (Soft()) Soft()->MoveLate();
	DriveArms();
	for (int32 i = FMath::CeilToInt(Dt * 120); i > 0; --i)
	{
		const float h = Dt / FMath::CeilToInt(Dt * 120);
		LeanV += (Lean * -110 - LeanV * 9) * h;
		Lean += LeanV * h;
	}
	const FVector L = GetActorTransform().InverseTransformVectorNoScale(FVector(Lean.X, Lean.Y, 0));
	Body->SetRelativeRotation(FQuat(FRotator(FMath::Clamp(-L.X, -9., 9.), 0, FMath::Clamp(L.Y, -9., 9.))) * Rest.GetRotation());
}
UJfSoftMesh* AJfFighter::Soft() const
{
	return Cast<UJfSoftMesh>(Body.Get());
}
void AJfFighter::PlayIdle()
{
	if (!Idle) return;
	Body->PlayAnimation(Idle, true);
	if (Soft()) Soft()->NewClip();
}
void AJfFighter::PlayOnce(UAnimSequence* Clip)
{
	if (!bWhole || !Clip || ClipLeft > 0) return;
	if (Soft()) Soft()->NewClip();
	Body->PlayAnimation(Clip, false);
	ClipLeft = Clip->GetPlayLength();
}
void AJfFighter::DoHop()
{
	PlayOnce(Hop);
}
void AJfFighter::DoStretch()
{
	PlayOnce(Stretch);
}
void AJfFighter::DriveArms()
{
	const USkeletalMesh* M = Body->GetSkeletalMeshAsset();
	if (!bWhole || !M) return;
	const FReferenceSkeleton& Skeleton = M->GetRefSkeleton();
	auto Now = [&](const TCHAR* Bone) { return Body->GetBoneLocation(Bone, EBoneSpaces::ComponentSpace); };
	auto RestOf = [&](const TCHAR* Bone)
	{
		FTransform T;
		for (int32 i = Skeleton.FindBoneIndex(Bone); i != INDEX_NONE; i = Skeleton.GetParentIndex(i)) T = T * Skeleton.GetRefBonePose()[i];
		return T;
	};
	auto AtRest = [&](const TCHAR* Bone) { return RestOf(Bone).GetLocation(); };
	// how far a bone has turned since rest. This way it does not matter which way its own axes point
	auto Turned = [&](const TCHAR* Bone)
	{ return Body->GetBoneQuaternion(Bone, EBoneSpaces::ComponentSpace) * RestOf(Bone).GetRotation().Inverse(); };
	// The chest: X to her left, Z up the spine, Y the third way. Only positions are used, because import may turn the axes of a bone.
	// The collarbone roots are used and not the arm joints, because the joints move when a collarbone lifts.
	struct FChest
	{
		FVector X, Y, Z;
		FChest(const FVector& Spine, const FVector& Neck, const FVector& Left, const FVector& Right)
		{
			Z = (Neck - Spine).GetSafeNormal();
			X = Left - Right;
			X = (X - Z * (X | Z)).GetSafeNormal();
			Y = Z ^ X;
		}
	};
	const FChest Chest(Now(TEXT("Spine2")), Now(TEXT("Neck")), Now(TEXT("LeftShoulder")), Now(TEXT("RightShoulder")));
	const FChest Rested(AtRest(TEXT("Spine2")), AtRest(TEXT("Neck")), AtRest(TEXT("LeftShoulder")), AtRest(TEXT("RightShoulder")));
	const FVector Up = FVector::UpVector, Left = Rested.X.GetSafeNormal2D(), Front = Up ^ Left; // Unreal is left-handed, so this points forward
	for (const bool bLeft : {true, false})
	{
		const TCHAR* Shoulder = bLeft ? TEXT("LeftShoulder") : TEXT("RightShoulder");
		const TCHAR* Arm = bLeft ? TEXT("LeftArm") : TEXT("RightArm");
		const TCHAR* Elbow = bLeft ? TEXT("LeftForeArm") : TEXT("RightForeArm");
		const FVector D = (Now(Elbow) - Now(Arm)).GetSafeNormal();
		// the same direction as seen when the chest is at rest
		const FVector U = Rested.X * (D | Chest.X) + Rested.Y * (D | Chest.Y) + Rested.Z * (D | Chest.Z);
		const float Raise = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(-(U | Up), -1., 1.)));
		float Turn = FMath::RadiansToDegrees(FMath::Atan2(U | Front, (U | Left) * (bLeft ? 1 : -1)));
		if (Turn < -135) Turn = 180; // reaching across the chest counts as front, all the way round
		const float On = FMath::SmoothStep(JfRaiseStart, JfRaiseFull, Raise);
		// roll: what is left of the arm's turn after the shortest swing from hanging to here
		const FQuat Hang = Turned(Shoulder);
		const FQuat Swing = FQuat::FindBetweenNormals(Hang.RotateVector((AtRest(Elbow) - AtRest(Arm)).GetSafeNormal()), D) * Hang;
		const float Roll = (Turned(Arm) * Swing.Inverse()).GetTwistAngle(D) * (bLeft ? -1 : 1);
		TArray<float> Turns, RollTurns;
		for (const FJfWay& W : JfWays) Turns.Add(W.Turn);
		for (const FJfWay& W : JfRolls) RollTurns.Add(W.Turn);
		auto Set = [&](const FString& Key, float Weight)
		{
			const FName Name(*(FString(bLeft ? TEXT("Arm_L_") : TEXT("Arm_R_")) + Key));
			Body->SetMorphTarget(Name, Weight);
			Ink->SetMorphTarget(Name, Weight); // a follower forgets its keys on every update, so it gets them again each time
		};
		float StraightUp = 0; // the last stop is the same pose for every way, so they share one key
		for (int32 w = 0; w < JfWays.Num(); ++w)
		{
			const TArray<float>& Stops = JfWays[w].Raise;
			const float Way = On * JfShare(Turns, w, Turn);
			for (int32 i = 0; i < Stops.Num() - 1; ++i)
				Set(FString::Printf(TEXT("%s_%03d"), JfWays[w].Name, FMath::RoundToInt(Stops[i])), Way * JfShare(Stops, i, Raise));
			StraightUp += Way * JfShare(Stops, Stops.Num() - 1, Raise);
		}
		Set(TEXT("Up_180"), StraightUp);
		for (int32 w = 0; w < JfRolls.Num(); ++w)
			for (int32 i = 0; i < JfRolls[w].Raise.Num(); ++i)
			{
				const float Share = On * JfShare(RollTurns, w, Turn) * JfShare(JfRolls[w].Raise, i, Raise);
				const FString Key = FString::Printf(TEXT("_%s_%03d"), JfRolls[w].Name, FMath::RoundToInt(JfRolls[w].Raise[i]));
				Set(TEXT("RollSin") + Key, Share * FMath::Sin(Roll));
				Set(TEXT("RollCos") + Key, Share * (1 - FMath::Cos(Roll)));
			}
	}
}
void AJfFighter::SetPlain(bool b)
{
	for (UMaterialInstanceDynamic* L : Looks)
		if (L) L->SetScalarParameterValue(TEXT("Plain"), b);
	if (InkLook) InkLook->SetScalarParameterValue(TEXT("Plain"), b);
	for (AJfPiece* P : Pieces)
		if (IsValid(P))
			for (UMaterialInstanceDynamic* L : P->CapLooks)
				if (L) L->SetScalarParameterValue(TEXT("Plain"), b);
}
void AJfFighter::Restore()
{
	Plan.Reset();
	Body->bPauseAnims = false;
	for (AJfPiece* P : Pieces)
		if (IsValid(P)) P->Destroy();
	Pieces.Reset();
	DropWear(nullptr, true);
	bWhole = true;
	Displaced.Reset();
	Taken.Reset();
	HideParts();
	ClipLeft = 0;
	Lean = LeanV = FVector2D::ZeroVector;
	Body->SetVisibility(true, true);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	PlayIdle();
	if (Soft()) Soft()->Calm();
}
void AJfFighter::Ripple(const FVector& At, const FVector& Push, float Radius)
{
	// the soft part moves away as a whole, so the dent on top of it can be that much shallower
	const FVector Moved = bWhole && Soft() ? Soft()->Hit(At, Push, Radius) : FVector::ZeroVector;
	Dent(At, Push - Moved * .45, Radius);
}
void AJfFighter::Dent(const FVector& At, const FVector& Push, float Radius)
{
	const FString K = FString::FromInt(NextHit);
	NextHit = (NextHit + 1) % 3;
	const float T = GetWorld()->GetTimeSeconds();
	for (UMaterialInstanceDynamic* L :
		 {Looks[0].Get(), Looks[1].Get(), Looks[2].Get(), Looks[3].Get(), Looks[4].Get(), Looks[5].Get(), InkLook.Get()})
		if (L)
		{
			L->SetVectorParameterValue(*(TEXT("HitAt") + K), FLinearColor(At.X, At.Y, At.Z, T));
			L->SetVectorParameterValue(*(TEXT("HitPush") + K), FLinearColor(Push.X, Push.Y, Push.Z, Radius));
		}
}
bool AJfFighter::Trace(const FVector& From, const FVector& Dir, FJfHit& Out) const
{
	auto Test = [&](const FJfMesh& M, const FTransform& T)
	{
		const FVector O = T.InverseTransformPosition(From), R = T.InverseTransformVectorNoScale(Dir);
		bool bHit = false;
		for (int32 t = 0; t < M.Slot.Num(); ++t)
		{
			if (M.Slot[t] == 7) continue;
			const int32 a = M.Tri[t * 3], b = M.Tri[t * 3 + 1], c = M.Tri[t * 3 + 2];
			const FVector A(M.Pos[a]), E1 = FVector(M.Pos[b]) - A, E2 = FVector(M.Pos[c]) - A, H = R ^ E2;
			const double Det = E1 | H;
			if (FMath::Abs(Det) < 1e-9) continue;
			const double F = 1 / Det;
			const FVector S = O - A;
			const double u = F * (S | H);
			if (u < 0 || u > 1) continue;
			const FVector Q = S ^ E1;
			const double v = F * (R | Q);
			if (v < 0 || u + v > 1) continue;
			const double d = F * (E2 | Q);
			if (d > 1 && (Out.Distance <= 0 || d < Out.Distance))
			{
				Out.Distance = d;
				Out.At = From + Dir * d;
				FVector N = T.TransformVectorNoScale((E1 ^ E2).GetSafeNormal());
				Out.Normal = (N | Dir) > 0 ? -N : N;
				Out.Soft = FMath::Max3(M.UV1[a].Y, M.UV1[b].Y, M.UV1[c].Y);
				bHit = true;
			}
		}
		return bHit;
	};
	if (bWhole)
	{
		if (!Info) return false;
		FJfMesh M;
		int32 W;
		return JfCutter::ReadPose(Body, *Info, M, W) && Test(M, Body->GetComponentTransform());
	}
	bool b = false;
	for (AJfPiece* P : Pieces)
		if (IsValid(P)) b |= Test(P->Mesh, P->GetActorTransform());
	return b;
}
/** One slash at a whole character, worked out in the background. Everything in here is plain data, so no other thread touches an actor. */
struct FJfPlan
{
	FVector Eye, RayA, RayB, E, A, B, N = FVector::UpVector;
	float Reach = 0;
	bool bHeavy = false, bCut = false;
	FTransform T;
	TSharedPtr<FJfInfo> Info;
	const FJfSewn* Sewn = nullptr;
	int32 Welds = 0;
	FJfMesh M;
	TArray<FJfBone> Bones;
	TArray<FJfChunk> Chunks;
	TArray<FJfIsle> Isles;
	double PoseMs = 0, CutMs = 0, JudgeMs = 0;
	TFuture<void> Done;
	bool Is(const FVector& InEye, const FVector& InA, const FVector& InB, float InReach, bool bInHeavy) const
	{
		return bHeavy == bInHeavy && Reach == InReach && Eye.Equals(InEye) && RayA.Equals(InA) && RayB.Equals(InB);
	}
	void Work()
	{
		const double T0 = FPlatformTime::Seconds();
		FJfWear Cloth;
		bCut = Sewn && JfCutter::Cut(M, {}, Bones, *Info, E, A, B, Reach, bHeavy, Welds, Chunks, Cloth, N);
		const double T1 = FPlatformTime::Seconds();
		if (bCut) JfLayers::Judge(*Info, *Sewn, Cloth, Bones, Isles);
		CutMs = (T1 - T0) * 1000;
		JudgeMs = (FPlatformTime::Seconds() - T1) * 1000;
	}
};
bool AJfFighter::IsReady() const
{
	return !Plan || Plan->Done.IsReady();
}
void AJfFighter::Ready(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy)
{
	Plan.Reset(); // one that is still at work keeps its own data alive and is then forgotten
	Body->bPauseAnims = false;
	if (!Info || !bWhole) return;
	// a quick look first: does the blade come anywhere near her
	const FVector Low = GetActorLocation() - FVector(0, 0, 80), High = GetActorLocation() + FVector(0, 0, 125);
	bool bNear = false;
	for (int32 i = 0; i <= 24 && !bNear; ++i)
	{
		FVector P, Q;
		const FVector Tip = Eye + FMath::Lerp(RayA, RayB, i / 24.f).GetSafeNormal() * Reach;
		FMath::SegmentDistToSegmentSafe(Eye, Tip, Low, High, P, Q);
		bNear = FVector::Dist(P, Q) < 62;
	}
	if (!bNear) return;
	const double T0 = FPlatformTime::Seconds();
	DriveArms(); // so the shape keys belong to the very pose that is cut
	TSharedPtr<FJfPlan> P = MakeShared<FJfPlan>();
	int32 Fresh = 0;
	if (!JfCutter::ReadPose(Body, *Info, P->M, Fresh)) return;
	Welds = FMath::Max(Welds, Fresh);
	FullSize = P->M.Slot.Num();
	Undress(P->M); // clothes that were cut before hang differently now
	const FTransform T = Body->GetComponentTransform();
	TArray<FJfBone> Bones;
	for (auto& K : Info->Bones)
		for (const TCHAR* S : {TEXT(""), TEXT("Left"), TEXT("Right")})
		{
			const FName Bn(*(FString(S) + K.Key));
			const int32 I = Body->GetBoneIndex(Bn);
			if (I == INDEX_NONE) continue;
			TArray<FName> Kids;
			for (int32 c = I + 1; c < Body->GetNumBones(); ++c)
				if (Body->GetParentBone(Body->GetBoneName(c)) == Bn && !Body->GetBoneName(c).ToString().StartsWith(TEXT("Jiggle")))
				{
					Kids.Add(Body->GetBoneName(c));
					if (K.Key != TEXT("Hips")) break;
				}
			for (const FName& C : Kids)
			{
				const FVector P0 = T.InverseTransformPosition(Body->GetBoneLocation(Bn)), P1 = T.InverseTransformPosition(Body->GetBoneLocation(C));
				if (K.Key == TEXT("Spine2") && C != FName(TEXT("Neck")))
				{
					const int32 Nk = Body->GetBoneIndex(TEXT("Neck"));
					if (Nk != INDEX_NONE)
					{
						Bones.Add({P0, T.InverseTransformPosition(Body->GetBoneLocation(TEXT("Neck"))), K.Value, Bn});
						continue;
					}
				}
				Bones.Add({P0, P1, K.Value, Bn});
			}
		}
	P->Eye = Eye;
	P->RayA = RayA;
	P->RayB = RayB;
	P->E = T.InverseTransformPosition(Eye);
	P->A = T.InverseTransformVectorNoScale(RayA);
	P->B = T.InverseTransformVectorNoScale(RayB);
	P->Reach = Reach;
	P->bHeavy = bHeavy;
	P->T = T;
	P->Info = Info;
	P->Sewn = JfCutter::Sewn(Body);
	P->Welds = Welds;
	P->Bones = MoveTemp(Bones);
	P->PoseMs = (FPlatformTime::Seconds() - T0) * 1000;
	Body->bPauseAnims = ClipLeft > 0; // a hop holds still for a blink, or she would jump back to where the cut was worked out
	Plan = P;
	P->Done = Async(EAsyncExecution::ThreadPool, [P] { P->Work(); });
}
bool AJfFighter::Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, const FVector& Swipe, float Reach, bool bHeavy)
{
	if (!Info) return false;
	const double T0 = FPlatformTime::Seconds();
	bool bAny = false;
	FVector N;
	TArray<AJfGarment*> OnFloor;
	for (AJfGarment* G : Wear)
		if (IsValid(G) && G->Loose()) OnFloor.Add(G);
	auto Local = [&](const FTransform& T, FVector& E, FVector& A, FVector& B)
	{
		E = T.InverseTransformPosition(Eye);
		A = T.InverseTransformVectorNoScale(RayA);
		B = T.InverseTransformVectorNoScale(RayB);
	};
	if (bWhole)
	{
		if (!Plan || !Plan->Is(Eye, RayA, RayB, Reach, bHeavy)) Ready(Eye, RayA, RayB, Reach, bHeavy);
		const TSharedPtr<FJfPlan> Now = MoveTemp(Plan);
		Plan.Reset();
		Body->bPauseAnims = false;
		if (!Now) return CutLoose(Eye, RayA, RayB, Reach, Swipe, OnFloor);
		Now->Done.Wait();
		const double T1 = FPlatformTime::Seconds();
		const FTransform T = Now->T;
		const FVector E = Now->E;
		const TArray<FJfBone>& Bones = Now->Bones;
		TArray<FJfChunk>& Ch = Now->Chunks;
		TArray<FJfIsle>& Isles = Now->Isles;
		const bool bCut = Now->bCut;
		N = Now->N;
		Welds = FMath::Max(Welds, Now->Welds);
		if (bCut) Note(Isles);
		UE_LOG(LogTemp, Display, TEXT("JonF timing: pose %.0f ms, in the background: cut %.0f ms, clothes %.0f ms. Waited %.0f ms"), Now->PoseMs,
			   Now->CutMs, Now->JudgeMs, (T1 - T0) * 1000);
		if (!bCut || Ch.Num() < 2) // she stays in one piece. Her clothes may not
		{
			if (bCut) Redress(Isles, T, Swipe);
			FJfHit H;
			if (Trace(Eye, (RayA + RayB).GetSafeNormal(), H) && H.Distance < Reach) Ripple(H.At, Swipe.GetSafeNormal() * (.5f + 2 * H.Soft), 9);
			const bool bLoose = CutLoose(Eye, RayA, RayB, Reach, Swipe, OnFloor);
			UE_LOG(LogTemp, Display, TEXT("JonF cut %s, %s: clothes %s, %.0f ms"), *Who, bHeavy ? TEXT("heavy") : TEXT("light"),
				   bCut ? TEXT("yes") : TEXT("no"), (FPlatformTime::Seconds() - T0) * 1000);
			return bCut || bLoose;
		}
		bWhole = false;
		Body->SetVisibility(false, true);
		Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		DropWear(nullptr);
		Dress(Ch, Isles);
		TArray<AJfPiece*> Made;
		const double T2 = FPlatformTime::Seconds();
		SpawnPieces(Ch, T, Bones, N, Swipe, true, FVector::ZeroVector, &Made);
		const double T3 = FPlatformTime::Seconds();
		HangOn(Isles, Made, T, Swipe, FVector::ZeroVector);
		UE_LOG(LogTemp, Display, TEXT("JonF timing: pieces %.0f ms, clothes %.0f ms"), (T3 - T2) * 1000, (FPlatformTime::Seconds() - T3) * 1000);
		// Pieces have no bones, so their soft parts wobble in the material only: the two nearest to the cut, for about half a second
		if (Soft() && Pieces.Num())
		{
			TArray<FVector> Mid;
			TArray<float> Size;
			Soft()->Middles(Mid, Size);
			const FVector Flat = T.TransformVectorNoScale(N).GetSafeNormal(), From = T.TransformPosition(E);
			auto Off = [&](int32 i) { return FMath::Abs((Mid[i] - From) | Flat); }; // how far a part is from the plane of the cut
			TArray<int32> Order;
			for (int32 i = 0; i < Mid.Num(); ++i)
				if (Off(i) < 40) Order.Add(i);
			Order.Sort([&](int32 a, int32 b) { return Off(a) < Off(b); });
			for (int32 i = 0; i < FMath::Min(2, Order.Num()); ++i)
				Dent(Mid[Order[i]], Swipe.GetSafeNormal() * FMath::Lerp(2.2, .8, Off(Order[i]) / 40), Size[Order[i]]);
		}
		bAny = true;
	}
	else
		for (AJfPiece* P : TArray<TObjectPtr<AJfPiece>>(Pieces))
		{
			if (!IsValid(P)) continue;
			const FTransform T = P->GetActorTransform();
			FVector E, A, B;
			Local(T, E, A, B);
			TArray<FJfChunk> Ch;
			TArray<FJfIsle> Isles;
			FJfMesh M;
			M.Append(P->Mesh, false);
			for (AJfGarment* G : Wear)
				if (IsValid(G) && G->Piece == P) G->Current(T, M);
			if (!Cut(M, P->Caps, P->Bones, T, E, A, B, Reach, bHeavy, Ch, Isles, N)) continue;
			const bool bStood = P->bStanding || P->Wait > 0;
			const FVector V = P->Skin->IsSimulatingPhysics() ? P->Skin->GetPhysicsLinearVelocity() : FVector::ZeroVector;
			const TArray<FJfBone> Bn = P->Bones;
			Pieces.Remove(P);
			DropWear(P);
			Dress(Ch, Isles);
			TArray<AJfPiece*> Made;
			SpawnPieces(Ch, T, Bn, N, Swipe, bStood, V, &Made);
			HangOn(Isles, Made, T, Swipe, V);
			P->Destroy();
			bAny = true;
		}
	bAny |= CutLoose(Eye, RayA, RayB, Reach, Swipe, OnFloor);
	if (bAny) UE_LOG(LogTemp, Display, TEXT("JonF cut %s: %d pieces, %.0f ms"), *Who, Pieces.Num(), (FPlatformTime::Seconds() - T0) * 1000);
	return bAny;
}
void AJfFighter::SpawnPieces(TArray<FJfChunk>& Chunks, const FTransform& At, const TArray<FJfBone>& Bones, const FVector& Normal,
							 const FVector& Swipe, bool bStood, const FVector& Vel, TArray<AJfPiece*>* Made)
{
	const FVector N = At.TransformVectorNoScale(Normal);
	FVector Mid = FVector::ZeroVector;
	TArray<AJfPiece*> New;
	for (FJfChunk& C : Chunks)
	{
		const bool bFront = C.bFront;
		const float Share = (float)C.Mesh.Slot.Num() / FullSize;
		FActorSpawnParameters Sp;
		Sp.Owner = this;
		Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AJfPiece* P = GetWorld()->SpawnActor<AJfPiece>(AJfPiece::StaticClass(), At, Sp);
		if (Made) Made->Add(P);
		if (!P) continue;
		P->Build(this, MoveTemp(C), Bones);
		Pieces.Add(P);
		New.Add(P);
		const FVector Away = bFront ? N : -N,
					  Flat = (FMath::Abs(N.Z) > .45 ? FVector(Swipe.X, Swipe.Y, 0) : FVector(Away.X, Away.Y, 0) + FVector(Swipe.X, Swipe.Y, 0) * .15)
								 .GetSafeNormal();
		const bool bFeet = P->bFeet && P->Low < GetActorLocation().Z - 85 + 5;
		const bool bBoth = P->bFoot[0] && P->bFoot[1];
		P->bStanding = bStood && bFeet && bBoth && Share > .55f;
		if (P->bStanding) continue;
		if (Chunks.Num() == 1) // only clothes came off this piece, so it goes on as it was
		{
			P->Release(Vel, FVector::ZeroVector);
			continue;
		}
		if (bStood && bFeet && !bBoth && Share > .3f && Away.Z > .2) // lost a leg: she tips over to the side with no foot under it
		{
			P->Wait = .30f;
			const FVector D = P->GetActorTransform().TransformVectorNoScale(P->Middle - P->FootMiddle);
			P->Tip = FVector(D.X, D.Y, 0).GetSafeNormal(UE_SMALL_NUMBER, Flat);
			continue;
		}
		if (bStood && bFeet && Away.Z < -.2)
		{
			P->Wait = .75f;
			P->Tip = -Flat;
			continue;
		}
		const bool bUp = Away.Z > .25;
		P->Release(Vel +
					   Flat * (bUp			 ? (Share > .2f ? 120 : 80)
							   : Share > .2f ? 50
											 : 70) +
					   FVector(0, 0,
							   Share < .1f ? 70
							   : bUp	   ? 25
										   : 0),
				   (FVector::UpVector ^ Flat) * (bUp ? 45 : 75));
	}
	if (New.Num())
	{
		for (AJfPiece* P : New)
			if (P->Caps.Num())
			{
				const FJfCap& C = P->Caps.Last();
				for (const FVector& V : C.Pos) Mid += V / C.Pos.Num();
				Mid = P->GetActorTransform().TransformPosition(Mid);
				break;
			}
		Ripple(Mid, N * 1.6, 16);
		if (!Mid.IsZero()) AJfSplash::At(this, Mid, Swipe.GetSafeNormal() * 90 + FVector(0, 0, 60));
	}
	Pieces.RemoveAll([](const TObjectPtr<AJfPiece>& P) { return !IsValid(P); }); // some may have fallen out of the level
	while (Pieces.Num() > 200)													 // what lies still costs nothing. Only the smallest crumbs ever go
	{
		int32 B = 0;
		for (int32 i = 1; i < Pieces.Num(); ++i)
			if (Pieces[i]->Mesh.Slot.Num() < Pieces[B]->Mesh.Slot.Num()) B = i;
		Pieces[B]->Destroy();
		Pieces.RemoveAt(B);
	}
}

// ------------------------------------------------------------------------------------------------ pieces
AJfPiece::AJfPiece()
{
	PrimaryActorTick.bCanEverTick = true;
	Skin = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Skin"));
	RootComponent = Skin;
	Skin->bUseComplexAsSimpleCollision = false;
	Skin->bUseAsyncCooking = false;
	Skin->SetCollisionProfileName(TEXT("PhysicsActor"));
	Skin->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Skin->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Ink = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Ink"));
	Ink->SetupAttachment(Skin);
	Ink->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink->SetCastShadow(false);
}
static TArray<FVector> JfSpread(const TArray<FVector>& P, int32 Want) // a few points that cover the whole shape
{
	TArray<FVector> O;
	if (!P.Num()) return O;
	TArray<double> D;
	D.Init(1e18, P.Num());
	int32 K = 0;
	for (int32 i = 0; i < P.Num(); ++i)
		if (P[i].Z < P[K].Z) K = i;
	for (int32 n = 0; n < Want; ++n)
	{
		O.Add(P[K]);
		double B = 0;
		int32 Bi = 0;
		for (int32 i = 0; i < P.Num(); ++i)
		{
			D[i] = FMath::Min(D[i], FVector::DistSquared(P[i], P[K]));
			if (D[i] > B)
			{
				B = D[i];
				Bi = i;
			}
		}
		if (B < .16) break;
		K = Bi;
	}
	return O;
}
void AJfPiece::Build(AJfFighter* From, FJfChunk&& Chunk, const TArray<FJfBone>& InBones)
{
	Owner_ = From;
	Mesh = MoveTemp(Chunk.Mesh);
	Caps = MoveTemp(Chunk.Caps);
	Bones = InBones;
	const FJfInfo& Info = *From->Info;
	const int32 NV = Mesh.Num(), NT = Mesh.Slot.Num();
	// shading: smooth across every seam, flat on hard parts
	TMap<int32, FVector> Acc;
	Acc.Reserve(NV);
	TArray<FVector> Face;
	Face.SetNumUninitialized(NT);
	for (int32 t = 0; t < NT; ++t)
	{
		const FVector A(Mesh.Pos[Mesh.Tri[t * 3]]), B(Mesh.Pos[Mesh.Tri[t * 3 + 1]]), C(Mesh.Pos[Mesh.Tri[t * 3 + 2]]);
		Face[t] = (C - A) ^ (B - A);
		for (int32 k = 0; k < 3; ++k) Acc.FindOrAdd(Mesh.Weld[Mesh.Tri[t * 3 + k]], FVector::ZeroVector) += Face[t];
	}
	TArray<FVector> IV, IN_;
	TArray<int32> IT;
	TArray<FVector2D> I0, I1, I2;
	for (int32 S = 0; S < 7; ++S)
	{
		TArray<FVector> V, N;
		TArray<int32> T;
		TArray<FVector2D> A, B, C, D;
		TMap<int32, int32> Map;
		for (int32 t = 0; t < NT; ++t)
		{
			if (Mesh.Slot[t] != S) continue;
			const bool bSm = Info.Parts[Mesh.Part[Mesh.Tri[t * 3]]].bSmooth;
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 i = Mesh.Tri[t * 3 + k];
				int32* Q = bSm ? Map.Find(i) : nullptr;
				if (Q)
				{
					T.Add(*Q);
					continue;
				}
				const int32 n = V.Add(FVector(Mesh.Pos[i]));
				N.Add((bSm ? Acc[Mesh.Weld[i]] : Face[t]).GetSafeNormal());
				A.Add(FVector2D(Mesh.UV0[i]));
				B.Add(FVector2D(Mesh.UV1[i].X + 4, Mesh.UV1[i].Y)); // + 4: the material never hides this one, see HideParts
				C.Add(FVector2D(Mesh.UV2[i]));
				D.Add(FVector2D(Mesh.UV3[i]));
				T.Add(n);
				if (bSm) Map.Add(i, n);
			}
		}
		if (!T.Num()) continue;
		Skin->CreateMeshSection_LinearColor(S, V, T, N, A, B, C, D, {}, {}, false);
		if (From->Looks[S]) Skin->SetMaterial(S, From->Looks[S]);
		if (S == 6) continue;
		const int32 B0 = IV.Num();
		IV.Append(V);
		IN_.Append(N);
		I0.Append(A);
		I1.Append(B);
		I2.Append(C);
		for (int32 i : T) IT.Add(B0 + i);
	}
	if (IT.Num())
	{
		Ink->CreateMeshSection_LinearColor(0, IV, IT, IN_, I0, I1, I2, {}, {}, {}, false);
		if (From->InkLook) Ink->SetMaterial(0, From->InkLook);
	}
	int32 Sec = 8;
	for (FJfCap& C : Caps)
	{
		C.Bake();
		TArray<int32> T;
		TArray<FVector> N;
		for (int32 i = 0; i < C.Pos.Num(); ++i)
		{
			T.Add(i);
			N.Add(C.Normal);
		}
		Skin->CreateMeshSection_LinearColor(Sec, C.Pos, T, N, C.UV, TArray<FLinearColor>(), {}, false);
		CapArt.Add(C.Texture);
		if (From->CutMaterial)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(From->CutMaterial, this);
			M->SetTextureParameterValue(TEXT("Art"), C.Texture);
			if (From->Looks[0])
			{
				float Pl = 0;
				From->Looks[0]->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Plain")), Pl);
				M->SetScalarParameterValue(TEXT("Plain"), Pl);
			}
			CapLooks.Add(M);
			Skin->SetMaterial(Sec, M);
		}
		++Sec;
	}
	// collision: a few simple hulls, one per body part, so arms and legs keep their shape when it lands and boots, hair and tail do not sink in
	struct FHullOf
	{
		const TCHAR* Start; // labels that start with this
		int32 Group;
		int32 Pieces; // long bendy things need more than one hull
	};
	static const FHullOf HullOf[] = {
		{TEXT("Torso"), 0, 1},		 {TEXT("Neck"), 1, 1},		  {TEXT("Head"), 2, 1},		   {TEXT("Hair_Pony"), 20, 3},
		{TEXT("Hair_"), 2, 1},		 {TEXT("Horn"), 2, 1},		  {TEXT("Ear_L"), 21, 1},	   {TEXT("Ear_R"), 22, 1},
		{TEXT("Arm_Upper_L"), 3, 1}, {TEXT("Arm_Upper_R"), 4, 1}, {TEXT("Arm_Fore_L"), 5, 1},  {TEXT("Arm_Fore_R"), 6, 1},
		{TEXT("Hand_L"), 7, 1},		 {TEXT("Hand_R"), 8, 1},	  {TEXT("Leg_Thigh_L"), 9, 1}, {TEXT("Leg_Thigh_R"), 10, 1},
		{TEXT("Leg_Shin_L"), 11, 1}, {TEXT("Leg_Shin_R"), 12, 1}, {TEXT("Boot_L"), 11, 1},	   {TEXT("Boot_R"), 12, 1},
		{TEXT("Tail"), 23, 5},		 {TEXT("Pauldron"), 24, 1},	  {TEXT("Hammer"), 25, 1}};
	TArray<const FHullOf*> PartHull;
	for (const FJfPart& Q : Info.Parts)
	{
		const FHullOf* Found = nullptr;
		if (!Q.bBody)
			for (const FHullOf& H : HullOf)
				if (!Found && Q.Name.StartsWith(H.Start)) Found = &H;
		PartHull.Add(Found);
	}
	int32 Soles = 0;
	TMap<int32, TArray<FVector>> Hull;
	TMap<int32, int32> Split;
	TArray<FVector> All;
	FBox Bx(ForceInit);
	for (int32 i = 0; i < NV; ++i)
	{
		const FVector P(Mesh.Pos[i]);
		Bx += P;
		Middle += P / NV;
		const FString& Nm = Info.Parts[Mesh.Part[i]].Name;
		const int32 Fw = Info.Parts[Mesh.Part[i]].bWorn && !PartHull[Mesh.Part[i]] && Mesh.Org.IsValidIndex(i) ? From->FleshPart(Mesh.Org[i]) : -1;
		if (const FHullOf* H = PartHull[Fw >= 0 ? Fw : Mesh.Part[i]])
		{
			Hull.FindOrAdd(H->Group).Add(P);
			Split.Add(H->Group, H->Pieces);
		}
		if (NV < 1500 || i % 6 == 0) All.Add(P);
		for (int32 k = 0; k < 2; ++k)
			if (Nm.StartsWith(k ? TEXT("Boot_R_Sole") : TEXT("Boot_L_Sole")))
			{
				bFoot[k] = true;
				FootMiddle += P;
				++Soles;
			}
		if (!bFeet && (Nm.StartsWith(TEXT("Boot")) || Nm.StartsWith(TEXT("Leg_Shin")))) bFeet = true;
	}
	TArray<TArray<FVector>> Hulls;
	for (auto& H : Hull)
		if (H.Value.Num() > 12)
		{
			TArray<FVector> Q;
			for (int32 i = 0; i < H.Value.Num(); i += FMath::Max(1, H.Value.Num() / 1200)) Q.Add(H.Value[i]);
			const TArray<FVector> Mid = JfSpread(Q, Split[H.Key]);
			TArray<TArray<FVector>> Near;
			Near.SetNum(Mid.Num());
			for (const FVector& P : Q)
			{
				int32 B = 0;
				for (int32 k = 1; k < Mid.Num(); ++k)
					if (FVector::DistSquared(P, Mid[k]) < FVector::DistSquared(P, Mid[B])) B = k;
				Near[B].Add(P);
			}
			for (const TArray<FVector>& P : Near)
				if (P.Num() > 7) Hulls.Add(JfSpread(P, 40));
		}
	if (!Hulls.Num())
	{
		TArray<FVector> Q = JfSpread(All, 32);
		if (Q.Num() < 5 || Bx.GetExtent().GetMin() < .4)
		{
			const FVector E = Bx.GetExtent().ComponentMax(FVector(.5)), C = Bx.GetCenter();
			Q.Reset();
			for (int32 k = 0; k < 8; ++k) Q.Add(C + E * FVector(k & 1 ? 1 : -1, k & 2 ? 1 : -1, k & 4 ? 1 : -1));
		}
		Hulls.Add(Q);
	}
	Skin->SetCollisionConvexMeshes(Hulls);
	if (Soles) FootMiddle /= Soles;
	Low = 1e9;
	Cloud.Build(Info, Mesh, From->Displaced);
	const FTransform T = GetActorTransform();
	for (const FVector& P : JfSpread(All, 40)) Low = FMath::Min(Low, (float)T.TransformPosition(P).Z);
}
void AJfPiece::Release(const FVector& V, const FVector& W)
{
	Wait = 0;
	bStanding = false;
	Skin->SetSimulatePhysics(true);
	if (FBodyInstance* B = Skin->GetBodyInstance())
	{
		B->SetMaxDepenetrationVelocity(90);
		B->SetInstanceNotifyRBCollision(false);
	}
	const FVector S =
		FBox(TArray<FVector>(JfSpread(TArray<FVector>{FVector(Skin->Bounds.GetBox().Min), FVector(Skin->Bounds.GetBox().Max)}, 2))).GetSize();
	Skin->SetMassOverrideInKg(NAME_None, FMath::Clamp(S.X * S.Y * S.Z / 2600., .15, 60.), true);
	Skin->SetLinearDamping(.05f);
	Skin->SetAngularDamping(.5f);
	Skin->SetPhysicsLinearVelocity(V);
	Skin->SetPhysicsAngularVelocityInDegrees(W);
}
void AJfPiece::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Wait > 0)
	{
		Wait -= Dt;
		if (Wait <= 0) Release(FVector::ZeroVector, (FVector::UpVector ^ Tip) * 38);
	}
	if (GetActorLocation().Z < -3000) Destroy();
}

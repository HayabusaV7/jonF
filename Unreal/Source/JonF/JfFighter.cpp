#include "JfFighter.h"
#include "Async/Async.h"
#include "JfGarment.h"
#include "JfBlood.h"
#include "JfSoft.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/WorldSettings.h"
#include "Sound/SoundWave.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "EngineUtils.h"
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
	VoiceOut = CreateDefaultSubobject<UAudioComponent>(TEXT("Voice"));
	VoiceOut->SetupAttachment(Body, TEXT("Head"));
	VoiceOut->bAutoActivate = false;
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
	if (static const bool bClean = FParse::Param(FCommandLine::Get(), TEXT("JfClean"));
		bClean) // tests and films use the covered meshes of import_clean.py
	{
		if (USkeletalMesh* Own = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/JonF/Clean/%s/SK_%s"), *Who, *Who), nullptr,
														   LOAD_Quiet | LOAD_NoWarn))
			Body->SetSkeletalMeshAsset(Own);
		else
			UE_LOG(LogTemp, Warning, TEXT("JonF: no covered mesh of %s, see Tools/unreal/import_clean.py"), *Who);
	}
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
	BeginFace();
	PlayIdle();
	// look at the arms after they have moved, not before
	AddTickPrerequisiteComponent(Body);
	AddTickPrerequisiteComponent(Ink);
	if (!M->FindMorphTarget(TEXT("Arm_L_Side_090")))
		UE_LOG(LogTemp, Warning, TEXT("JonF: %s has no arm shape keys, import her again with import_unreal.py"), *Who);
	// the slow part of the first cut is done here instead, so no swing makes the game hitch
	FJfMesh Warm;
	JfCutter::ReadPose(Body, *Info, Warm, Welds);
	HideParts();
	for (const TCHAR* K : {TEXT("Knees"), TEXT("Back"), TEXT("Side"), TEXT("Slump")})
		if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/JonF/Characters/%s/AN_%s_Die_%s"), *Who, *Who, K),
														 nullptr, LOAD_Quiet | LOAD_NoWarn))
			Deaths.Add(A);
	Body->SetReceivesDecals(false); // blood on her is part of her own material, so it moves with her
	Voice = FJfVoice::Make(*this);
	if (Voice) Face.Heard = [this](const FString& Act) { Voice->React(Act); };
	if (bWander) Mind = FJfMind::Make(*this);
}
void AJfFighter::Tick(float Dt)
{
	Super::Tick(Dt);
	const float Real =
		FMath::Min(.1f, GetWorld()->DeltaRealTimeSeconds); // measured, because the speed of the world can change in the middle of a picture
	Face.Pace = Real / FMath::Max(Dt, .00001f);			   // voices stay at normal speed in slow motion, and so do lips
	if (Voice) Voice->Tick(Real);
	Answers();
	LiveBlood(Dt);
	LiveGash(Dt);
	LiveTouch(Real);
	if (bDead)
		ClipLeft = 0;
	else if (ClipLeft > 0)
	{
		ClipLeft -= Dt;
		if (ClipLeft <= 0) PlayIdle();
	}
	else if (Mind)
		Mind->Tick(Dt);
	if (Soft()) Soft()->MoveLate();
	LiveFace(Dt);
	DriveArms();
	for (int32 i = FMath::CeilToInt(Dt * 120); i > 0; --i)
	{
		const float h = Dt / FMath::CeilToInt(Dt * 120);
		LeanV += (Lean * -110 - LeanV * 9) * h;
		Lean += LeanV * h;
	}
	const FVector L = GetActorTransform().InverseTransformVectorNoScale(FVector(Lean.X, Lean.Y, 0));
	Body->SetRelativeRotation(FQuat(FRotator(FMath::Clamp(-L.X, -9., 9.) - Tilt, 0, FMath::Clamp(L.Y, -9., 9.))) * Rest.GetRotation());
}
UJfSoftMesh* AJfFighter::Soft() const
{
	return Cast<UJfSoftMesh>(Body.Get());
}
float AJfFighter::SetWall(const FVector& At, const FVector& Way, float Half)
{
	constexpr float Squeeze = 1.1f;		// over how many cm things in front of the wall get squeezed
	FLinearColor Inner(-1, -2, -1, -2); // the part numbers of her underwear, first to last, twice, so it stays behind what she wears over it
	if (Info)
		for (int32 p = 0, k = 0; p < Info->Parts.Num(); ++p)
		{
			const int32 L = Info->Parts[p].Layer;
			if (!Info->Layers.IsValidIndex(L) || Info->Layers[L].Order != 0) continue;
			float* U = &Inner.R;
			if (U[k + 1] >= 0 && U[k + 1] != p - 1) k = 2;
			if (U[k] < 0) U[k] = p;
			U[k + 1] = p;
		}
	for (UMaterialInstanceDynamic* L :
		 {Looks[0].Get(), Looks[1].Get(), Looks[2].Get(), Looks[3].Get(), Looks[4].Get(), Looks[5].Get(), InkLook.Get()})
		if (L)
		{
			L->SetVectorParameterValue(TEXT("WallAt"), FLinearColor(At.X, At.Y, At.Z, Squeeze));
			L->SetVectorParameterValue(TEXT("WallWay"), FLinearColor(Way.X, Way.Y, Way.Z, Half));
			L->SetVectorParameterValue(TEXT("WallUnder"), Inner);
		}
	if (!Soft() || !bWhole) return 0;
	TArray<FVector> Mid;
	TArray<float> Size;
	Soft()->Middles(Mid, Size);
	if (!bWall) // measured once, when it comes near
	{
		bWall = true;
		HideParts();
		Cover.Init(0, Mid.Num());
		for (int32 i = 0; i < Mid.Num(); ++i)
			if (FJfHit H; FMath::Abs(Mid[i].Z - At.Z) < Half && Trace(Mid[i] - Way * 30, Way, H)) Cover[i] = FMath::Clamp(30 - H.Distance, 0.f, 16.f);
	}
	float Deep = 0;
	for (int32 i = 0; i < Mid.Num() && i < Cover.Num(); ++i)
	{
		const float In = Cover[i] - ((Mid[i] - At) | Way);
		if (Cover[i] < 2 || In <= 0) continue;
		Soft()->Press(Mid[i], Way * FMath::Min(In, 7.f) / FMath::Max(Soft()->Tune.Give, .1f), 1);
		Deep = FMath::Max(Deep, In);
	}
	return Deep;
}
void AJfFighter::SetLight(const FVector& Way, const FLinearColor& Key, const FLinearColor& Fill, float Real, float Self)
{
	const FVector Front = bWhole ? (EyesAt() - Body->GetBoneLocation(TEXT("Head"))).GetSafeNormal2D() : FVector::ZeroVector;
	for (int32 i = 0; i < 8; ++i)
		if (UMaterialInstanceDynamic* L = Looks[i].Get(); L && i != 5) // what glows keeps its own color
		{
			L->SetVectorParameterValue(TEXT("KeyWay"), FLinearColor(Way.X, Way.Y, Way.Z, 0));
			L->SetVectorParameterValue(TEXT("KeyTint"), Key);
			L->SetVectorParameterValue(TEXT("FillTint"), Fill);
			L->SetScalarParameterValue(TEXT("Real"), Real);
			L->SetScalarParameterValue(TEXT("Self"), Self);
			if (i == 1 || i == 6) L->SetVectorParameterValue(TEXT("FaceWay"), FLinearColor(Front.X, Front.Y, Front.Z, 0));
		}
	for (const TObjectPtr<AJfPiece>& P : Pieces)
		if (IsValid(P))
			for (const TObjectPtr<UMaterialInstanceDynamic>& C : P->CapLooks)
				if (C) C->SetVectorParameterValue(TEXT("KeyTint"), Key);
}
void AJfFighter::NoWall()
{
	if (bWall && Info)
	{
		bWall = false;
		HideParts();
	}
	for (UMaterialInstanceDynamic* L :
		 {Looks[0].Get(), Looks[1].Get(), Looks[2].Get(), Looks[3].Get(), Looks[4].Get(), Looks[5].Get(), InkLook.Get()})
		if (L) L->SetVectorParameterValue(TEXT("WallAt"), FLinearColor(0, 0, 0, 0));
}
void AJfFighter::HoldPose(float Time)
{
	if (Soft()) Soft()->NewClip();
	if (Time < 0 || !Stretch || !bWhole)
	{
		ClipLeft = 0;
		PlayIdle();
		return;
	}
	Body->PlayAnimation(Stretch, false);
	Body->SetPosition(Time, false);
	Body->SetPlayRate(0);
	ClipLeft = 1e6;
}
void AJfFighter::PlayIdle()
{
	if (!Idle) return;
	Blend(.30f);
	const FJfMove* Sore = Hurt() && Mind ? Mind->Find(OnFloor() ? TEXT("FloorHurt") : TEXT("HurtIdle")) : nullptr;
	Body->PlayAnimation(Sore ? MoveClips[Sore->Clip] : Idle, true);
}
void AJfFighter::PlayOnce(UAnimSequence* Clip)
{
	if (!bWhole || !Clip || ClipLeft > 0 || Hurt()) return;
	if (Mind) Mind->Hold(1);
	Blend(.20f);
	Body->PlayAnimation(Clip, false);
	ClipLeft = Clip->GetPlayLength();
}
void AJfFighter::Blend(float Seconds)
{
	if (Soft()) Soft()->Fade(Seconds);
}
void AJfFighter::DoHop()
{
	PlayOnce(Hop);
	Face.Feel(TEXT("hop"));
}
void AJfFighter::DoStretch()
{
	PlayOnce(Stretch);
	Face.Feel(TEXT("stretch"));
}
void AJfFighter::DriveArms()
{
	const USkeletalMesh* M = Body->GetSkeletalMeshAsset();
	if (!(bWhole || bMaimed) || !M) return;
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
	Tug.Reset();
	Look.Reset();
	bLookAgain = false;
	Body->bPauseAnims = false;
	Body->GlobalAnimRateScale = 1;
	for (AJfPiece* P : Pieces)
		if (IsValid(P)) P->Destroy();
	Pieces.Reset();
	DropWear(nullptr, true);
	bWhole = true;
	const bool bWasDead = bDead;
	bDead = false;
	Health = 100;
	Wets.Reset();
	LiveBlood(0);
	Gashes.Reset();
	LiveGash(0);
	bMaimed = bLegless = false;
	Bother = 0;
	BlushTo = BlushFor = TouchRest = NextMoodIn = 0;
	TouchZone.Reset();
	if (Voice) Voice->Forget();
	AJfGore::Wipe(this);
	Displaced.Reset();
	Taken.Reset();
	Harmed.Reset();
	HideParts();
	ClipLeft = 0;
	Lean = LeanV = FVector2D::ZeroVector;
	Tilt = 0;
	NoWall();
	Body->SetVisibility(true, true);
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	if (Mind) Mind->Reset();
	PlayIdle();
	if (Soft())
	{
		Soft()->Fade(0);
		Soft()->NewClip();
		Soft()->Calm();
	}
	const bool bWasOut = Face.bOut || bWasDead;
	Face.Reset();
	if (bWasOut) Face.Feel(TEXT("back"));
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
	if (bWhole)
	{
		FJfMesh M;
		int32 W;
		return Info && JfCutter::ReadPose(Body, *Info, M, W) && JfShape::Trace(M, Body->GetComponentTransform(), From, Dir, Out);
	}
	bool b = false;
	for (AJfPiece* P : Pieces)
		if (IsValid(P)) b |= JfShape::Trace(P->Shape->Mesh, P->GetActorTransform(), From, Dir, Out);
	return b;
}
/** One slash, worked out in the background, with a job for everything the blade may touch. Jobs hold plain data, so no other thread touches an actor.
 */
struct FJfPlan
{
	struct FTask
	{
		TSharedPtr<FJfJob> Job;
		TWeakObjectPtr<AJfPiece> Piece;
		TWeakObjectPtr<AJfGarment> Garment;
		TFuture<void> Done;
	};
	FVector Eye, RayA, RayB;
	float Reach = 0, Power = 0;
	bool bHeavy = false;
	double ReadyMs = 0;
	TArray<FTask> Tasks;
	bool Is(const FVector& InEye, const FVector& InA, const FVector& InB, float InReach, bool bInHeavy, float InPower) const
	{
		return bHeavy == bInHeavy && Power == InPower && Reach == InReach && Eye.Equals(InEye) && RayA.Equals(InA) && RayB.Equals(InB);
	}
};
bool AJfFighter::IsReady() const
{
	if (Plan)
		for (const FJfPlan::FTask& K : Plan->Tasks)
			if (!K.Done.IsReady()) return false;
	return true;
}
void AJfFighter::Ready(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy, float Power)
{
	Plan.Reset(); // jobs that are still at work keep their own data alive and are then forgotten
	Body->bPauseAnims = false;
	if (!Info) return;
	const double T0 = FPlatformTime::Seconds();
	Plan = MakeShared<FJfPlan>();
	Plan->Eye = Eye;
	Plan->RayA = RayA;
	Plan->RayB = RayB;
	Plan->Reach = Reach;
	Plan->bHeavy = bHeavy;
	Plan->Power = Power;
	const TSharedPtr<const TSet<int32>> Gone = MakeShared<TSet<int32>>(Displaced);
	const FJfSewn* Sewn = JfCutter::Sewn(Body);
	const FVector Way = (RayA ^ RayB).GetSafeNormal();
	auto Begin = [&](FJfJob::EKind Kind, const FTransform& T, bool bThrough)
	{
		TSharedPtr<FJfJob> J = MakeShared<FJfJob>();
		J->Kind = Kind;
		J->Who = Who;
		J->Info = Info;
		J->Sewn = Sewn;
		J->T = T;
		J->Eye = Eye;
		J->RayA = RayA;
		J->RayB = RayB;
		J->Reach = Reach;
		J->bHeavy = bThrough;
		J->Power = Power;
		J->Gone = Gone;
		return J;
	};
	auto Start = [&](const TSharedPtr<FJfJob>& J, AJfPiece* P, AJfGarment* G)
	{
		J->Welds = Welds;
		FJfPlan::FTask K;
		K.Job = J;
		K.Piece = P;
		K.Garment = G;
		K.Done = Async(EAsyncExecution::ThreadPool, [J] { J->Work(); });
		Plan->Tasks.Add(MoveTemp(K));
	};
	auto Meets = [&](const FBoxSphereBounds& B) // can the flat fan of the blade touch this box
	{
		const FVector D = B.Origin - Eye, X = B.BoxExtent + FVector(4);
		return FMath::Abs(D | Way) <= X.X * FMath::Abs(Way.X) + X.Y * FMath::Abs(Way.Y) + X.Z * FMath::Abs(Way.Z) &&
			   D.Size() <= Reach + B.SphereRadius + 4;
	};
	for (AJfGarment* G : Wear) // what lies on the floor can be cut again
		if (IsValid(G) && G->Loose() && Meets(G->Cloth->Bounds))
		{
			const TSharedPtr<FJfJob> J = Begin(FJfJob::EKind::Floor, G->Space(), true);
			G->Current(J->T, J->More.AddDefaulted_GetRef());
			Start(J, nullptr, G);
		}
	if (!bWhole)
	{
		for (AJfPiece* P : Pieces)
		{
			if (!IsValid(P)) continue;
			bool bMeets = Meets(P->Skin->Bounds);
			for (AJfGarment* G : Wear)
				if (!bMeets && IsValid(G) && G->Piece == P) bMeets = Meets(G->Cloth->Bounds);
			if (!bMeets) continue;
			const TSharedPtr<FJfJob> J = Begin(FJfJob::EKind::Piece, P->GetActorTransform(), bHeavy);
			J->Shape = P->Life ? P->Life->Now(Body) : P->Shape;
			J->Bones = P->Life ? P->Life->Bones(Body) : P->Bones;
			Body->bPauseAnims |= P->Life.IsValid(); // it holds still until the blade is through
			for (AJfGarment* G : Wear)
				if (IsValid(G) && G->Piece == P) G->Current(J->T, J->More.AddDefaulted_GetRef());
			Start(J, P, nullptr);
		}
		Plan->ReadyMs = (FPlatformTime::Seconds() - T0) * 1000;
		return;
	}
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
	Face.Feel(TEXT("swing"));
	DriveArms(); // so the shape keys belong to the very pose that is cut
	const FTransform T = Body->GetComponentTransform();
	const TSharedPtr<FJfJob> J = Begin(FJfJob::EKind::Whole, T, bHeavy);
	int32 Fresh = 0;
	if (!JfCutter::ReadPose(Body, *Info, J->Pose, Fresh)) return;
	Welds = FMath::Max(Welds, Fresh);
	FullSize = J->Pose.Slot.Num();
	J->Sewn = JfCutter::Sewn(Body); // the first pose makes it
	J->Taken = Taken;
	J->Asleep = Asleep();
	for (AJfGarment* G : Wear)
		if (IsValid(G) && G->OnBody()) G->Current(T, J->More.AddDefaulted_GetRef());
	TakeBones(T, J->Bones);
	Body->bPauseAnims =
		ClipLeft > 0 ||
		(Mind && (Mind->Acting() || Mind->Walking())); // a hop holds still for a blink, or she would jump back to where the cut was worked out
	Start(J, nullptr, nullptr);
	Plan->ReadyMs = (FPlatformTime::Seconds() - T0) * 1000;
}
void AJfFighter::TakeBones(const FTransform& T, TArray<FJfBone>& Out) const
{
	for (auto& K : Info->Bones)
		for (const TCHAR* S : {TEXT(""), TEXT("Left"), TEXT("Right")})
		{
			const FName Bn(*(FString(S) + K.Key));
			const int32 I = Body->GetBoneIndex(Bn);
			if (I == INDEX_NONE) continue;
			TArray<FName> Kids;
			for (int32 c = I + 1; c < Body->GetNumBones(); ++c)
				if (Body->GetParentBone(Body->GetBoneName(c)) == Bn && !JfCutter::Helper(Body->GetBoneName(c)))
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
						Out.Add({P0, T.InverseTransformPosition(Body->GetBoneLocation(TEXT("Neck"))), K.Value, Bn});
						continue;
					}
				}
				Out.Add({P0, P1, K.Value, Bn});
			}
		}
}
/** A job without a blade. Pull_: the layer a hand takes, or -2 to look at what shows now. */
TSharedPtr<FJfJob> AJfFighter::Ask(int32 Pull_, const FVector& At)
{
	TSharedPtr<FJfJob> J = MakeShared<FJfJob>();
	J->Who = Who;
	J->Info = Info;
	J->Pull = Pull_;
	J->PullAt = At;
	J->T = Body->GetComponentTransform();
	J->Gone = MakeShared<TSet<int32>>(Displaced);
	int32 Fresh = 0;
	DriveArms();
	if (!JfCutter::ReadPose(Body, *Info, J->Pose, Fresh)) return nullptr;
	Welds = FMath::Max(Welds, Fresh);
	J->Welds = Welds;
	J->Sewn = JfCutter::Sewn(Body);
	J->Taken = Taken;
	J->Asleep = Asleep();
	TakeBones(J->T, J->Bones);
	return J;
}
bool AJfFighter::Pull(const FVector& At, int32 Layer)
{
	if (!Info || !bWhole || Tug || !Info->Layers.IsValidIndex(Layer) || Info->Layers[Layer].Order == 0) return false;
	const TSharedPtr<FJfJob> J = Ask(Layer, At);
	if (!J) return false;
	Plan.Reset();
	Tugged = nullptr;
	Body->bPauseAnims = ClipLeft > 0 || (Mind && (Mind->Acting() || Mind->Walking()));
	Tug = MakeShared<FJfPlan>();
	FJfPlan::FTask K;
	K.Job = J;
	K.Done = Async(EAsyncExecution::ThreadPool, [J] { J->Work(); });
	Tug->Tasks.Add(MoveTemp(K));
	return true;
}
void AJfFighter::Bare(const TSet<int32>& In)
{
	Displaced.Append(In);
	bCloud = false;
	bLookAgain = true;
}
/** Takes what the background has worked out for hands. */
void AJfFighter::Answers()
{
	if (Tug && Tug->Tasks[0].Done.IsReady())
	{
		FJfJob& J = *Tug->Tasks[0].Job;
		Body->bPauseAnims = false;
		if (bWhole && J.bCut && J.Loose.Num())
		{
			Welds = FMath::Max(Welds, J.Welds);
			Displaced.Append(J.Went);
			Redress(J, FVector::ZeroVector);
			for (AJfGarment* G : Wear)
				if (IsValid(G) && G->OnBody() && G->Isle().Layer == J.Pull)
				{
					FVector At;
					if (G->Near(J.PullAt, 14, At) < 14) Tugged = G;
				}
			UE_LOG(LogTemp, Display, TEXT("JonF hand takes %s of %s: clothes %.0f ms, shapes %.0f ms, %s"), *Info->Layers[J.Pull].Name, *Who,
				   J.ClothMs, J.ShapeMs, Tugged.IsValid() ? TEXT("held") : TEXT("missed"));
		}
		Tug.Reset();
	}
	if (Look && Look->Tasks[0].Done.IsReady())
	{
		FJfJob& J = *Look->Tasks[0].Job;
		if (bWhole)
		{
			if (J.Cloud)
			{
				Cloud_ = MoveTemp(*J.Cloud);
				CloudFollow = FJfFollow();
				CloudFollow.Init(Body, Cloud_.Src);
				bCloud = true;
				CloudAt = 0;
			}
			if (IsValid(Under)) Under->Destroy();
			Under = nullptr;
			FActorSpawnParameters Sp;
			Sp.Owner = this;
			Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (J.Under) Under = GetWorld()->SpawnActor<AJfGarment>(AJfGarment::StaticClass(), J.T, Sp);
			if (Under) Under->Build(this, J.Under, nullptr, J.T, FVector::ZeroVector);
		}
		Look.Reset();
	}
	if (bLookAgain && !Look && bWhole)
	{
		bLookAgain = false;
		if (const TSharedPtr<FJfJob> J = Ask(-2, FVector::ZeroVector))
		{
			Look = MakeShared<FJfPlan>();
			FJfPlan::FTask K;
			K.Job = J;
			K.Done = Async(EAsyncExecution::ThreadPool, [J] { J->Work(); });
			Look->Tasks.Add(MoveTemp(K));
		}
	}
}
/** Which of these chunks is her: the one with her head still on her trunk, or -1. Vital: in how many parts her head, neck and trunk are. */
static int32 JfVital(const FJfInfo& Info, const TArray<TSharedPtr<FJfShape>>& Chunks, int32& Vital)
{
	int32 Her = -1;
	Vital = 0;
	for (int32 i = 0; i < Chunks.Num(); ++i)
	{
		int32 Head = 0, Trunk = 0;
		for (uint8 q : Chunks[i]->Mesh.Part)
		{
			Head += Info.Parts[q].Name.StartsWith(TEXT("Head_Flesh"));
			Trunk += Info.Parts[q].Name.StartsWith(TEXT("Torso")) || Info.Parts[q].Name.StartsWith(TEXT("Neck"));
		}
		Vital += Head + Trunk > 60;
		if (Head > 60 && Trunk > 160) Her = i;
	}
	return Her;
}
static AJfPiece* JfClosest(const TArray<AJfPiece*>& To, const FVector& At)
{
	AJfPiece* O = nullptr;
	double Best = 1e18;
	for (AJfPiece* P : To)
		if (IsValid(P))
			for (const FVector& Q : P->Shape->Spread)
				if (const double D = FVector::DistSquared(P->GetActorTransform().TransformPosition(Q), At); D < Best)
				{
					Best = D;
					O = P;
				}
	return O;
}
bool AJfFighter::Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, const FVector& Swipe, float Reach, bool bHeavy, float Power)
{
	if (!Info) return false;
	const double T0 = FPlatformTime::Seconds();
	if (!Plan || !Plan->Is(Eye, RayA, RayB, Reach, bHeavy, Power)) Ready(Eye, RayA, RayB, Reach, bHeavy, Power);
	const TSharedPtr<FJfPlan> Now = MoveTemp(Plan);
	Plan.Reset();
	Body->bPauseAnims = false;
	if (!Now) return false;
	bool bAny = false;
	double Waited = 0, Slow = 0;
	for (FJfPlan::FTask& K : Now->Tasks)
	{
		const double T1 = FPlatformTime::Seconds();
		K.Done.Wait();
		Waited += FPlatformTime::Seconds() - T1;
		FJfJob& J = *K.Job;
		Slow = FMath::Max(Slow, J.CutMs + J.ClothMs + J.ShapeMs);
		Welds = FMath::Max(Welds, J.Welds);
		if (!J.bCut && !J.bHit && !J.Splits.Num()) continue;
		// how deep a blow goes that does not get through: a hard one into something thin goes deepest
		auto Depth = [&](const FJfSplit& S) { return bHeavy ? FMath::Clamp(Power / FMath::Max(S.Area, 1.f) * 1.3f, .12f, 1.f) : 0.f; };
		if (J.Kind == FJfJob::EKind::Whole && bWhole)
			Part(J, Swipe, Depth);
		else if (J.Kind == FJfJob::EKind::Piece && K.Piece.IsValid() && !J.bCut)
		{
			if (bMaimed && K.Piece->Life) // only split, and she still feels it
				for (int32 i = 0; i < FMath::Min(1, J.Splits.Num()); ++i)
				{
					Split(J.Splits[i], J.T, Depth(J.Splits[i]), Swipe, K.Piece.Get());
					bAny = true;
				}
			continue;
		}
		else if (J.Kind == FJfJob::EKind::Piece && K.Piece.IsValid())
		{
			AJfPiece* P = K.Piece.Get();
			if (bMaimed && P->Life) // is that the end of her?
			{
				int32 Vital;
				const bool bTalks = JfVital(*Info, J.Pieces, Vital) >= 0;
				if (!bTalks || Vital > 1)
				{
					bMaimed = false;
					bDead = true;
					Face.bKeep = bTalks;
					const float Long = FMath::FRandRange(1.2f, 4.f);
					if (bTalks)
						Face.Fade(Long);
					else
						Face.Feel(TEXT("cut"));
					if (Voice) bTalks ? Voice->Die(Long) : Voice->Forget();
					Seen(true);
				}
				else if (J.Pieces.Num() > 1)
				{
					Health -= 20;
					if (Voice) Voice->Maimed();
					Face.Show(Face.Set ? Face.Set->Find(TEXT("Pain")) : 0, .9f);
				}
			}
			const FTransform T = P->GetActorTransform(); // it may have fallen a little further since
			const bool bStood = P->bStanding || P->Wait > 0 || P->Life;
			const TSharedPtr<FJfLife> Old = P->Life;
			const FVector V = P->Skin->IsSimulatingPhysics() ? P->Skin->GetPhysicsLinearVelocity() : FVector::ZeroVector;
			Displaced.Append(J.Went);
			Pieces.Remove(P);
			DropWear(P);
			TArray<AJfPiece*> Made;
			SpawnPieces(J.Pieces, T, J.Bones, J.N, Swipe, bStood, V, &Made, Old);
			for (FJfGash& G : Gashes)
				if (!G.Piece.IsValid() || G.Piece == P) G.Piece = JfClosest(Made, G.World.GetLocation());
			for (FJfWet& W : Wets)
				if (W.Piece == P && W.Cap == INDEX_NONE) W.Piece = JfClosest(Made, P->GetActorTransform().TransformPosition(W.At));
			HangOn(J.Loose, Made, T, Swipe, V);
			P->Destroy();
		}
		else if (J.Kind == FJfJob::EKind::Floor && K.Garment.IsValid())
		{
			Displaced.Append(J.Went);
			Wear.Remove(K.Garment.Get());
			K.Garment->Destroy();
			HangOn(J.Loose, {}, J.T, Swipe * .3, FVector::ZeroVector);
		}
		else
			continue;
		bAny |= J.bCut;
	}
	double Cut = 0, Clo = 0, Sha = 0;
	for (FJfPlan::FTask& K : Now->Tasks)
	{
		Cut = FMath::Max(Cut, K.Job->CutMs);
		Clo = FMath::Max(Clo, K.Job->ClothMs);
		Sha = FMath::Max(Sha, K.Job->ShapeMs);
	}
	if (Now->Tasks.Num())
		UE_LOG(LogTemp, Display,
			   TEXT("JonF cut %s, %s: %s, %d pieces, %.0f ms. Getting ready %.0f ms, %d jobs, longest %.0f ms, waited %.0f ms. Cut %.0f, clothes "
					"%.0f, shapes %.0f, %d garments"),
			   *Who, bHeavy ? TEXT("heavy") : TEXT("light"), bAny ? TEXT("yes") : TEXT("no"), Pieces.Num(), (FPlatformTime::Seconds() - T0) * 1000,
			   Now->ReadyMs, Now->Tasks.Num(), Slow, Waited * 1000, Cut, Clo, Sha, Wear.Num());
	return bAny;
}
/** The blade reached her while she was whole. */
void AJfFighter::Part(FJfJob& J, const FVector& Swipe, TFunctionRef<float(const FJfSplit&)> Depth)
{
	const FTransform T = J.T;
	Displaced.Append(J.Went);
	if (!J.Pieces.Num()) // she stays in one piece. Her clothes may not
	{
		if (J.bCut) Redress(J, Swipe);
		if (J.bCut) Face.Feel(TEXT("clothes"));
		if (J.bHit) Ripple(J.Hit.At, Swipe.GetSafeNormal() * (.5f + 2 * J.Hit.Soft), 9);
		for (int32 i = 0; i < FMath::Min(2, J.Splits.Num()); ++i)
		{
			const float Deep = Depth(J.Splits[i]);
			if (Deep <= 0 && (i > 0 || J.bCut)) break; // a light slash is used up by her clothes
			if (Deep <= 0)							   // and only scratches what is bare
			{
				FJfHit H;
				const FVector At = T.TransformPosition(J.Splits[i].At);
				if (Trace(J.Eye, (At - J.Eye).GetSafeNormal(), H) && Info->Parts.IsValidIndex(H.Part) && Info->Parts[H.Part].Layer >= 0) break;
			}
			Split(J.Splits[i], T, Deep, Swipe, nullptr);
			if (!bWhole || bDead) break;
		}
		return;
	}
	const FVector E = T.InverseTransformPosition(J.Eye), N = J.N;
	// does her head still sit on her trunk, and is that the end of her?
	int32 Vital = 0;
	const bool bTalks = JfVital(*Info, J.Pieces, Vital) >= 0;
	const bool bAlive = !bDead;
	bWhole = false;
	bMaimed = bAlive && bTalks && Vital <= 1; // she lost something, but not her life
	Face.bKeep = bTalks && bAlive;
	Face.Feel(TEXT("cut"));
	if (bAlive && bTalks && Vital > 1)
	{
		const float Long = FMath::FRandRange(1.2f, 4.5f);
		Face.Fade(Long);
		if (Voice) Voice->Die(Long);
	}
	else if (bMaimed)
	{
		Health = FMath::Min(Health, 62.f) - 12;
		Face.Show(Face.Set ? Face.Set->Find(TEXT("Pain")) : 0, 1);
		if (Voice) Voice->Maimed();
	}
	if (!bMaimed) bDead = true;
	ShowFace();
	if (bAlive) Seen(Vital > 1);
	Body->SetVisibility(false, true);
	if (!bMaimed) Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DropWear(nullptr);
	TArray<AJfPiece*> Made;
	const double T2 = FPlatformTime::Seconds();
	SpawnPieces(J.Pieces, T, J.Bones, N, Swipe, bAlive, FVector::ZeroVector, &Made);
	for (FJfGash& G : Gashes) G.Piece = JfClosest(Made, G.World.GetLocation());
	if (bMaimed)
		for (int32 i = 0; i < FMath::Min(1, J.Splits.Num()); ++i)
			Split(J.Splits[i], T, Depth(J.Splits[i]), Swipe, JfClosest(Made, T.TransformPosition(J.Splits[i].At)));
	for (FJfWet& W : Wets) // what was on her is now on a piece of her
		if (!W.Piece.IsValid())
		{
			const FTransform B = Body->GetSocketTransform(W.Bone);
			const FVector P0 = B.TransformPosition(W.At);
			double Best = 1e18;
			for (AJfPiece* P : Made)
				if (IsValid(P))
					for (const FVector& Q : P->Shape->Spread)
						if (const double D = FVector::DistSquared(P->GetActorTransform().TransformPosition(Q), P0); D < Best)
						{
							Best = D;
							W.Piece = P;
						}
			if (!W.Piece.IsValid()) continue;
			const FTransform K = W.Piece->GetActorTransform();
			W.Turn = K.GetRotation().Inverse() * (B.GetRotation() * W.Turn);
			W.At = K.InverseTransformPosition(P0);
		}
	const double T3 = FPlatformTime::Seconds();
	HangOn(J.Loose, Made, T, Swipe, FVector::ZeroVector);
	UE_LOG(LogTemp, Display, TEXT("JonF timing: pieces %.0f ms, clothes %.0f ms. In the background: cut %.0f, clothes %.0f, shapes %.0f ms"),
		   (T3 - T2) * 1000, (FPlatformTime::Seconds() - T3) * 1000, J.CutMs, J.ClothMs, J.ShapeMs);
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
}
void AJfFighter::SpawnPieces(const TArray<TSharedPtr<FJfShape>>& Chunks, const FTransform& At, const TArray<FJfBone>& Bones, const FVector& Normal,
							 const FVector& Swipe, bool bStood, const FVector& Vel, TArray<AJfPiece*>* Made, const TSharedPtr<FJfLife>& Old)
{
	// deadly: her head, her neck or her trunk is no longer in one piece. An arm alone is not
	int32 Vital = 0;
	for (const TSharedPtr<FJfShape>& C : Chunks)
	{
		int32 n = 0;
		for (uint8 q : C->Mesh.Part)
			n += Info->Parts[q].Name.StartsWith(TEXT("Head_Flesh")) || Info->Parts[q].Name.StartsWith(TEXT("Neck")) ||
				 Info->Parts[q].Name.StartsWith(TEXT("Torso"));
		Vital += n > 60;
	}
	const FVector N = At.TransformVectorNoScale(Normal);
	FVector Mid = FVector::ZeroVector;
	TArray<AJfPiece*> New;
	for (const TSharedPtr<FJfShape>& C : Chunks)
	{
		const bool bFront = C->bFront;
		const float Share = (float)C->Mesh.Slot.Num() / FullSize;
		FActorSpawnParameters Sp;
		Sp.Owner = this;
		Sp.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AJfPiece* P = GetWorld()->SpawnActor<AJfPiece>(AJfPiece::StaticClass(), At, Sp);
		if (Made) Made->Add(P);
		if (!P) continue;
		P->Build(this, C, Bones);
		Pieces.Add(P);
		New.Add(P);
		const FVector Away = bFront ? N : -N,
					  Flat = (FMath::Abs(N.Z) > .45 ? FVector(Swipe.X, Swipe.Y, 0) : FVector(Away.X, Away.Y, 0) + FVector(Swipe.X, Swipe.Y, 0) * .15)
								 .GetSafeNormal();
		const bool bFeet = C->bFeet && P->Low < GetActorLocation().Z - 85 + 5;
		const bool bBoth = C->bFoot[0] && C->bFoot[1];
		const bool bKeeps = bStood && bFeet && bBoth && !(Mind && Mind->Down());			 // nobody goes on standing from a seat
		if (int32 V2; bMaimed && JfVital(*Info, {C}, V2) >= 0 && P->Live(false, Swipe, Old)) // this is her, and she goes on
		{
			if (!bBoth && !bLegless)
			{
				bLegless = true;
				if (Mind) Mind->Hold(0);
				if (const FJfMove* Lie = Mind ? Mind->Find(TEXT("FloorHurt")) : nullptr)
				{
					Blend(.55f);
					Body->PlayAnimation(MoveClips[Lie->Clip], true);
				}
			}
			else if (!Mind || !Mind->Down())
			{
				if (Mind) Mind->Hold(1.5f);
				PlayIdle();
			}
			continue;
		}
		if (bKeeps && P->Live(Vital > 1, Swipe, Old)) continue;
		P->bStanding = bKeeps && Share > .55f;
		if (P->bStanding) continue;
		if (Chunks.Num() == 1) // only clothes came off this piece, so it goes on as it was
		{
			P->Release(Vel, FVector::ZeroVector);
			continue;
		}
		if (bStood && bFeet && !bBoth && Share > .3f && Away.Z > .2) // lost a leg: she tips over to the side with no foot under it
		{
			P->Wait = .30f;
			const FVector D = P->GetActorTransform().TransformVectorNoScale(C->Middle - C->FootMiddle);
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
			if (P->Shape->Caps.Num())
			{
				const FJfCap& C = P->Shape->Caps.Last();
				for (const FVector& V : C.Pos) Mid += V / C.Pos.Num();
				Mid = P->GetActorTransform().TransformPosition(Mid);
				break;
			}
		Ripple(Mid, N * 1.6, 16);
		if (!Mid.IsZero() && Chunks.Num() > 1)
		{
			const FVector D = Swipe.GetSafeNormal();
			AJfSplash::At(this, Mid, D * 190 + FVector(0, 0, 70), bWhole ? 1.2f : 2.6f);
			if (AJfGore* G = AJfGore::Of(this)) G->Cast(Mid, D + FVector(0, 0, .08), 34);
			for (AJfPiece* P : New)
				if (IsValid(P))
					for (int32 k = 0; k < P->Shape->Caps.Num(); ++k)
					{
						const FJfCap& C = P->Shape->Caps[k];
						if (!C.Pos.Num() || Wets.ContainsByPredicate([&](const FJfWet& W) { return W.Piece == P && W.Cap == k; })) continue;
						FVector M = FVector::ZeroVector;
						double R = 0;
						for (const FVector& V : C.Pos) M += V / C.Pos.Num();
						for (const FVector& V : C.Pos) R = FMath::Max(R, FVector::Dist(V, M));
						const FTransform K = P->GetActorTransform();
						Stain(NAME_None, P, k, K.TransformPosition(M), K.TransformVectorNoScale(C.Normal),
							  C.Normal.Z * 1. > -.3 ? (float)FMath::Clamp(R * 1.7, 2.5, 24.) : (float)FMath::Clamp(R * .6, 1.2, 8.));
					}
		}
	}
	Pieces.RemoveAll([](const TObjectPtr<AJfPiece>& P) { return !IsValid(P); }); // some may have fallen out of the level
	while (Pieces.Num() > 200)													 // what lies still costs nothing. Only the smallest crumbs ever go
	{
		int32 B = 0;
		for (int32 i = 1; i < Pieces.Num(); ++i)
			if (Pieces[i]->Shape->Mesh.Slot.Num() < Pieces[B]->Shape->Mesh.Slot.Num()) B = i;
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
	Skin->SetReceivesDecals(false);
	Ink = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Ink"));
	Ink->SetupAttachment(Skin);
	Ink->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ink->SetCastShadow(false);
}
static void JfShow(UProceduralMeshComponent* To, int32 Section, const FJfSection& F)
{
	To->CreateMeshSection_LinearColor(Section, F.V, F.T, F.N, F.A, F.B, F.C, F.D, {}, {}, false);
}
void AJfPiece::Build(AJfFighter* From, const TSharedPtr<FJfShape>& In, const TArray<FJfBone>& InBones)
{
	Owner_ = From;
	Shape = In;
	Bones = InBones;
	const double T0 = FPlatformTime::Seconds();
	for (const FJfSection& F : Shape->Faces)
	{
		JfShow(Skin, F.Slot, F);
		if (From->Looks[F.Slot]) Skin->SetMaterial(F.Slot, From->Looks[F.Slot]);
	}
	if (Shape->Ink.T.Num())
	{
		JfShow(Ink, 0, Shape->Ink);
		if (From->InkLook) Ink->SetMaterial(0, From->InkLook);
	}
	int32 Sec = 8;
	const double T1 = FPlatformTime::Seconds();
	for (FJfCap& C : Shape->Caps)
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
	const double T2 = FPlatformTime::Seconds();
	Skin->SetCollisionConvexMeshes(Shape->Hulls);
	const double T3 = FPlatformTime::Seconds();
	if (T3 - T0 > .02)
		UE_LOG(LogTemp, Display, TEXT("JonF slow piece of %s: skin %.0f ms, %d cut faces %.0f ms, %d solids %.0f ms, %d triangles"), *From->Who,
			   (T1 - T0) * 1000, Shape->Caps.Num(), (T2 - T1) * 1000, Shape->Hulls.Num(), (T3 - T2) * 1000, Shape->Mesh.Slot.Num());
	bGear = Shape->Mesh.Num() > 0;
	for (const uint8 q : Shape->Mesh.Part) bGear &= From->Info->Parts[q].bWorn;
	Low = 1e9;
	const FTransform T = GetActorTransform();
	for (const FVector& P : Shape->Spread) Low = FMath::Min(Low, (float)T.TransformPosition(P).Z);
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
		FBox(TArray<FVector>(JfShape::Spread(TArray<FVector>{FVector(Skin->Bounds.GetBox().Min), FVector(Skin->Bounds.GetBox().Max)}, 2))).GetSize();
	Skin->SetMassOverrideInKg(NAME_None, FMath::Clamp(S.X * S.Y * S.Z / 2600., .15, 60.), true);
	Skin->SetLinearDamping(.05f);
	Skin->SetAngularDamping(.5f);
	Skin->SetUseCCD(true);
	Was = Skin->GetCenterOfMass();
	Skin->SetPhysicsLinearVelocity(V);
	Skin->SetPhysicsAngularVelocityInDegrees(W);
	Fresh = .7f;
	Lift = FMath::Max(0., V.Z) + 40;
	if (Shape && Shape->Caps.Num() && Owner_) // it bleeds where it comes to rest
		if (AJfGore* G = AJfGore::Of(this))
		{
			double R = 0;
			const FJfCap& C = Shape->Caps.Last();
			FVector M = FVector::ZeroVector;
			for (const FVector& Q : C.Pos) M += Q / C.Pos.Num();
			for (const FVector& Q : C.Pos) R = FMath::Max(R, FVector::Dist(Q, M));
			if (R > 2.5)
				G->Pool([P = TWeakObjectPtr<AJfPiece>(this), M]
						{ return P.IsValid() ? P->GetActorTransform().TransformPosition(M) : FVector::ZeroVector; }, FMath::FRandRange(1.1f, 1.7f),
						(float)FMath::Clamp(R * 3.4, 10., 46.) * FMath::FRandRange(.85f, 1.15f));
		}
}
bool AJfPiece::Live(bool bDeadly, const FVector& Push, const TSharedPtr<FJfLife>& Old)
{
	if (!Owner_ || !Shape) return false;
	const double T0 = FPlatformTime::Seconds();
	const TSharedPtr<FJfLife> L = MakeShared<FJfLife>();
	if (!L->Begin(Owner_->Body, Shape, Bones, Old ? Old->Mats : Owner_->BoneMats())) return false;
	const FVector D = Owner_->Body->GetComponentTransform().InverseTransformVectorNoScale(Push);
	if (Old && (!Old->Gait.bEndless || !bDeadly))
		L->Gait = Old->Gait; // cut again: what was going on goes on
	else
	{
		// not into a barrel or through a table: look where there is room, and if need be fall another way than the blade pushed
		auto Room = [&](const FVector2D& W) { return Owner_->Room(GetActorTransform().TransformVectorNoScale(FVector(W.X, W.Y, 0))); };
		for (int32 Try = 0; Try < 24; ++Try)
		{
			L->Gait.Begin(Try < 6 ? FVector2D(D.X, D.Y) : FVector2D(FMath::VRand()), bDeadly);
			if (!bDeadly || (Room(L->Gait.Way) && Room(L->Gait.Tip))) break;
		}
	}
	Life = L;
	AddTickPrerequisiteActor(Owner_);
	AddTickPrerequisiteComponent(Owner_->Body);
	Life->Pose(Owner_->Body, Owner_->BoneMats());
	static const TCHAR* Ends[] = {TEXT("knees"), TEXT("one knee"), TEXT("plank"), TEXT("back")};
	UE_LOG(LogTemp, Display, TEXT("JonF %s: her body goes on for %.1f s (%s)%s. %d points, ready in %.1f ms"), *Owner_->Who, Life->Gait.Span,
		   Ends[(int32)Life->Gait.End], Life->Gait.bEndless ? TEXT(" and longer, that was not deadly") : TEXT(""), Shape->Mesh.Num(),
		   (FPlatformTime::Seconds() - T0) * 1000);
	return true;
}
const FJfCloud& AJfPiece::CloudNow() const
{
	return Life && Owner_ ? Life->Cloud(Owner_->Body) : Shape->Cloud;
}
/** Draws it where its bones are now. */
void AJfPiece::Move()
{
	const TArray<FVector3f>&P = Life->P, &N = Life->N;
	TArray<FVector> IV, IN_;
	for (const FJfSection& F : Shape->Faces)
	{
		TArray<FVector> V, W;
		V.SetNumUninitialized(F.Point.Num());
		W.SetNumUninitialized(F.Point.Num());
		for (int32 k = 0; k < F.Point.Num(); ++k)
		{
			V[k] = FVector(P[F.Point[k]]);
			W[k] = Owner_->Info->Parts[Shape->Mesh.Part[F.Point[k]]].bSmooth ? FVector(N[F.Point[k]]) : FVector(F.N[k]);
		}
		Skin->UpdateMeshSection(F.Slot, V, W, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
		if (F.Slot == 6) continue;
		IV.Append(V);
		IN_.Append(W);
	}
	if (IV.Num()) Ink->UpdateMeshSection(0, IV, IN_, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
	for (int32 k = 0; k < Life->Caps.Num(); ++k)
	{
		TArray<FVector> W;
		W.Init(Life->CapN[k], Life->Caps[k].Num());
		Skin->UpdateMeshSection(8 + k, Life->Caps[k], W, TArray<FVector2D>(), TArray<FColor>(), TArray<FProcMeshTangent>());
	}
}
/** Now it knows. From here on it is a thing that falls. */
void AJfPiece::Drop()
{
	const FVector2D To = Life->Gait.Tip;
	const bool bKnees = Life->Gait.OnKnees();
	UE_LOG(LogTemp, Display, TEXT("JonF %s goes on no longer after %.1f s, %.1f ms per frame"), *Owner_->Who, Life->Gait.Age,
		   LifeMs / FMath::Max(1, LifeTicks));
	for (AJfGarment* G : Owner_->Wear)
		if (IsValid(G) && G->Piece == this) G->Freeze();
	Shape = Life->Now(Owner_->Body);
	Bones = Life->Bones(Owner_->Body);
	Life.Reset();
	Owner_->Body->GlobalAnimRateScale = 1;
	Skin->SetCollisionConvexMeshes(Shape->Hulls);
	const FVector D = GetActorTransform().TransformVectorNoScale(FVector(To.X, To.Y, 0)).GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
	Release(D * (bKnees ? 22 : 85), (FVector::UpVector ^ D) * (bKnees ? 62 : 75));
	Topple = D;
	Nudges = bKnees || (Owner_->bLegless && Life) ? 0 : 6;
}
void AJfPiece::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Life && Owner_ && !Owner_->Plan) // while a blade is on its way it holds still, so the cut lands where it was worked out
	{
		const double T0 = FPlatformTime::Seconds();
		const bool bDrop = Life->Gait.Go(Dt);
		Owner_->Body->GlobalAnimRateScale = Life->Gait.Speed();
		SetActorTransform(Owner_->Body->GetComponentTransform());
		Life->Pose(Owner_->Body, Owner_->BoneMats());
		Move();
		LifeMs += (FPlatformTime::Seconds() - T0) * 1000;
		++LifeTicks;
		if (!Life->Gait.bEndless && Life->Gait.Fall < .5f && (Spurt -= Dt) <= 0 && Life->Caps.Num() && Life->Caps[0].Num())
		{
			Spurt = FMath::FRandRange(.38f, .55f); // with every beat of her heart, and weaker each time
			FVector C = FVector::ZeroVector;
			for (const FVector& V : Life->Caps.Last()) C += V / Life->Caps.Last().Num();
			const float Strong = FMath::Clamp(1.15f - Life->Gait.Age / FMath::Max(1.f, Life->Gait.Span), .25f, 1.f);
			AJfSplash::At(Owner_, GetActorTransform().TransformPosition(C),
						  (GetActorTransform().TransformVectorNoScale(Life->CapN.Last()) + FMath::VRand() * .25) * (80 + 120 * Strong),
						  .45f + .8f * Strong);
		}
		if (bDrop) Drop();
	}
	if (Wait > 0)
	{
		Wait -= Dt;
		if (Wait <= 0) Release(FVector::ZeroVector, (FVector::UpVector ^ Tip) * 38);
	}
	if (Fresh > 0 && Skin->IsSimulatingPhysics()) // two halves that still touch push each other away. That must not throw one into the air
	{
		Fresh -= Dt;
		FVector V = Skin->GetPhysicsLinearVelocity(), W = Skin->GetPhysicsAngularVelocityInDegrees();
		if (V.Z > Lift) Skin->SetPhysicsLinearVelocity(FVector(V.X, V.Y, Lift));
		if (W.Size() > 300) Skin->SetPhysicsAngularVelocityInDegrees(W.GetClampedToMaxSize(300));
	}
	if (Nudges > 0 && Skin->IsSimulatingPhysics() && (NudgeIn -= Dt) <= 0) // two flat feet can hold up half a body. She has to fall all the same
	{
		NudgeIn = .35f;
		if ((GetActorQuat().GetUpVector() | FVector::UpVector) < .6)
		{
			UE_LOG(LogTemp, Display, TEXT("JonF half of %s is down, %d nudges"), *Owner_->Who, FMath::Max(0, 5 - Nudges));
			Nudges = 0;
		}
		else if (--Nudges < 5 && Skin->GetPhysicsLinearVelocity().Size() < 45)
		{
			const float Hard = 1.25f + .25f * (5 - Nudges);
			if (Nudges == 0) UE_LOG(LogTemp, Display, TEXT("JonF half of %s STILL STANDS"), *Owner_->Who);
			Skin->WakeRigidBody();
			Skin->SetPhysicsLinearVelocity(Topple * 85 * Hard);
			Skin->SetPhysicsAngularVelocityInDegrees((FVector::UpVector ^ Topple) * 75 * Hard);
		}
	}
	if (Skin->IsSimulatingPhysics() &&
		Skin->RigidBodyIsAwake()) // a body that kneels in the boards can be pushed out on the wrong side, and would fall into the cellar
	{
		FVector Now = Skin->GetCenterOfMass();
		FHitResult H;
		if (!Was.IsZero() && Now.Z < Was.Z && AJfGore::Surface(GetWorld(), Was, Now - FVector(0, 0, 1), H) && H.ImpactNormal.Z > .6 &&
			!H.bStartPenetrating)
		{
			const FVector V = Skin->GetPhysicsLinearVelocity();
			SetActorLocation(GetActorLocation() + FVector(0, 0, H.ImpactPoint.Z + 4 - Now.Z), false, nullptr, ETeleportType::TeleportPhysics);
			Skin->SetPhysicsLinearVelocity(FVector(V.X * .5, V.Y * .5, 0));
			Now = Skin->GetCenterOfMass();
			++Caught;
		}
		Was = Now;
	}
	if (bGear && Skin->IsSimulatingPhysics())
	{
		if (Skin->GetPhysicsLinearVelocity().Size() < 25) Ground += Dt;
		if (Ground > 0 && JfMelt(Owner_, Skin, Ink, Ground, Melting))
		{
			Destroy();
			return;
		}
	}
	if (GetActorLocation().Z < -3000) Destroy();
}

// ------------------------------------------------------------------------------------------------ wounds, and dying in one piece
void AJfFighter::Stain(FName Bone, AJfPiece* Piece, int32 Cap, const FVector& At, const FVector& Out, float Size)
{
	if (Wets.Num() >= 6) Wets.RemoveAt(0); // the material knows six
	const FTransform K = Piece ? Piece->GetActorTransform() : Body->GetSocketTransform(Bone);
	const FVector Flat = FVector(Out.X, Out.Y, 0).GetSafeNormal(.05, GetActorForwardVector());
	FJfWet& W = Wets.AddDefaulted_GetRef();
	W.Bone = Bone;
	W.Piece = Piece;
	W.Cap = Cap;
	W.Size = Size;
	W.At = K.InverseTransformPosition(At);
	W.Turn = K.GetRotation().Inverse() * (Cap != INDEX_NONE ? FRotationMatrix::MakeFromX(Out) : FRotationMatrix::MakeFromXZ(Flat, FVector::UpVector))
											 .ToQuat(); // blood runs down as the world is now, and then it stays where it is on her
}
void AJfFighter::LiveBlood(float Dt)
{
	const UJfSettings* Set = UJfSettings::Get();
	const bool bShow = Wets.Num() > 0 && Set && Set->bBlood;
	if (!bShow && !bBloody) return;
	bBloody = bShow;
	static const FName AtName[] = {TEXT("WetAt0"), TEXT("WetAt1"), TEXT("WetAt2"), TEXT("WetAt3"), TEXT("WetAt4"), TEXT("WetAt5")};
	static const FName TurnName[] = {TEXT("WetTurn0"), TEXT("WetTurn1"), TEXT("WetTurn2"), TEXT("WetTurn3"), TEXT("WetTurn4"), TEXT("WetTurn5")};
	for (int32 i = 0; i < 6; ++i)
	{
		FLinearColor A(0, 0, 0, 0), T(0, 0, 0, 1);
		if (bShow && Wets.IsValidIndex(i) && (Wets[i].Cap == INDEX_NONE || Wets[i].Piece.IsValid()))
		{
			FJfWet& W = Wets[i];
			W.Age += Dt;
			const AJfPiece* P = W.Piece.Get();
			if (P && P->Life && P->Life->Caps.IsValidIndex(W.Cap) && P->Life->Caps[W.Cap].Num()) // she still moves, and the cut moves with her
			{
				FVector M = FVector::ZeroVector;
				for (const FVector& V : P->Life->Caps[W.Cap]) M += V / P->Life->Caps[W.Cap].Num();
				W.At = M;
				if (P->Life->CapN.IsValidIndex(W.Cap)) W.Turn = FRotationMatrix::MakeFromX(P->Life->CapN[W.Cap]).ToQuat();
			}
			const FTransform K = P ? P->GetActorTransform() : Body->GetSocketTransform(W.Bone);
			const FVector L = K.TransformPosition(W.At);
			const FQuat Q = K.GetRotation() * W.Turn;
			A = FLinearColor(L.X, L.Y, L.Z, (W.Cap != INDEX_NONE ? -1 : 1) * W.Size * (.35f + .65f * (1 - FMath::Exp(-W.Age * 2.2f))));
			T = FLinearColor(Q.X, Q.Y, Q.Z, Q.W);
		}
		for (int32 k : {0, 1, 2, 3, 4, 6})
			if (Looks.IsValidIndex(k) && Looks[k])
			{
				Looks[k]->SetVectorParameterValue(AtName[i], A);
				Looks[k]->SetVectorParameterValue(TurnName[i], T);
			}
	}
}
FString AJfFighter::WantDeath;
bool AJfFighter::Room(const FVector& Way) const
{
	const FVector D = Way.GetSafeNormal2D(), A(GetActorLocation().X, GetActorLocation().Y, GetActorLocation().Z - 45);
	FHitResult H;
	return !GetWorld()->SweepSingleByObjectType(H, A, A + D * 115, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
												FCollisionShape::MakeSphere(24), FCollisionQueryParams(SCENE_QUERY_STAT(JfRoomTo), false, this));
}
void AJfFighter::Seen(bool bDeadly)
{
	AJfFighter* Near = nullptr;
	double Best = 900;
	for (TActorIterator<AJfFighter> It(GetWorld()); It; ++It)
	{
		const double D = FVector::Dist(It->GetActorLocation(), GetActorLocation());
		if (*It == this || !It->IsWhole() || D > 900) continue;
		It->Notice(GetActorLocation() + FVector(0, 0, 20), bDeadly ? 5.f : 2.6f);
		if (It->Voice) It->Voice->bMute = bDeadly;
		It->Face.Feel(TEXT("friend"));
		if (It->Voice) It->Voice->bMute = false;
		if (D < Best && It->Voice && It->Voice->Has(TEXT("fallen")))
		{
			Best = D;
			Near = *It;
		}
	}
	if (bDeadly && Near) Near->Voice->Speak(TEXT("fallen"), true, FMath::FRandRange(1.f, 1.8f));
}
void AJfFighter::Wound(const FVector& At, const FVector& Way, float Times)
{
	if (!bWhole) return;
	const FName Bone = BoneAt(At, false);
	const FString B = Bone.ToString();
	const bool bHead = B == TEXT("Head") || B == TEXT("Neck"),
			   bTrunk = B.StartsWith(TEXT("Spine")) || B == TEXT("Hips") || B.Contains(TEXT("Shoulder"));
	Stain(Bone, nullptr, INDEX_NONE, At, -Way, Times < .9f ? 2.4f : 4.4f);
	AJfSplash::At(this, At, -Way * 110 + FVector(0, 0, 45), .9f * Times + .2f);
	Suffer(Times * (bHead ? 110 : bTrunk ? 40 : 22), At, Way, B);
}
void AJfFighter::Suffer(float Much, const FVector& At, const FVector& Way, const FString& Where)
{
	if (!IsAlive()) return;
	const bool bWas = Hurt();
	const float Before = Health;
	Health -= Much;
	if (Before > 30 && Where != TEXT("Head") && Where != TEXT("Neck"))
		Health = FMath::Max(Health, 14.f); // no single wound in her trunk or a limb kills her. The next one does
	UE_LOG(LogTemp, Display, TEXT("JonF %s is hurt at %s, %.0f left"), *Who, *Where, Health);
	if (Health <= 0)
	{
		if (AJfGore* G = AJfGore::Of(this)) G->Cast(At, Way + FVector(0, 0, -.1), 20);
		bWhole ? Die(At, Way) : Perish(Way);
		return;
	}
	if (Mind) Mind->Hold(Hurt() && !bWas ? 2.5f : 1.2f);
	if (ClipLeft <= 0) PlayIdle();
	Face.Show(Face.Set ? Face.Set->Find(TEXT("Pain")) : 0, Much > 15 ? .9f : .6f);
	if (Voice && !Voice->Speak(TEXT("hit"), true, .05f)) Voice->Speak(TEXT("scream"), true, .05f);
}
void AJfFighter::Perish(const FVector& Way)
{
	bMaimed = false;
	bDead = true;
	const float Long = FMath::FRandRange(1.6f, 3.6f);
	Face.Fade(Long);
	if (Voice) Voice->Die(Long + 1);
	const FVector D = Body->GetComponentTransform().InverseTransformVectorNoScale(Way);
	for (AJfPiece* P : Pieces)
		if (IsValid(P) && P->Life)
		{
			P->Life->Gait.Begin(FVector2D(D.X, D.Y), true);
			if (bLegless)
			{
				P->Life->Gait.End = FJfGait::EEnd::Plank;
				P->Life->Gait.Span = Long;
				P->Life->Gait.Step = -1;
				P->Life->Gait.Pause = 99;
			}
		}
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Seen(true);
	UE_LOG(LogTemp, Display, TEXT("JonF %s bleeds out"), *Who);
}
void AJfFighter::Die(const FVector& At, const FVector& Way, const FString& Want)
{
	if (!bWhole || bDead) return;
	const bool bDown = Mind && Mind->Down();
	if (Mind) Mind->Hold(0);
	bDead = true;
	Plan.Reset();
	Body->bPauseAnims = false;
	Body->GlobalAnimRateScale = 1;
	Body->SetPlayRate(1);
	// from the front or the back, high or low: that decides how she falls
	const FVector D = Body->GetComponentTransform().InverseTransformVectorNoScale(Way),
				  L = Body->GetComponentTransform().InverseTransformPosition(At);
	const bool bHigh = L.Z > 112, bSide = FMath::Abs(D.X) > .72;
	TArray<FString> Can = bSide		 ? TArray<FString>{TEXT("Side"), TEXT("Side"), TEXT("Slump")}
						  : D.Y > .2 ? TArray<FString>{TEXT("Knees"), TEXT("Knees"), TEXT("Slump")}
						  : bHigh	 ? TArray<FString>{TEXT("Back"), TEXT("Back"), TEXT("Slump")}
									 : TArray<FString>{TEXT("Knees"), TEXT("Slump"), TEXT("Side")};
	const FTransform BT = Body->GetComponentTransform();
	auto Go = [&](double X, double Y) { return Room(BT.TransformVectorNoScale(FVector(X, Y, 0))); };
	const bool bAhead = Go(0, 1), bBehind = Go(0, -1), bBeside = Go(1, 0) && Go(-1, 0);
	Can.RemoveAll([&](const FString& N)
				  { return (N == TEXT("Knees") && !bAhead) || (N == TEXT("Back") && !bBehind) || (N == TEXT("Side") && !bBeside); });
	if (!Can.Num()) Can = {TEXT("Slump")}; // no room: she sinks down where she is
	if (const FString& W = Want.IsEmpty() ? WantDeath : Want; !W.IsEmpty()) Can = {W};
	UAnimSequence* Clip = nullptr;
	const FString Pick = Can[FMath::RandRange(0, Can.Num() - 1)];
	for (UAnimSequence* A : Deaths)
		if (A && A->GetName().EndsWith(Pick)) Clip = A;
	if (!Clip && Deaths.Num()) Clip = Deaths[FMath::RandRange(0, Deaths.Num() - 1)];
	if (Clip)
	{
		Blend(bDown ? .5f : .12f);
		Body->PlayAnimation(Clip, false);
		if (bDown) Body->SetPosition(2.2f, false); // she was on the floor or on a seat already
	}
	const float Long = Clip ? (bDown ? 1.6f : 2.7f) : 1.5f;
	Face.Fade(Long);
	if (Voice) Voice->Die(Long + 1);
	Capsule->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (AJfGore* G = AJfGore::Of(this))
		G->Pool([Me = TWeakObjectPtr<AJfFighter>(this)]
				{ return Me.IsValid() && Me->bDead ? Me->Body->GetBoneLocation(TEXT("Spine1")) : FVector::ZeroVector; }, bDown ? 1.f : 2.5f,
				FMath::FRandRange(40.f, 54.f));
	Seen(true);
	UE_LOG(LogTemp, Display, TEXT("JonF %s dies: %s"), *Who, Clip ? *Clip->GetName() : TEXT("no clip"));
}

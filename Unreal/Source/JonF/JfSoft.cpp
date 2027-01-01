#include "JfSoft.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/Actor.h"
#include "ReferenceSkeleton.h"

/** Shortens a vector smoothly, so it comes close to a limit and never passes it. */
static FVector JfSoftLimit(const FVector& V, float Most)
{
	const double L = V.Size();
	return L < 1e-6 ? V : V * (Most * FMath::Tanh(L / Most) / L);
}

// ------------------------------------------------------------------------------------------------ one soft part
float FJfSoftArea::Rate(const FJfSoftTune& T) const
{
	// a spring divided by size squared and a damper divided by size: twice as big wobbles half as fast and twice as long
	return 2 * PI * (bChest ? T.ChestSpeed : T.SeatSpeed) * FMath::Sqrt(FMath::Max(Spec.Firm, .1f)) / FMath::Clamp(Spec.Size, .5f, 2.5f);
}
float FJfSoftArea::Limit(const FJfSoftTune& T) const
{
	return (bChest ? T.ChestLimit : T.SeatLimit) * FMath::Clamp(Spec.Size, .6f, 1.6f);
}
void FJfSoftArea::Calm()
{
	Offset = Speed = BodySpeed = TouchTo = FVector::ZeroVector;
	TouchLeft = 0;
	Skip = 2;
}
void FJfSoftArea::Step(const FVector& Now, const FQuat& NewTurn, float Dt, const FJfSoftTune& T)
{
	Turn = NewTurn;
	const FVector Moved = Now - At;
	At = Now;
	if (Dt <= 0) return;
	Dt = FMath::Min(Dt, .1f);
	// how hard her body is speeding up or slowing down here. This covers steps, landings, turns and shoves alike
	FVector Jolt = FVector::ZeroVector;
	if (Skip > 0 || Moved.SizeSquared() > 60. * 60.)
		Skip = FMath::Max(0, Skip - 1);
	else
	{
		const FVector Before = BodySpeed;
		BodySpeed += (Moved / Dt - BodySpeed) * (1 - FMath::Exp(-Dt / T.Blur));
		Jolt = JfSoftLimit((BodySpeed - Before) / Dt, T.ShakeLimit);
	}
	const float W = Rate(T), K = W * W, Touch = FMath::Max(T.TouchSpeed, W * 1.5f);
	// she is sculpted standing, so only the change in gravity counts
	const FVector Pull = (Turn.UnrotateVector(FVector(0, 0, -981)) - GravityAtRest * 981) * T.Gravity - Turn.UnrotateVector(Jolt) * T.Shake;
	const int32 Steps = FMath::Max(1, FMath::CeilToInt(Dt / .004f)); // never more than 4 ms at once, so it is stable at any frame rate
	const float H = Dt / Steps;
	for (int32 i = 0; i < Steps; ++i)
	{
		FVector A;
		if (TouchLeft > 0)
		{
			A = (TouchTo - Offset) * (Touch * Touch) - Speed * (2 * Touch); // just enough damping not to wobble at all
			TouchLeft -= H;
		}
		else
			A = Pull - (Offset + Out * ((Offset | Out) * (T.OutStiff - 1)) + Side * ((Offset | Side) * (T.SideSoft - 1))) * K -
				Speed * (2 * T.Settle * W);
		Speed += A * H;
		Offset += Speed * H;
	}
	if (Offset.ContainsNaN() || Speed.ContainsNaN()) Calm();
}
void FJfSoftArea::Press(const FVector& To, float Seconds, const FJfSoftTune& T)
{
	// several touches at once add up, with the same smooth limit
	TouchTo = JfSoftLimit(TouchLeft > 0 ? TouchTo + To : To, Limit(T));
	TouchLeft = FMath::Max(TouchLeft, Seconds);
}
void FJfSoftArea::AddSpeed(const FVector& V, const FJfSoftTune& T)
{
	Speed = JfSoftLimit(Speed + V, T.KickLimit * Rate(T) * Limit(T));
}
FVector FJfSoftArea::Shown(const FJfSoftTune& T) const
{
	return JfSoftLimit(Offset, Limit(T));
}
void FJfSoftArea::Shape(const FJfSoftTune& T, FVector& Shift, FQuat& Swing, float& Long, float& Wide) const
{
	const FVector D = Shown(T);
	const float Reach = FMath::Max(Spec.Reach, 1.f), Away = D | Out;
	const FVector Across = D - Out * Away;
	Shift = Across * T.Slide;
	Swing = FQuat::FindBetweenNormals(Out, (Out * Reach + Across * (1 - T.Slide)).GetSafeNormal());
	const float Stretch = (Away - (D | Up) * T.Sag) / Reach + .3f * Across.SizeSquared() / (Reach * Reach);
	Long = 1 + T.StretchLimit * FMath::Tanh(Stretch / T.StretchLimit);
	// Longer is slimmer, shorter is wider, so the volume never changes. The plain rule is width x width x length, but the ribs behind her do not move
	// with it. So Narrow, Lift and Aside are measured on her own skin, see areas() in soft_spring.py
	Wide = FMath::Pow(Long, -Spec.Narrow) * FMath::Exp(-Spec.Lift * (float)(D | Up) - Spec.Aside * (float)(D | Side));
}

// ------------------------------------------------------------------------------------------------ the body
void UJfSoftMesh::Setup(const TArray<FJfSoftSpec>& Specs)
{
	Areas.Reset();
	const USkeletalMesh* Mesh = GetSkeletalMeshAsset();
	if (!Mesh) return;
	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	const TArray<FTransform>& Pose = Skeleton.GetRefBonePose();
	auto RestOf = [&](int32 i)
	{
		FTransform T;
		for (; i != INDEX_NONE; i = Skeleton.GetParentIndex(i)) T = T * Pose[i];
		return T;
	};
	Neck = Skeleton.FindBoneIndex(TEXT("Neck"));
	Head = Skeleton.FindBoneIndex(TEXT("Head"));
	NeckTree.Reset();
	HeadTree.Reset();
	bNodded = false;
	if (Head != INDEX_NONE) HeadRest = HeadRaw = RestOf(Head);
	for (int32 i = 0; i < Skeleton.GetNum(); ++i)
		for (int32 k = i; k != INDEX_NONE; k = Skeleton.GetParentIndex(k))
		{
			if (k == Head) HeadTree.Add(i);
			if (k == Neck) NeckTree.Add(i);
		}
	static const TCHAR* Names[] = {TEXT("Jiggle_Bust_L"), TEXT("Jiggle_Bust_R"), TEXT("Jiggle_Glute_L"), TEXT("Jiggle_Glute_R")};
	int32 Listed = 0;
	for (int32 n = 0; n < 4; ++n)
	{
		FJfSoftArea A;
		A.bChest = n < 2;
		A.Spec.Bone = Names[n];
		A.Spec.Reach = A.bChest ? 8.f : 6.5f;
		for (const FJfSoftSpec& S : Specs)
			if (S.Bone == Names[n])
			{
				A.Spec = S;
				++Listed;
			}
		A.Bone = Skeleton.FindBoneIndex(FName(Names[n]));
		if (A.Bone == INDEX_NONE) continue;
		A.Parent = Skeleton.GetParentIndex(A.Bone);
		if (A.Parent == INDEX_NONE) continue;
		A.Rest = Pose[A.Bone];
		const FTransform Bone = RestOf(A.Bone), Parent = RestOf(A.Parent);
		// She faces +Y in the space of her mesh. The soft bone points out of the body, so its axis that comes closest to that is the long one.
		// This way it does not matter how the import turned the bone.
		const FVector Guess = FVector(0, A.bChest ? 1 : -1, -.25).GetSafeNormal();
		double Best = 0;
		FVector Out = Guess;
		for (int32 k = 0; k < 3; ++k)
		{
			const FVector Axis = Bone.GetRotation().RotateVector(FVector(k == 0 ? 1. : 0., k == 1 ? 1. : 0., k == 2 ? 1. : 0.));
			if (FMath::Abs(Axis | Guess) <= FMath::Abs(Best)) continue;
			Best = Axis | Guess;
			A.LongAxis = k;
			Out = Best > 0 ? Axis : -Axis;
		}
		if (FMath::Abs(Best) < .7)
			UE_LOG(LogTemp, Warning, TEXT("JonF soft: %s does not point out of the body (%.2f), so it may stretch the wrong way"), Names[n], Best);
		const FQuat P = Parent.GetRotation();
		A.Middle = Parent.InverseTransformPosition(Bone.GetLocation() + Out * A.Spec.Reach);
		A.Out = P.UnrotateVector(Out);
		A.Up = P.UnrotateVector((FVector::UpVector - Out * Out.Z).GetSafeNormal());
		A.Side = A.Up ^ A.Out; // the same way as in soft_spring.py, which is right-handed
		A.GravityAtRest = P.UnrotateVector(FVector(0, 0, -1));
		Areas.Add(A);
	}
	for (int32 i = 0; i < Areas.Num(); ++i)
		for (int32 k = 0; k < Areas.Num(); ++k)
			if (i != k && Areas[i].bChest == Areas[k].bChest) Areas[i].Twin = k;
	UE_LOG(LogTemp, Display, TEXT("JonF soft: %d parts on %s, %d with a size from the parts list"), Areas.Num(), *Mesh->GetName(), Listed);
	for (const FJfSoftArea& A : Areas)
		UE_LOG(LogTemp, Display, TEXT("JonF soft: %s size %.2f firm %.2f reach %.1f cm, %.1f wobbles per second"), *A.Spec.Bone, A.Spec.Size,
			   A.Spec.Firm, A.Spec.Reach, A.Rate(Tune) / (2 * PI));
}
void UJfSoftMesh::Calm()
{
	for (FJfSoftArea& A : Areas) A.Calm();
}
void UJfSoftMesh::NewClip()
{
	for (FJfSoftArea& A : Areas) A.Skip = FMath::Max(A.Skip, 1);
}
void UJfSoftMesh::Middles(TArray<FVector>& At, TArray<float>& Radius) const
{
	for (const FJfSoftArea& A : Areas)
	{
		At.Add(A.At);
		Radius.Add(A.Spec.Reach);
	}
}
void UJfSoftMesh::Record(const FString& What, float Seconds)
{
	LogWhat = What;
	LogLeft = Seconds;
	LogTime = 0;
	LogFrame = 0;
}
float UJfSoftMesh::Near(const FJfSoftArea& A, const FVector& At, float Radius) const
{
	return FMath::Exp(-FVector::DistSquared(At, A.At) / FMath::Square((Radius + A.Spec.Reach) * .5f));
}
FVector UJfSoftMesh::PushAll(const FVector& At, const FVector& Push, float Radius, float Seconds, bool bKnock)
{
	TArray<float> Share;
	for (const FJfSoftArea& A : Areas) Share.Add(Near(A, At, Radius));
	FVector Most = FVector::ZeroVector;
	for (int32 i = 0; i < Areas.Num(); ++i)
	{
		FJfSoftArea& A = Areas[i];
		const float Other = A.Twin == INDEX_NONE ? 0 : Share[A.Twin] * Tune.Pair;
		if (FMath::Max(Share[i], Other) < .02f) continue;
		const FVector P = A.Turn.UnrotateVector(Push);
		// a push of so many cm is worth the speed that would carry the part that far
		const float ToSpeed = bKnock ? 1.f : A.Rate(Tune) * Tune.Give;
		FVector V = P * (Other * ToSpeed);
		if (A.Twin != INDEX_NONE)
			V += (A.Middle - Areas[A.Twin].Middle).GetSafeNormal() * (P.Size() * FMath::Max(Share[i], Other) * ToSpeed * Tune.Outward);
		if (bKnock)
			V += P * Share[i];
		else if (Share[i] >= .02f)
		{
			A.Press(P * (Share[i] * Tune.Give), Seconds, Tune);
			const FVector Moved = A.Turn.RotateVector(JfSoftLimit(P * (Share[i] * Tune.Give), A.Limit(Tune)));
			if (Moved.SizeSquared() > Most.SizeSquared()) Most = Moved;
		}
		A.AddSpeed(V, Tune);
	}
	return Most;
}
FVector UJfSoftMesh::Hit(const FVector& At, const FVector& Push, float Radius)
{
	return bLive ? PushAll(At, Push, Radius, Tune.Hold, false) : FVector::ZeroVector;
}
void UJfSoftMesh::Press(const FVector& At, const FVector& Push, float Radius)
{
	for (FJfSoftArea& A : Areas)
	{
		const float S = Near(A, At, Radius);
		if (S < .02f) continue;
		if (A.TouchFrame != GFrameCounter) A.TouchLeft = 0; // touches in one frame add up, the ones of the frame before are over
		A.TouchFrame = GFrameCounter;
		A.Press(A.Turn.UnrotateVector(Push) * (S * Tune.Give), .07f, Tune);
	}
}
void UJfSoftMesh::Kick(const FVector& At, const FVector& V, float Radius)
{
	PushAll(At, V, Radius, 0, true);
}
void UJfSoftMesh::Move(TArray<FTransform>& Pose)
{
	const FTransform& World = GetComponentTransform();
	const float Dt = Pending;
	Pending = 0;
	const bool bLog = LogLeft > 0 && Dt > 0 && LogFrame++ % 2 == 0;
	FString Line;
	for (FJfSoftArea& A : Areas)
	{
		if (!Pose.IsValidIndex(A.Bone) || !Pose.IsValidIndex(A.Parent)) continue;
		const FTransform& Parent = Pose[A.Parent];
		const FQuat P = Parent.GetRotation();
		A.Step(World.TransformPosition(Parent.TransformPosition(A.Middle)), World.GetRotation() * P, Dt, Tune);
		FVector Shift;
		FQuat Swing;
		float Long, Wide;
		A.Shape(Tune, Shift, Swing, Long, Wide);
		// Starts from the sculpted place and not from the clip. So movement baked in a clip never adds to this, and doing it twice changes nothing.
		FTransform B = A.Rest * Parent;
		B.SetRotation((P * Swing * P.Inverse() * B.GetRotation()).GetNormalized());
		B.SetTranslation(B.GetTranslation() + P.RotateVector(Shift));
		FVector S(Wide, Wide, Wide);
		S[A.LongAxis] = Long;
		B.SetScale3D(B.GetScale3D() * S);
		Pose[A.Bone] = B;
		if (bLog)
		{
			const FVector D = A.Shown(Tune);
			Line +=
				FString::Printf(TEXT(" | %s up %.2f out %.2f side %.2f long %.3f"), *A.Spec.Bone.RightChop(7), D | A.Up, D | A.Out, D | A.Side, Long);
		}
	}
	if (LogLeft > 0)
	{
		if (bLog) UE_LOG(LogTemp, Display, TEXT("JonF soft %s %s t %.3f%s"), *GetNameSafe(GetOwner()), *LogWhat, LogTime, *Line);
		LogTime += Dt;
		LogLeft -= Dt;
	}
}
void UJfSoftMesh::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Function)
{
	FadeDt += Dt;
	Pending += Dt; // used up when the new pose is ready, which may be a little later
	Super::TickComponent(Dt, Type, Function);
}
void UJfSoftMesh::Nod(TArray<FTransform>& Pose)
{
	if (Head == INDEX_NONE || Neck == INDEX_NONE || !Pose.IsValidIndex(NeckTree.Last())) return;
	if (bNodded && Pose[Head].Equals(HeadAfter, 1e-3)) // no new pose since the last time, so this one is already turned: put it back first
		for (int32 i = 0; i < NeckTree.Num(); ++i) Pose[NeckTree[i]] = Saved[i];
	Saved.SetNum(NeckTree.Num());
	for (int32 i = 0; i < NeckTree.Num(); ++i) Saved[i] = Pose[NeckTree[i]];
	HeadRaw = Pose[Head];
	bNodded = HeadTurn.SizeSquared() > .001;
	if (!bNodded) return;
	// she faces +Y at rest, with +X to her left
	const FQuat From = HeadRaw.GetRotation() * HeadRest.GetRotation().Inverse();
	const FVector Ahead = From.RotateVector(FVector(0, 1, 0)), Left = From.RotateVector(FVector(1, 0, 0)), Up = From.RotateVector(FVector(0, 0, 1));
	const double Y = FMath::DegreesToRadians(HeadTurn.X), P = FMath::DegreesToRadians(HeadTurn.Y);
	const FVector Side = Ahead * FMath::Cos(Y) + Left * FMath::Sin(Y);
	const FQuat All = FQuat::FindBetweenNormals(Side, Side * FMath::Cos(P) + Up * FMath::Sin(P)) * FQuat::FindBetweenNormals(Ahead, Side);
	const FQuat Low = FQuat::Slerp(FQuat::Identity, All, .35), High = All * Low.Inverse();
	auto Turn = [&](const TArray<int32>& Tree, int32 Root, const FQuat& Q)
	{
		const FVector Mid = Pose[Root].GetLocation();
		for (int32 i : Tree)
		{
			Pose[i].SetLocation(Mid + Q.RotateVector(Pose[i].GetLocation() - Mid));
			Pose[i].SetRotation((Q * Pose[i].GetRotation()).GetNormalized());
		}
	};
	Turn(NeckTree, Neck, Low);
	Turn(HeadTree, Head, High);
	HeadAfter = Pose[Head];
}
void UJfSoftMesh::Fade(float Seconds)
{
	FadeLeft = FadeAll = FadeDt = 0;
	if (Seconds <= 0 || Base.IsEmpty()) return;
	FadeFrom.SetNum(Base.Num());
	const FReferenceSkeleton& R = GetSkeletalMeshAsset()->GetRefSkeleton();
	for (int32 i = 0; i < Base.Num(); ++i)
	{
		const int32 P = R.GetParentIndex(i);
		FadeFrom[i] = P == INDEX_NONE ? Base[i] : Base[i].GetRelativeTransform(Base[P]);
	}
	FadeLeft = FadeAll = Seconds;
}
void UJfSoftMesh::Mix(TArray<FTransform>& Pose)
{
	FadeLeft -= FadeDt;
	FadeDt = 0;
	if (FadeLeft <= 0 || FadeFrom.Num() != Pose.Num() || !GetSkeletalMeshAsset()) return;
	const FReferenceSkeleton& R = GetSkeletalMeshAsset()->GetRefSkeleton();
	const float K = FMath::SmoothStep(0.f, 1.f, 1 - FadeLeft / FadeAll);
	const TArray<FTransform> New = Pose;
	for (int32 i = 0; i < Pose.Num(); ++i) // parents come before their children
	{
		const int32 P = R.GetParentIndex(i);
		FTransform L = P == INDEX_NONE ? New[i] : New[i].GetRelativeTransform(New[P]);
		L.SetRotation(FQuat::Slerp(FadeFrom[i].GetRotation(), L.GetRotation(), K).GetNormalized());
		L.SetTranslation(FMath::Lerp(FadeFrom[i].GetTranslation(), L.GetTranslation(), K));
		Pose[i] = P == INDEX_NONE ? L : L * Pose[P];
	}
}
void UJfSoftMesh::FinalizeBoneTransform()
{
	TArray<FTransform>& Pose = GetEditableComponentSpaceTransforms();
	bool bSame = Shown.Num() == Pose.Num() && Pose.Num() > 0;
	for (int32 i = 0; i < Pose.Num() && bSame; i += 7) bSame = Pose[i].Equals(Shown[i], 1e-5);
	if (bSame && Raw.Num() == Pose.Num())
		Pose = Raw;
	else
		Raw = Pose;
	if (FadeLeft > 0) Mix(Pose);
	Base = Pose; // her own pose, without the turned head and the swinging parts
#if !JF_SOFT_LATE
	if (bLive && Areas.Num()) Move(Pose);
#endif
	bNodded = false; // this pose was never turned
	Nod(Pose);
	Shown = Pose;
	Super::FinalizeBoneTransform();
}
void UJfSoftMesh::MoveLate()
{
#if JF_SOFT_LATE
	if (!bLive || !Areas.Num()) return;
	Move(const_cast<TArray<FTransform>&>(GetComponentSpaceTransforms()));
	MarkRenderDynamicDataDirty();
#endif
}

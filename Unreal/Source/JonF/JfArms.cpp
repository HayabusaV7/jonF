#include "JfArms.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"

// numbers shared with Tools/weapons/grip.py
static const FVector JfShoulder[2] = {FVector(-7, 20, -27), FVector(-7, -20, -27)};
static const FVector JfElbow[2] = {FVector(8, 30, -45), FVector(8, -30, -45)};
static const FVector JfPole[2] = {FVector(-.35, .62, -1), FVector(-.35, -.62, -1)};
static constexpr double JfWrist = 42, JfSlantMin = 12, JfSlantMax = 62, JfStraight = .985, JfFist = 1.16;
static const float JfHoldAs[5] = {.96f, 1.f, 1.04f, 1.10f, 1.05f};
static const double JfRelax[4] = {.72, .95, 1.15, 1.30};

FJfTurn FJfTurn::Around(const FVector& K, double A)
{
	const double S = FMath::Sin(A), V = 1 - FMath::Cos(A);
	FJfTurn O;
	for (int32 i = 0; i < 3; ++i)
	{
		const FVector E(i == 0, i == 1, i == 2);
		const FVector KE = K ^ E;
		O.C[i] = E + KE * S + (K ^ KE) * V;
	}
	return O;
}
FJfTurn FJfTurn::Arc(const FVector& InA, const FVector& InB)
{
	const FVector A = InA.GetSafeNormal(), B = InB.GetSafeNormal(), X = A ^ B;
	const double S = X.Size();
	return S < 1e-8 ? FJfTurn() : Around(X / S, FMath::Atan2(S, A | B));
}
FQuat FJfTurn::Quat() const
{
	// rows m[r][c]: C[c][r]
	const double m00 = C[0].X, m11 = C[1].Y, m22 = C[2].Z, t = m00 + m11 + m22;
	double x, y, z, w;
	if (t > 0)
	{
		const double s = FMath::Sqrt(t + 1) * 2;
		w = s / 4;
		x = (C[1].Z - C[2].Y) / s;
		y = (C[2].X - C[0].Z) / s;
		z = (C[0].Y - C[1].X) / s;
	}
	else if (m00 > m11 && m00 > m22)
	{
		const double s = FMath::Sqrt(1 + m00 - m11 - m22) * 2;
		w = (C[1].Z - C[2].Y) / s;
		x = s / 4;
		y = (C[1].X + C[0].Y) / s;
		z = (C[2].X + C[0].Z) / s;
	}
	else if (m11 > m22)
	{
		const double s = FMath::Sqrt(1 + m11 - m00 - m22) * 2;
		w = (C[2].X - C[0].Z) / s;
		x = (C[1].X + C[0].Y) / s;
		y = s / 4;
		z = (C[2].Y + C[1].Z) / s;
	}
	else
	{
		const double s = FMath::Sqrt(1 + m22 - m00 - m11) * 2;
		w = (C[0].Y - C[1].X) / s;
		x = (C[2].X + C[0].Z) / s;
		y = (C[2].Y + C[1].Z) / s;
		z = s / 4;
	}
	return FQuat(x, y, z, w).GetNormalized();
}
static FJfTurn JfFrame(const FVector& A, const FVector& B)
{
	const FVector a = A.GetSafeNormal(), b = (B - a * (B | a)).GetSafeNormal();
	return {{a, b, a ^ b}};
}
/** Mesh space is mirrored in Y and counts in cm. */
static FVector JfMirror(const FVector& V)
{
	return FVector(V.X, -V.Y, V.Z);
}
bool UJfArms::Load()
{
	USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/JonF/Weapons/Arms/SK_Jon_Arms.SK_Jon_Arms"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	if (!M) return false;
	SetSkinnedAssetAndUpdate(M);
	const FReferenceSkeleton& R = M->GetRefSkeleton();
	Ref.Reset();
	Rest.Reset();
	Parent.Reset();
	for (int32 i = 0; i < R.GetNum(); ++i)
	{
		const int32 P = R.GetParentIndex(i);
		Parent.Add(P);
		Ref.Add(P == INDEX_NONE ? R.GetRefBonePose()[i] : R.GetRefBonePose()[i] * Ref[P]);
		Rest.Add(JfMirror(Ref[i].GetLocation()) / 100);
	}
	static const TCHAR* Names[] = {TEXT("Index"), TEXT("Middle"), TEXT("Ring"), TEXT("Pinky"), TEXT("Thumb")};
	for (int32 s = 0; s < 2; ++s)
	{
		const FString S = s ? TEXT("Left") : TEXT("Right");
		FHand& H = Hands[s];
		auto Find = [&](const FString& N) { return R.FindBoneIndex(*(S + N)); };
		H.Arm = Find(TEXT("Arm"));
		H.ForeArm = Find(TEXT("ForeArm"));
		H.Hand = Find(TEXT("Hand"));
		for (int32 k = 0; k < 2; ++k) H.Twist[k] = Find(FString::Printf(TEXT("ForeArmTwist%d"), k + 1));
		bool bAll = H.Arm >= 0 && H.ForeArm >= 0 && H.Hand >= 0 && H.Twist[0] >= 0 && H.Twist[1] >= 0;
		for (int32 f = 0; f < 5; ++f)
			for (int32 k = 0; k < 3; ++k) bAll &= (H.Finger[f][k] = Find(FString::Printf(TEXT("Hand%s%d"), Names[f], k + 1))) >= 0;
		if (!bAll)
		{
			UE_LOG(LogTemp, Error, TEXT("JonF arms: bones are missing on the %s side"), *S);
			return false;
		}
		const double Sg = H.Sg = s ? 1 : -1;
		const FVector W = Rest[H.Hand];
		H.Fore = (W - Rest[H.ForeArm]).GetSafeNormal();
		H.Along = (Rest[H.Finger[1][0]] - W).GetSafeNormal();
		const FVector Th = Rest[H.Finger[0][0]] - Rest[H.Finger[3][0]];
		H.Palm = ((H.Along ^ Th) * Sg).GetSafeNormal();
		H.Thumb = (H.Palm ^ H.Along).GetSafeNormal() * Sg;
		const FVector T = (Rest[H.Finger[4][2]] - Rest[H.Finger[4][0]]).GetSafeNormal(), To = H.Palm * .55 - H.Thumb * .85;
		H.ThumbAxis = (T ^ (To - T * (To | T))).GetSafeNormal();
		H.CurlAxis = (H.Along ^ H.Palm).GetSafeNormal();
		// where a grip runs through the closed fist
		FVector A = FVector::ZeroVector, B = FVector::ZeroVector;
		for (int32 f = 0; f < 3; ++f)
		{
			FVector P = Rest[H.Finger[f][0]];
			FJfTurn D = Bent(H, f, 0, JfHoldAs[f] * JfFist);
			const FVector P2 = P + D * (Rest[H.Finger[f][1]] - Rest[H.Finger[f][0]]);
			D = D * Bent(H, f, 1, JfHoldAs[f] * JfFist);
			const FVector P3 = P2 + D * (Rest[H.Finger[f][2]] - Rest[H.Finger[f][1]]);
			A += (P2 + P3) / 6;
			B += P / 3;
		}
		H.Middle = A * .5 + (B - H.Along * .030) * .5 - W;
	}
	// which axis of the upper arm bone runs along it
	const FVector L = Ref[Hands[0].Arm].GetRotation().UnrotateVector(JfMirror(Rest[Hands[0].ForeArm] - Rest[Hands[0].Arm])).GetSafeNormal().GetAbs();
	LongAxis = L.X > L.Y && L.X > L.Z ? 0 : L.Y > L.Z ? 1 : 2;
	bReady = true;
	return true;
}
FJfTurn UJfArms::Bent(const FHand& H, int32 F, int32 Joint, float Curl) const
{
	if (F == 4)
	{
		static const double K[3] = {.10, .42, .50};
		return FJfTurn::Around(H.ThumbAxis, Curl * K[Joint] + .04);
	}
	static const double K[3] = {.80, 1., .70};
	const double k = JfRelax[F], q = FMath::Clamp(Curl / 1.2, 0., 1.);
	return FJfTurn::Around(H.CurlAxis, Curl * (k + (1 - k) * q) * K[Joint]);
}
FJfHandPose UJfArms::Holding(int32 Side, const FVector& Grip, const FVector& Blade, const FVector& Edge, float Down) const
{
	FJfHandPose O;
	if (!bReady) return O;
	const FHand& H = Hands[Side];
	const FVector G = Place(Grip), b = Way(Blade).GetSafeNormal(), e0 = Way(Edge), e = (e0 - b * (e0 | b)).GetSafeNormal();
	const FVector f = (G - Place(JfElbow[Side])).GetSafeNormal();
	const double a = FMath::Clamp(FMath::Atan2(f | b, FMath::Max(f | e, .05)), FMath::DegreesToRadians(JfSlantMin), FMath::DegreesToRadians(JfSlantMax));
	const FVector Al = e * FMath::Cos(a) + b * FMath::Sin(a), Th = b * FMath::Cos(a) - e * FMath::Sin(a), R = H.Along ^ H.Thumb;
	O.Turn = FJfTurn{{Al, Th, Al ^ Th}} * FJfTurn{{H.Along, H.Thumb, R}}.T();
	O.Wrist = G - b * (Down / 100) - O.Turn * H.Middle;
	for (int32 i = 0; i < 5; ++i) O.Curl[i] = JfHoldAs[i] * JfFist;
	return O;
}
FJfHandPose UJfArms::Empty(int32 Side, const FVector& Palm, const FVector& Fingers, const FVector& PalmWay, float Close) const
{
	FJfHandPose O;
	if (!bReady) return O;
	const FHand& H = Hands[Side];
	O.Turn = JfFrame(Way(Fingers), Way(PalmWay)) * JfFrame(H.Along, H.Palm).T();
	O.Wrist = Place(Palm) - O.Turn * (H.Along * .085 + H.Palm * .02);
	static const float Open[5] = {.16f, .20f, .26f, .32f, .10f};
	for (int32 i = 0; i < 5; ++i) O.Curl[i] = FMath::Lerp(Open[i], i == 4 ? 1.1f : 1.12f, Close);
	return O;
}
FTransform UJfArms::Put(int32 Bone, const FJfTurn& T, const FVector& P) const
{
	const FQuat Q = T.Quat();
	return FTransform(FQuat(-Q.X, Q.Y, -Q.Z, Q.W) * Ref[Bone].GetRotation(), JfMirror(P) * 100, Ref[Bone].GetScale3D());
}
void UJfArms::One(int32 Side, const FJfHandPose& Want, TArray<FTransform>& Out) const
{
	const FHand& H = Hands[Side];
	const FVector A0 = Rest[H.Arm], E0 = Rest[H.ForeArm], W0 = Rest[H.Hand], W = Want.Wrist, S = Place(JfShoulder[Side]);
	const double L1 = (E0 - A0).Size(), L2 = (W0 - E0).Size(), Most = (L1 + L2) * JfStraight;
	FVector A = S, V = W - A;
	double D = V.Size();
	if (D > Most)
	{
		A += V.GetSafeNormal() * (D - Most);
		D = Most;
	}
	const FVector U = V.GetSafeNormal(), Pole = Way(JfPole[Side]), P = (Pole - U * (Pole | U)).GetSafeNormal();
	const double C = FMath::Clamp((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D), -1., 1.);
	FVector E = A + U * (L1 * C) + P * (L1 * FMath::Sqrt(1 - C * C));
	// a wrist never bends too far: then the elbow moves instead
	const FVector Al = (Want.Turn * H.Along).GetSafeNormal(), F = (W - E).GetSafeNormal();
	if (FMath::Acos(FMath::Clamp(F | Al, -1., 1.)) > FMath::DegreesToRadians(JfWrist))
		E = W - (FJfTurn::Around((Al ^ F).GetSafeNormal(), FMath::DegreesToRadians(JfWrist)) * Al) * L2;
	A = S; // the shoulder stays out of sight, and the sleeve is long enough for that
	const FVector Pl0 = (E0 - A0) ^ FVector(0, -1, 0);
	FVector Pl = (E - A) ^ (W - E);
	if (Pl.Size() < 1e-6) Pl = FVector(1, 0, 0);
	const FJfTurn Da = JfFrame(E - A, Pl) * JfFrame(E0 - A0, Pl0).T(), Df = FJfTurn::Arc(Da * (W0 - E0), W - E) * Da;
	// how far the hand is turned around the forearm
	const FVector Ax = (Df * H.Fore).GetSafeNormal();
	const FJfTurn Sw = FJfTurn::Arc(Ax, Want.Turn * H.Fore), Tw = Sw.T() * Want.Turn * Df.T();
	const double Turned = FMath::Atan2(Ax | FVector(Tw.C[1].Z - Tw.C[2].Y, Tw.C[2].X - Tw.C[0].Z, Tw.C[0].Y - Tw.C[1].X), Tw.Trace() - 1);
	FTransform Up = Put(H.Arm, Da, A);
	FVector Long(1);
	Long[LongAxis] = (E - A).Size() / L1;
	Up.SetScale3D(Up.GetScale3D() * Long);
	Out[H.Arm] = Up;
	Out[H.ForeArm] = Put(H.ForeArm, Df, E);
	for (int32 k = 0; k < 2; ++k) Out[H.Twist[k]] = Put(H.Twist[k], FJfTurn::Around(Ax, Turned * (k + 1) / 2) * Df, E + Df * (Rest[H.Twist[k]] - E0));
	Out[H.Hand] = Put(H.Hand, Want.Turn, W);
	for (int32 f = 0; f < 5; ++f)
	{
		FJfTurn T = Want.Turn;
		FVector At = W;
		int32 From = H.Hand;
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 B = H.Finger[f][k];
			At += T * (Rest[B] - Rest[From]);
			T = T * Bent(H, f, k, Want.Curl[f]);
			Out[B] = Put(B, T, At);
			From = B;
		}
	}
}
void UJfArms::Solve(const FJfHandPose& Right, const FJfHandPose& Left)
{
	if (!bReady || BoneSpaceTransforms.Num() != Ref.Num()) return;
	TArray<FTransform> Out = Ref;
	One(0, Right, Out);
	One(1, Left, Out);
	for (int32 i = 0; i < Out.Num(); ++i) BoneSpaceTransforms[i] = Parent[i] == INDEX_NONE ? Out[i] : Out[i].GetRelativeTransform(Out[Parent[i]]);
	MarkRefreshTransformDirty();
	RefreshBoneTransforms();
}

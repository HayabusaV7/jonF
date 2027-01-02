#include "JfLife.h"
#include "Async/Async.h"
#include "Async/ParallelFor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
	float Soft_(float a, float b, float x)
	{
		const float t = FMath::Clamp((x - a) / (b - a), 0.f, 1.f);
		return t * t * (3 - 2 * t);
	}
	enum ERole : uint8 // what a bone hangs on
	{
		Upper,
		ThighL,
		ShinL,
		FootL,
		ArmL,
		ForeL,
		ThighR,
		ShinR,
		FootR,
		ArmR,
		ForeR,
		Roles
	};
	const TCHAR* RoleBone[] = {TEXT("Hips"),	   TEXT("LeftUpLeg"), TEXT("LeftLeg"),	 TEXT("LeftFoot"), TEXT("LeftArm"),		TEXT("LeftForeArm"),
							   TEXT("RightUpLeg"), TEXT("RightLeg"),  TEXT("RightFoot"), TEXT("RightArm"), TEXT("RightForeArm")};
	/** A turn around From that also carries From to To. */
	FTransform Carry(const FQuat& Q, const FVector& From, const FVector& To)
	{
		return FTransform(Q, To - Q.RotateVector(From));
	}
} // namespace

void FJfGait::Begin(const FVector2D& Push, bool bDeadly)
{
	*this = FJfGait();
	Foot[0] = Foot[1] = From = To = FVector2D::ZeroVector;
	bEndless = !bDeadly;
	Span = FMath::FRandRange(1.f, 4.f);
	Phase = FMath::FRandRange(0.f, 6.28f);
	Leg = FMath::RandBool() ? 1 : 0;
	const FVector2D Any(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-.4f, 1.f));
	Way = (Push.GetSafeNormal() * .8f + Any).GetSafeNormal();
	if (Way.IsNearlyZero()) Way = FVector2D(0, 1);
	const float Die = FMath::FRand();
	End = Die < .34f ? EEnd::Knees : Die < .60f ? EEnd::OneKnee : Die < .76f ? EEnd::Plank : EEnd::Back;
	Twist = FMath::FRandRange(-22.f, 22.f);
	Hold = FMath::FRandRange(.35f, 1.1f);
	Tip = FVector2D(Way.X * .6f, FMath::Abs(Way.Y) + .5f);						  // off her knees she goes forward
	if (FMath::FRand() < .35f) Tip = FVector2D(FMath::RandBool() ? 1 : -1, .25f); // or to the side
	if (End == EEnd::Plank)
	{
		Span = FMath::FRandRange(.5f, 1.6f);
		Tip = Way;
	}
	if (End == EEnd::Back)
	{
		Span = FMath::FRandRange(1.3f, 2.6f);
		Way = FVector2D(FMath::FRandRange(-.35f, .35f), -1).GetSafeNormal();
		Tip = Way;
	}
}
float FJfGait::Speed() const
{
	return bEndless ? 1.f : FMath::Lerp(1.f, .2f, Soft_(.3f, 1.f, Age / Span));
}
bool FJfGait::Go(float Dt)
{
	Age += Dt;
	if (bEndless) return false;
	const float a = Age / Span;
	if (a > (End == EEnd::Back ? .12f : .38f) && Fall <= 0) // small steps to catch her balance, each a bit wilder than the last
	{
		if (Step < 0 && (Pause -= Dt) <= 0 && Span - Age > .20f)
		{
			Step = 0;
			From = Foot[Leg];
			const bool bBack = End == EEnd::Back;
			const float Turn = bBack ? FMath::FRandRange(-16.f, 16.f) : FMath::FRandRange(-50.f, 50.f),
						Long = FMath::Lerp(bBack ? 16.f : 10.f, bBack ? 30.f : 23.f, a);
			Way = Way.GetRotated(Turn);
			To = Foot[1 - Leg] + Way * Long;
		}
	}
	if (Step >= 0)
	{
		Step += Dt / .30f;
		Foot[Leg] = FMath::Lerp(From, To, Soft_(0, 1, Step));
		if (Step >= 1)
		{
			Step = -1;
			Leg = 1 - Leg;
			Pause = FMath::FRandRange(.05f, .22f);
		}
	}
	// her weight follows her feet a moment late
	Hip += ((Foot[0] + Foot[1]) * .5f - Hip) * FMath::Min(1.f, Dt * 7);
	if (!OnKnees()) return a >= 1 && Step < 0;
	if (a >= 1 && Step < 0) Fall = FMath::Min(1.f, Fall + Dt / .52f);
	if (End == EEnd::OneKnee && Fall >= 1 && (Hold -= Dt) <= 0) Fall2 = FMath::Min(1.f, Fall2 + Dt / .30f);
	if (Fall >= 1 && (End == EEnd::Knees || Fall2 >= 1)) Rest_ += Dt;
	return Rest_ > .10f;
}

bool FJfLife::Begin(USkeletalMeshComponent* Body, const TSharedPtr<FJfShape>& In, const TArray<FJfBone>& InBones, const TArray<FMatrix44f>& AtCut)
{
	Shape = In;
	Rested = InBones;
	const FJfMesh& M = Shape->Mesh;
	const FReferenceSkeleton* Sk = Body && Body->GetSkeletalMeshAsset() ? &Body->GetSkeletalMeshAsset()->GetRefSkeleton() : nullptr;
	if (!Sk || M.Src.Num() != M.Num()) return false;
	Role.SetNumZeroed(Sk->GetNum());
	for (int32 b = 0; b < Role.Num(); ++b)
	{
		const int32 Up = Sk->GetParentIndex(b);
		Role[b] = Up >= 0 ? Role[Up] : (uint8)Upper;
		for (uint8 r = 1; r < Roles; ++r)
			if (Sk->GetBoneName(b) == FName(RoleBone[r])) Role[b] = r;
	}
	Turn.Init(FTransform::Identity, Roles);
	// points that were made to close a hole know no place on her. They go with their closest neighbor
	TArray<FJfMix> Mix = M.Src;
	Off.Init(FVector3f::ZeroVector, M.Num());
	TArray<int32> Lost, Known;
	for (int32 i = 0; i < M.Num(); ++i) (Mix[i].At[0] < 0 ? Lost : Known).Add(i);
	if (!Known.Num()) return false;
	const int32 Skip = FMath::Max(1, Known.Num() / 6000);
	ParallelFor(Lost.Num(),
				[&](int32 k)
				{
					const int32 i = Lost[k];
					int32 B = Known[0];
					for (int32 q = 0; q < Known.Num(); q += Skip)
						if (FVector3f::DistSquared(M.Pos[Known[q]], M.Pos[i]) < FVector3f::DistSquared(M.Pos[B], M.Pos[i])) B = Known[q];
					Mix[i] = M.Src[B];
					Off[i] = M.Pos[i] - M.Pos[B];
				});
	if (!Skin.Init(Body, Mix) || !Soft.Init(Body, Shape->Cloud.Src)) return false;
	Cloud_ = Shape->Cloud;
	// directions, one per point
	N0.Init(FVector3f::ZeroVector, M.Num());
	for (const FJfSection& F : Shape->Faces)
		for (int32 k = 0; k < F.Point.Num(); ++k) N0[F.Point[k]] = FVector3f(F.N[k]);
	Skin.Unturn(AtCut, N0);
	// a cut face goes with the edge around it
	for (const FJfCap& C : Shape->Caps)
	{
		FEdge& E = Edge.AddDefaulted_GetRef();
		FBox B(C.Pos);
		const FVector Mid = B.GetCenter(),
					  U = FVector::CrossProduct(C.Normal, FMath::Abs(C.Normal.Z) < .9 ? FVector::UpVector : FVector::ForwardVector).GetSafeNormal(),
					  V = C.Normal ^ U;
		B = B.ExpandBy(.4);
		auto Flat = [&](const FVector& Q) { return FVector2D((Q - Mid) | U, (Q - Mid) | V); };
		for (int32 i = 0; i < M.Num(); ++i)
			if (Off[i].IsZero() && FMath::Abs((FVector(M.Pos[i]) - Mid) | C.Normal) < .04 && B.IsInside(FVector(M.Pos[i])))
			{
				E.Rim.Add(i);
				E.At.Add(Flat(FVector(M.Pos[i])));
			}
		for (const FVector& Q : C.Pos) E.Own.Add(Flat(Q));
		// least squares: place = a + b x + c y
		double S[6] = {0};
		for (const FVector2D& Q : E.At)
		{
			S[0] += 1;
			S[1] += Q.X;
			S[2] += Q.Y;
			S[3] += Q.X * Q.X;
			S[4] += Q.X * Q.Y;
			S[5] += Q.Y * Q.Y;
		}
		FMatrix A = FMatrix::Identity;
		A.M[0][0] = S[0], A.M[0][1] = A.M[1][0] = S[1], A.M[0][2] = A.M[2][0] = S[2], A.M[1][1] = S[3], A.M[1][2] = A.M[2][1] = S[4],
		A.M[2][2] = S[5];
		if (E.Rim.Num() < 6 || FMath::Abs(A.Determinant()) < 1e-3)
			E.Rim.Reset();
		else
			E.Fit = A.Inverse();
		if (!E.Rim.Num()) UE_LOG(LogTemp, Warning, TEXT("JonF life: a cut face with %d points has no edge to hold on to"), C.Pos.Num());
	}
	Caps.SetNum(Edge.Num());
	CapN.SetNum(Edge.Num());
	TSharedPtr<FJfShape> Sh = Shape;
	HullNear = Async(EAsyncExecution::ThreadPool,
					 [Sh]
					 {
						 TArray<TArray<int32>> O;
						 O.SetNum(Sh->Hulls.Num());
						 const TArray<FVector3f>& Q = Sh->Mesh.Pos;
						 for (int32 i = 0; i < Q.Num(); i += FMath::Max(1, Q.Num() / 9000))
						 {
							 int32 B = 0;
							 double Best = 1e18;
							 for (int32 h = 0; h < Sh->Hulls.Num(); ++h)
								 for (const FVector& V : Sh->Hulls[h])
									 if (const double D = FVector::DistSquared(V, FVector(Q[i])); D < Best) Best = D, B = h;
							 if (Best < 144) O[B].Add(i);
						 }
						 return O;
					 });
	return true;
}
void FJfLife::Pose(USkeletalMeshComponent* Body, const TArray<FMatrix44f>& In)
{
	auto At = [&](int32 r) { return Body->GetSocketTransform(FName(RoleBone[r]), RTS_Component).GetLocation(); };
	auto Bone = [&](const TCHAR* N) { return Body->GetSocketTransform(FName(N), RTS_Component).GetLocation(); };
	const FJfGait& G = Gait;
	const float a = G.bEndless ? 0.f : FMath::Min(1.f, G.Age / G.Span), Wild = Soft_(.25f, 1.f, a), F = Soft_(0, 1, G.Fall), t = G.Age;
	// everything above the legs sways, sinks and leans
	const FVector Hips = At(Upper);
	const float Roll = Wild * (1 - F * .6f) * 9.f * FMath::Sin(t * 3.1f + G.Phase),
				Nod = Wild * 5.f * FMath::Sin(t * 2.3f + G.Phase * 1.7f) + F * 13 - (G.End == FJfGait::EEnd::Back ? Wild * 11 : 0);
	const float L1 = (float)FVector::Dist(At(ThighL), At(ShinL)), Kneel = L1 * .98f + 9;
	const FVector Down(G.Hip.X + 1.6f * Wild * FMath::Sin(t * 3.1f + G.Phase), G.Hip.Y + F * 9,
					   F * FMath::Min(0.f, Kneel - (float)Hips.Z) - Wild * (1 - F) * 2.2f);
	const FQuat Up = FQuat(FVector::UpVector, FMath::DegreesToRadians(Wild * (1 - F) * G.Twist)) *
					 FQuat(FVector::ForwardVector, -FMath::DegreesToRadians(Nod)) * FQuat(FVector::RightVector, FMath::DegreesToRadians(Roll));
	Turn[Upper] = Carry(Up, Hips, Hips + Down);
	for (int32 k = 0; k < 2; ++k)
	{
		const int32 o = k * 5;
		const double Out = k ? -1 : 1;
		const FVector h = At(ThighL + o), n = At(ShinL + o), f = At(FootL + o), h1 = Turn[Upper].TransformPosition(h);
		FVector f1 = f + FVector(G.Foot[k].X, G.Foot[k].Y, 0);
		if (G.Step >= 0 && G.Leg == k) f1.Z += 5.5f * FMath::Sin(PI * FMath::Clamp(G.Step, 0.f, 1.f));
		const float Fk =
			G.End == FJfGait::EEnd::OneKnee && k != G.Leg ? F * Soft_(0, 1, G.Fall2) : F; // this knee may come later: then its foot stands in front
		f1 += FVector(Out * F * 2, -Fk * 26 + (F - Fk) * 25, 0);
		f1.Z = FMath::Lerp(f1.Z, 13., Fk);
		const double A = FVector::Dist(h, n), B = FVector::Dist(n, f);
		FVector D = f1 - h1;
		double L = D.Size();
		if (L > (A + B) * .999)
		{
			D *= (A + B) * .999 / L;
			L = (A + B) * .999;
			f1 = h1 + D;
		}
		const FVector d = D / FMath::Max(L, 1e-3);
		FVector Pole = (n - h) - (f - h) * (((n - h) | (f - h)) / FMath::Max(1e-3, (f - h).SizeSquared())) +
					   FVector(Out * (.6 + 2 * F), 4, 0); // knees point ahead
		Pole = (Pole - d * (Pole | d)).GetSafeNormal();
		const double c = FMath::Clamp((A * A + L * L - B * B) / (2 * A * L), -1., 1.);
		const FVector n1 = h1 + d * A * c + Pole * A * FMath::Sqrt(1 - c * c);
		Turn[ThighL + o] = Carry(FQuat::FindBetweenVectors(n - h, n1 - h1), h, h1);
		Turn[ShinL + o] = Carry(FQuat::FindBetweenVectors(f - n, f1 - n1), n, n1);
		Turn[FootL + o] = Carry(FQuat(FVector::ForwardVector, -FMath::DegreesToRadians(Fk * 52)), f, f1);
		// arms lose their strength and hang down
		const FVector s = At(ArmL + o), e = At(ForeL + o), w = Bone(k ? TEXT("RightHand") : TEXT("LeftHand"));
		const float Limp = Wild * .45f + F * .45f;
		const FVector Hang = FVector(Out * .28, .05, -1).GetSafeNormal(), u = Up.RotateVector(e - s).GetSafeNormal(),
					  u1 = FMath::Lerp(u, Hang, Limp).GetSafeNormal();
		const FQuat Q = FQuat::FindBetweenNormals(u, u1) * Up;
		Turn[ArmL + o] = Carry(Q, s, Turn[Upper].TransformPosition(s));
		const FVector v = Q.RotateVector(w - e).GetSafeNormal(),
					  v1 = FMath::Lerp(v, FVector(Out * .10, .22, -1).GetSafeNormal(), Limp).GetSafeNormal();
		Turn[ForeL + o] = Carry(FQuat::FindBetweenNormals(v, v1) * Q, e, Turn[ArmL + o].TransformPosition(e));
	}
	Mats = In;
	TArray<FMatrix44f> By;
	for (const FTransform& T : Turn) By.Add(FMatrix44f(T.ToMatrixNoScale()));
	for (int32 b = 0; b < Mats.Num() && b < Role.Num(); ++b) Mats[b] = In[b] * By[Role[b]];
	Skin.Now(Body, Mats, P, &N0, &N);
	for (int32 i = 0; i < P.Num(); ++i) P[i] += Off[i];
	if (F > 0) // on her knees nothing may reach into the floor, or the physics would throw her up
	{
		float Low = 0;
		for (int32 i = 0; i < P.Num(); i += 3) Low = FMath::Min(Low, P[i].Z);
		if (Low < 0)
		{
			for (FVector3f& Q : P) Q.Z -= Low;
			for (FMatrix44f& M : Mats) M.M[3][2] -= Low;
			for (FTransform& T : Turn) T.AddToTranslation(FVector(0, 0, -Low));
		}
	}
	for (int32 k = 0; k < Edge.Num(); ++k)
	{
		const FEdge& E = Edge[k];
		const FJfCap& C = Shape->Caps[k];
		if (!E.Rim.Num())
		{
			if (Caps[k].Num() != C.Pos.Num()) Caps[k] = C.Pos;
			CapN[k] = C.Normal;
			continue;
		}
		FVector R[3] = {FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector};
		for (int32 i = 0; i < E.Rim.Num(); ++i)
		{
			const FVector Q(P[E.Rim[i]]);
			R[0] += Q;
			R[1] += Q * E.At[i].X;
			R[2] += Q * E.At[i].Y;
		}
		FVector S[3];
		for (int32 r = 0; r < 3; ++r) S[r] = R[0] * E.Fit.M[r][0] + R[1] * E.Fit.M[r][1] + R[2] * E.Fit.M[r][2];
		Caps[k].SetNumUninitialized(E.Own.Num());
		for (int32 i = 0; i < E.Own.Num(); ++i) Caps[k][i] = S[0] + S[1] * E.Own[i].X + S[2] * E.Own[i].Y;
		CapN[k] = (S[1] ^ S[2]).GetSafeNormal(UE_SMALL_NUMBER, C.Normal);
	}
}
const FJfCloud& FJfLife::Cloud(USkeletalMeshComponent* Body)
{
	if (CloudAt != GFrameCounter && Mats.Num())
	{
		CloudAt = GFrameCounter;
		TArray<FVector3f> Q;
		Soft.Now(Body, Mats, Q);
		Cloud_.Move(Q);
	}
	return Cloud_;
}
TArray<FJfBone> FJfLife::Bones(USkeletalMeshComponent* Body) const
{
	// from where a bone was at the cut to where it is now
	TArray<FJfBone> O = Rested;
	for (FJfBone& B : O)
	{
		const int32 I = Body->GetBoneIndex(B.Name);
		if (!Role.IsValidIndex(I)) continue;
		const FVector A1 = Turn[Role[I]].TransformPosition(Body->GetSocketTransform(B.Name, RTS_Component).GetLocation());
		int32 Kid = INDEX_NONE;
		for (int32 c = I + 1; c < Body->GetNumBones() && Kid == INDEX_NONE; ++c)
			if (Body->GetParentBone(Body->GetBoneName(c)) == B.Name && !JfCutter::Helper(Body->GetBoneName(c))) Kid = c;
		const FVector D = B.B - B.A;
		B.B = Kid == INDEX_NONE ? A1 + D
								: Turn[Role[I]].TransformPosition(Body->GetSocketTransform(Body->GetBoneName(Kid), RTS_Component).GetLocation());
		if (B.Name == FName(TEXT("Hips")) || B.Name == FName(TEXT("Spine2"))) B.B = A1 + Turn[Upper].TransformVector(D);
		B.A = A1;
	}
	return O;
}
TSharedPtr<FJfShape> FJfLife::Now(USkeletalMeshComponent* Body)
{
	TSharedPtr<FJfShape> S = MakeShared<FJfShape>(*Shape);
	if (P.Num() != S->Mesh.Num()) return S;
	if (HullNear.IsValid()) HullAt = HullNear.Get();
	HullNear = TFuture<TArray<TArray<int32>>>();
	for (int32 h = 0; h < S->Hulls.Num() && h < HullAt.Num(); ++h)
	{
		TArray<FVector> Q;
		for (int32 i : HullAt[h]) Q.Add(FVector(P[i]));
		if (Q.Num() > 7) S->Hulls[h] = JfShape::Solid(Q, 40);
	}
	FVector Mean = FVector::ZeroVector;
	for (int32 i = 0; i < P.Num(); i += 7) Mean += FVector(P[i] - Shape->Mesh.Pos[i]);
	Mean /= FMath::Max(1, (P.Num() + 6) / 7);
	S->Middle += Mean;
	S->FootMiddle += Mean;
	if (S->Mesh.Flat.Num() == P.Num())
		for (int32 i = 0; i < P.Num(); ++i) S->Mesh.Flat[i] += P[i] - S->Mesh.Pos[i];
	S->Mesh.Pos = P;
	S->Ink.V.Reset();
	S->Ink.N.Reset();
	for (FJfSection& F : S->Faces)
	{
		for (int32 k = 0; k < F.Point.Num(); ++k)
		{
			F.V[k] = FVector(P[F.Point[k]]);
			F.N[k] = FVector(N[F.Point[k]]);
		}
		if (F.Slot != 6)
		{
			S->Ink.V.Append(F.V);
			S->Ink.N.Append(F.N);
		}
	}
	for (int32 k = 0; k < S->Caps.Num(); ++k)
	{
		S->Caps[k].Pos = Caps[k];
		S->Caps[k].Normal = CapN[k];
	}
	TArray<FVector> All;
	for (int32 i = 0; i < P.Num(); i += 6) All.Add(FVector(P[i]));
	S->Spread = JfShape::Spread(All, 40);
	S->Cloud = Cloud(Body);
	return S;
}

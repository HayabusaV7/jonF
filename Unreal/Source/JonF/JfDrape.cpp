#include "JfDrape.h"
#include "HAL/PlatformTime.h"

// numbers shared with Tools/slicing/drape.py
static constexpr float JfStep = 1.f / 120, JfGravity = -981.f;
static constexpr int32 JfRounds = 6;
static constexpr float JfCarry = .75f; // how much of her own movement loose cloth takes along at once. The rest makes it swing
static constexpr float JfGap = .9f;							 // how far a cloth point stays off the skin, in cm
static constexpr float JfFloorGap = .45f, JfTooFast = 800.f; // cm, cm/s
static constexpr float JfCalm = 3.f, JfCalmFor = .45f;		 // asleep once nothing moves faster than this for that long
static constexpr float JfLongest = 7.f;						 // and at the latest after this many seconds
static constexpr float JfWakeSpeed = 25.f;					 // cm/s of the body under it
static constexpr float JfReachIn = 6.f;						 // cloth deeper inside a body than this is not pushed out any more

// ------------------------------------------------------------------------------------------------ what cloth lies on
void FJfCloud::Build(const FJfInfo& Info, const FJfMesh& M, const TSet<int32>& Gone)
{
	P.Reset();
	N.Reset();
	Order_.Reset();
	Src.Reset();
	Box = FBox(ForceInit);
	struct FSum
	{
		FVector3f P = FVector3f::ZeroVector, N = FVector3f::ZeroVector;
		int32 Count = 0, Vert = 0;
	};
	TMap<FIntVector, FSum> Cells; // one point for every 1.6 cm, for each layer by itself
	auto OrderOf = [&](int32 v)
	{
		const FJfPart& Q = Info.Parts[M.Part[v]];
		return Q.bFlesh ? 0 : Q.Layer >= 0 && !Q.bRide ? Info.Layers[Q.Layer].Order : -1;
	};
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const int32 a = M.Tri[t * 3], b = M.Tri[t * 3 + 1], c = M.Tri[t * 3 + 2], O = OrderOf(a);
		if (O < 0 || Gone.Contains(M.Org[a]) || (M.Rim.Num() && M.Rim[a] == JfRimFiller)) continue;
		const FVector3f F = (M.Pos[c] - M.Pos[a]) ^ (M.Pos[b] - M.Pos[a]);
		for (int32 v : {a, b, c})
		{
			const FVector3f& Q = M.Pos[v];
			FSum& S =
				Cells.FindOrAdd(FIntVector(FMath::FloorToInt(Q.X / 1.6f), FMath::FloorToInt(Q.Y / 1.6f), FMath::FloorToInt(Q.Z / 1.6f) + O * 4096));
			if (!S.Count) S.Vert = v;
			S.P += Q;
			S.N += F;
			++S.Count;
		}
	}
	for (auto& C : Cells)
	{
		const FSum& S = C.Value;
		const FVector3f Way = S.N.GetSafeNormal(1e-12f);
		if (Way.IsZero()) continue; // both sides of a thin cloth cancel out here, the points next to it will do
		P.Add(M.Src.Num() ? M.Pos[S.Vert] : S.P / (float)S.Count);
		N.Add(Way);
		Order_.Add(OrderOf(S.Vert));
		if (M.Src.Num()) Src.Add(M.Src[S.Vert]);
		Box += FVector(P.Last());
	}
	Near.Build(P, 4);
}
void FJfCloud::Move(const TArray<FVector3f>& Place)
{
	if (Place.Num() != P.Num()) return;
	// the way out turns with the points around it. A few neighbors are enough, and they are found once
	if (Tri.Num() != P.Num())
	{
		Tri.SetNum(P.Num());
		for (int32 i = 0; i < P.Num(); ++i)
		{
			int32 a = -1, b = -1;
			Near.Each(P[i],
					  [&](int32 j, float D)
					  {
						  if (j == i || D < .5f || Order_[j] != Order_[i]) return;
						  if (a < 0)
							  a = j;
						  else if (b < 0 && FMath::Abs((P[a] - P[i]).GetSafeNormal() | (P[j] - P[i]).GetSafeNormal()) < .7f)
							  b = j;
					  });
			Tri[i] = FIntVector(a, b, 0);
		}
	}
	TArray<FVector3f> New;
	New.SetNumUninitialized(P.Num());
	for (int32 i = 0; i < P.Num(); ++i)
	{
		New[i] = N[i];
		const int32 a = Tri[i].X, b = Tri[i].Y;
		if (a < 0 || b < 0) continue;
		const FVector3f A0 = (P[a] - P[i]).GetSafeNormal(), B0 = (P[b] - P[i]).GetSafeNormal(), C0 = A0 ^ B0;
		const FVector3f A1 = (Place[a] - Place[i]).GetSafeNormal(), B1 = (Place[b] - Place[i]).GetSafeNormal(), C1 = A1 ^ B1;
		// N as a mix of the old three, made again from the new three
		const float Det = C0 | C0;
		if (Det < 1e-4f) continue;
		const float z = (N[i] | C0) / Det, x = ((N[i] ^ B0) | C0) / Det, y = ((A0 ^ N[i]) | C0) / Det;
		New[i] = (A1 * x + B1 * y + C1 * z).GetSafeNormal(1e-8f, N[i]);
	}
	P = Place;
	N = MoveTemp(New);
	Box = FBox(ForceInit);
	for (const FVector3f& Q : P) Box += FVector(Q);
	Near.Build(P, 4);
}
bool FJfCloud::Closest(const FVector3f& V, int32 Order, FVector3f& At, FVector3f& Out) const
{
	int32 B = -1;
	float Best = 1e12f;
	Near.Each(V,
			  [&](int32 i, float D)
			  {
				  if (D < Best && Order_[i] < Order)
				  {
					  Best = D;
					  B = i;
				  }
			  });
	if (B < 0) return false;
	At = P[B];
	Out = N[B];
	return true;
}

// ------------------------------------------------------------------------------------------------ the cloth
void FJfCloth::Begin(const FJfIsle& I, EJfStuff Stuff, int32 InOrder, const TArray<FVector>& Home, const TArray<FVector>& Start, const FVector& Push)
{
	const int32 N = I.Net.Num();
	Bend = Stuff == EJfStuff::Cloth ? .05f : Stuff == EJfStuff::Leather ? .22f : 1.f;
	Squash = Stuff == EJfStuff::Cloth ? .35f : Stuff == EJfStuff::Leather ? .7f : 1.f;
	Peel = Stuff == EJfStuff::Cloth ? 1.6f : Stuff == EJfStuff::Leather ? 1.f : 0.f;
	Drag = Stuff == EJfStuff::Cloth ? 1.1f : Stuff == EJfStuff::Leather ? .5f : .25f;
	Order = InOrder;
	bHard = I.bHard;
	Origin = Home[0];
	Alive = I.Alive;
	Link = I.Net.Link;
	Fold = I.Net.Fold;
	NearAt = I.Net.At;
	NearTo = I.Net.To;
	for (int32 i = 0; i < N; ++i)
	{
		H.Add(FVector3f(Home[i] - Origin));
		X.Add(Start.Num() == N ? FVector3f(Start[i] - Origin) : H[i]);
		V.Add(Alive[i] > .02f ? FVector3f(Push) : FVector3f::ZeroVector);
		Hold.Add(.25f * FMath::Square(FMath::Square(1 - Alive[i])));
		Free += Alive[i] > .02f;
		All.Add(i);
	}
	Pin = H;
	Out.Init(FVector3f::ZeroVector, N);
	Off = Out;
	At = Out;
	Need.Init(-1, N);
	Clear.Init(-1, N);
	R.SetNum(N);
	Went.Init(FVector3f::ZeroVector, N);
	for (const FIntPoint& e : Link) LinkLen.Add(FVector3f::Distance(H[e.X], H[e.Y]));
	for (const FIntPoint& e : Fold) FoldLen.Add(FVector3f::Distance(H[e.X], H[e.Y]));
}
void FJfCloth::TurnOne(const TArray<FVector3f>& From, const TArray<FVector3f>& To, int32 i, const TArray<int32>& Around, int32 First, int32 End,
					   FTurn& Q, int32 Rounds) const
{
	// the turn that fits the neighbors best, starting from the last one (Mueller 2016). C: how the old directions line up with the new ones, by
	// column
	FVector3f C[3] = {FVector3f::ZeroVector, FVector3f::ZeroVector, FVector3f::ZeroVector};
	for (int32 k = First; k < End; ++k)
	{
		const FVector3f a = From[Around[k]] - From[i], b = To[Around[k]] - To[i];
		C[0] += b * a.X;
		C[1] += b * a.Y;
		C[2] += b * a.Z;
	}
	for (int32 r = 0; r < Rounds; ++r)
	{
		const FVector3f c0(Q.X.X, Q.Y.X, Q.Z.X), c1(Q.X.Y, Q.Y.Y, Q.Z.Y), c2(Q.X.Z, Q.Y.Z, Q.Z.Z);
		FVector3f W = (c0 ^ C[0]) + (c1 ^ C[1]) + (c2 ^ C[2]);
		W /= FMath::Abs((c0 | C[0]) + (c1 | C[1]) + (c2 | C[2])) + 1e-9f;
		const float A = W.Size();
		if (A < 1e-5f) return;
		const FVector3f U = W / A;
		const float S = FMath::Sin(A), Co = FMath::Cos(A);
		auto Spin = [&](const FVector3f& v) { return v * Co + (U ^ v) * S + U * ((U | v) * (1 - Co)); };
		const FVector3f d0 = Spin(c0), d1 = Spin(c1), d2 = Spin(c2);
		Q.X = FVector3f(d0.X, d1.X, d2.X);
		Q.Y = FVector3f(d0.Y, d1.Y, d2.Y);
		Q.Z = FVector3f(d0.Z, d1.Z, d2.Z);
	}
}
/** Moves a stiff plate as one piece: the best fitting turn and place of its rest shape. Pinned points count far more. */
void FJfCloth::Match(TArray<FVector3f>& Q)
{
	FVector3f Cq = FVector3f::ZeroVector, Ch = FVector3f::ZeroVector;
	float Sum = 0;
	for (int32 i = 0; i < Q.Num(); ++i)
	{
		const float M = Alive[i] > .02f ? 1.f : 60.f;
		Cq += Q[i] * M;
		Ch += H[i] * M;
		Sum += M;
	}
	TArray<FVector3f> From, To;
	From.Add(Ch / Sum);
	To.Add(Cq / Sum);
	TArray<int32> Ix;
	for (int32 i = 0; i < Q.Num(); ++i)
	{
		const float M = Alive[i] > .02f ? 1.f : FMath::Sqrt(60.f);
		From.Add(From[0] + (H[i] - Ch / Sum) * M);
		To.Add(To[0] + (Q[i] - Cq / Sum) * M);
		Ix.Add(i + 1);
	}
	TurnOne(From, To, 0, Ix, 0, Ix.Num(), Whole, 12);
	for (int32 i = 0; i < Q.Num(); ++i)
		if (Alive[i] > .02f) Q[i] = Cq / Sum + Whole * (H[i] - Ch / Sum);
}
void FJfCloth::Step(float Dt, const TArray<FVector>& Home, const TArray<FJfTouch>& Touch, float FloorZ)
{
	const int32 N = X.Num();
	if (Home.Num() != N) return;
	if (bAsleep) // it keeps its folds and follows, until the body moves fast
	{
		float Most = 0;
		for (int32 i = 0; i < N; ++i)
		{
			const FVector3f Now(Home[i] - Origin), D = Now - H[i];
			H[i] = Now;
			X[i] += D;
			Pin[i] += D;
			Went[i] += D;
			Most = FMath::Max(Most, D.SizeSquared());
		}
		if (Most < FMath::Square(JfWakeSpeed * Dt)) return;
		Wake();
	}
	const double T0 = FPlatformTime::Seconds();
	Left = FMath::Min(Left + Dt, .05f); // after a hitch it does not try to catch up
	const int32 Steps = FMath::FloorToInt(Left / JfStep);
	if (Steps < 1) return;
	Left -= Steps * JfStep;
	const bool bFirst = Age == 0;
	Age += Steps * JfStep;
	const float Floor = (float)(FloorZ - Origin.Z) + JfFloorGap;
	// the nearest skin below every loose point
	const float Look = 4.f;
	// Clothes ride along with her. Without this she jumps right through them, since the skin they lie on was looked up a moment ago
	TArray<FVector3f> Ride;
	Ride.SetNumUninitialized(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FVector3f New(Home[i] - Origin);
		Ride[i] = New - H[i];
		Went[i] += Ride[i];
		H[i] = New;
		At[i] += Ride[i];
		if (Alive[i] <= .02f && !bFirst) continue;
		if (!bFirst && (i + FMath::RoundToInt(Age / JfStep / FMath::Max(1, Steps))) % 2) continue; // every other point, every other frame
		Need[i] = -1;
		float Best = Look * Look;
		const FVector W = Origin + FVector(X[i] + Ride[i]);
		for (const FJfTouch& T : Touch)
		{
			const FVector L = T.At.InverseTransformPosition(W);
			if (!T.Cloud->Box.ExpandBy(Look).IsInside(L)) continue;
			FVector3f P, O;
			if (!T.Cloud->Closest(FVector3f(L), Order, P, O)) continue;
			const float D = FVector3f::DistSquared(P, FVector3f(L)), Deep = (FVector3f(L) - P) | O;
			if (D >= Best || Deep < -JfReachIn) continue;
			Best = D;
			At[i] = FVector3f(T.At.TransformPosition(FVector(P)) - Origin);
			Off[i] = FVector3f(T.At.TransformVectorNoScale(FVector(O)));
			if (bFirst)
			{
				Out[i] = FVector3f(T.At.InverseTransformVectorNoScale(FVector(Off[i])));
				Clear[i] = Deep;
				if (Alive[i] >= 1) V[i] += Off[i] * 18;
			}
			Need[i] = bFirst ? FMath::Clamp(Clear[i], .15f, JfGap) : JfGap;
		}
	}
	const FTransform Hung = Touch.Num() ? Touch[0].At : FTransform::Identity;
	TArray<FVector3f> Goal = H;
	for (int32 i = 0; i < N; ++i)
		if (Alive[i] > .02f && Peel > 0) Goal[i] += FVector3f(Hung.TransformVectorNoScale(FVector(Out[i]))) * (Peel * Alive[i]);
	const float Slow = 1 - (Drag + FMath::Max(0.f, Age - JfLongest + 2) * 6) * JfStep;
	TArray<FVector3f> Q = X;
	TArray<float> Rub;
	Rub.SetNumZeroed(N);
	float Fast = 0;
	for (int32 i = 0; i < N; ++i) At[i] -= Ride[i];
	for (int32 s = 0; s < Steps; ++s)
	{
		const float f = (float)(s + 1) / Steps;
		for (int32 i = 0; i < N; ++i)
		{
			At[i] += Ride[i] / Steps;
			if (Alive[i] > .02f) X[i] += Ride[i] * (JfCarry / Steps); // not counted as speed
			Rub[i] = 0;
			if (Alive[i] > .02f)
			{
				V[i].Z += JfGravity * JfStep;
				V[i] *= Slow;
				Q[i] = X[i] + V[i] * JfStep;
			}
			else
				Q[i] = Pin[i] + (Goal[i] - Pin[i]) * f;
		}
		for (int32 r = 0, Rounds = bHard ? 3 : JfRounds; r < Rounds; ++r)
		{
			if (bHard)
				Match(Q);
			else
				for (int32 Kind = 0; Kind < 2; ++Kind)
				{
					const TArray<FIntPoint>& E = Kind ? Fold : Link;
					const TArray<float>& Len = Kind ? FoldLen : LinkLen;
					for (int32 k = 0; k < E.Num(); ++k)
					{
						const int32 a = E[k].X, b = E[k].Y;
						const float Wa = Alive[a] > .02f ? 1.f : 0.f, Wb = Alive[b] > .02f ? 1.f : 0.f;
						if (Wa + Wb == 0) continue;
						const FVector3f D = Q[b] - Q[a];
						const float L = D.Size() + 1e-6f;
						const float K = (L - Len[k]) / L / (Wa + Wb) * (Kind ? Bend : L < Len[k] ? Squash : 1.f);
						Q[a] += D * (K * Wa);
						Q[b] -= D * (K * Wb);
					}
				}
			for (int32 i = 0; i < N; ++i)
			{
				if (Alive[i] <= .02f) continue;
				if (Hold[i] > 0) Q[i] += (Pin[i] + (Goal[i] - Pin[i]) * f - Q[i]) * Hold[i];
				if (Need[i] >= 0)
				{
					const float D = Need[i] - ((Q[i] - At[i]) | Off[i]);
					if (D > 0)
					{
						Rub[i] = FMath::Max(Rub[i], .25f);
						Q[i] += Off[i] * D;
					}
				}
				if (Q[i].Z < Floor)
				{
					Q[i].Z = Floor;
					Rub[i] = .6f;
				}
			}
		}
		Fast = 0;
		for (int32 i = 0; i < N; ++i)
		{
			FVector3f D = Q[i] - X[i];
			V[i] = D * ((1 - Rub[i]) / JfStep);
			const float S = V[i].Size();
			if (S > JfTooFast) V[i] *= JfTooFast / S;
			if (Rub[i] > 0 && Alive[i] > .02f) // rubbing slows it sideways, but never lifts or lowers it
			{
				D.X *= 1 - Rub[i] * .6f;
				D.Y *= 1 - Rub[i] * .6f;
			}
			X[i] += D;
			Fast = FMath::Max(Fast, S);
		}
	}
	Pin = Goal;
	Calm = Fast < JfCalm ? Calm + Steps * JfStep : 0;
	bAsleep = Calm > JfCalmFor || Age > JfLongest;
	Ms = (FPlatformTime::Seconds() - T0) * 1000;
	Worst = FMath::Max(Worst, Ms);
}
void FJfCloth::Turn()
{
	if (bHard && X.Num() > 2)
	{
		Match(X);
		for (FTurn& T : R) T = Whole;
		return;
	}
	for (int32 i = 0; i < X.Num(); ++i) TurnOne(H, X, i, NearTo, NearAt[i], NearAt[i + 1], R[i], Age < .1f ? 12 : 4);
}
FVector FJfCloth::Place(const FJfBind& B, const FVector& Worn) const
{
	const FVector3f W(Worn - Origin);
	if (B.Ride >= 0 && B.Ride < Rides_.Num())
	{
		const FRide& Q = Rides_[B.Ride];
		return Origin + FVector(Q.To + Q.R * (W - Q.From));
	}
	FVector3f P = FVector3f::ZeroVector;
	for (int32 k = 0; k < 4; ++k)
		if (B.Share[k] > 0) P += (X[B.At[k]] + R[B.At[k]] * (W - H[B.At[k]])) * B.Share[k];
	return Origin + FVector(P);
}
FVector FJfCloth::Facing(const FJfBind& B, const FVector& Normal) const
{
	const FVector3f N(Normal);
	return FVector(B.Ride >= 0 && B.Ride < Rides_.Num() ? Rides_[B.Ride].R * N : R[B.At[0]] * N);
}
void FJfCloth::PlaceRides(const TArray<FJfRide>& Rides)
{
	Rides_.SetNum(Rides.Num());
	for (int32 k = 0; k < Rides.Num(); ++k)
	{
		const int32* A = Rides[k].At;
		FRide& Q = Rides_[k];
		Q.From = (H[A[0]] + H[A[1]] + H[A[2]]) / 3.f;
		Q.To = (X[A[0]] + X[A[1]] + X[A[2]]) / 3.f;
		// the turn halfway between those of the three points
		FVector3f x = R[A[0]].X + R[A[1]].X + R[A[2]].X, y = R[A[0]].Y + R[A[1]].Y + R[A[2]].Y;
		x = x.GetSafeNormal(1e-6f, R[A[0]].X);
		y = (y - x * (x | y)).GetSafeNormal(1e-6f, R[A[0]].Y);
		Q.R.X = x;
		Q.R.Y = y;
		Q.R.Z = x ^ y;
	}
}
void FJfCloth::KeepOut(TArray<FVector>& P, const TArray<FVector>& Nm, const TArray<FJfBind>& B, const TArray<FJfTouch>& Touch, float Floor)
{
	const bool bAll = !bSkin.Num();
	if (bAll)
	{
		SkinAt.SetNumZeroed(P.Num());
		SkinOff.SetNumZeroed(P.Num());
		bSkin.SetNumZeroed(P.Num());
	}
	++Round;
	for (int32 i = 0; i < P.Num(); ++i)
	{
		if (B[i].Ride >= 0) continue;
		if (Alive[B[i].At[0]] <= .02f) continue; // it still sits where it was made to sit
		if (!bAll && bSkin[i]) SkinAt[i] += Went[B[i].At[0]];
		if (bAll || (i + Round) % 4 == 0)		 // looks around in every fourth frame
		{
			bSkin[i] = 0;
			float Best = 9;
			for (const FJfTouch& T : Touch)
			{
				const FVector L = T.At.InverseTransformPosition(P[i]);
				FVector3f At_, Out_;
				if (!T.Cloud->Box.ExpandBy(3).IsInside(L) || !T.Cloud->Closest(FVector3f(L), Order, At_, Out_)) continue;
				const float D = FVector3f::DistSquared(At_, FVector3f(L));
				if (D >= Best || ((FVector3f(L) - At_) | Out_) < -3) continue;
				Best = D;
				bSkin[i] = 1;
				SkinAt[i] = FVector3f(T.At.TransformPosition(FVector(At_)) - Origin);
				SkinOff[i] = FVector3f(T.At.TransformVectorNoScale(FVector(Out_)));
			}
		}
		if (bSkin[i])
		{
			const float Want = (Nm[i] | FVector(SkinOff[i])) > 0 ? .4f : .15f; // the outer side of the cloth stays outside
			const float D = Want - (float)((P[i] - Origin - FVector(SkinAt[i])) | FVector(SkinOff[i]));
			if (D > 0) P[i] += FVector(SkinOff[i] * D);
		}
		P[i].Z = FMath::Max(P[i].Z, (double)Floor + .1);
	}
	for (FVector3f& W : Went) W = FVector3f::ZeroVector;
	// a tool or a buckle lies on the floor, not in it
	TArray<double> Low;
	Low.Init(0, Rides_.Num());
	for (int32 i = 0; i < P.Num(); ++i)
		if (B[i].Ride >= 0) Low[B[i].Ride] = FMath::Max(Low[B[i].Ride], Floor + .1 - P[i].Z);
	for (int32 i = 0; i < P.Num(); ++i)
		if (B[i].Ride >= 0) P[i].Z += Low[B[i].Ride];
}
float FJfCloth::Stretch() const
{
	float M = 0;
	for (int32 k = 0; k < Link.Num(); ++k) M = FMath::Max(M, FVector3f::Distance(X[Link[k].X], X[Link[k].Y]) / FMath::Max(LinkLen[k], .5f));
	return M;
}
FVector FJfCloth::Middle() const
{
	FVector3f M = FVector3f::ZeroVector;
	for (const FVector3f& P : X) M += P / (float)X.Num();
	return Origin + FVector(M);
}

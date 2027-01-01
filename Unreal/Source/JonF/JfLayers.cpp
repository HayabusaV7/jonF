#include "JfLayers.h"

// numbers shared with Tools/slicing/layers.py, in cm
static constexpr float JfThick = 4.2f, JfSeam = 1.4f, JfSpot = 6.f; // the two sides of cloth, two sewn parts, one strap root from the next
static constexpr float JfNode = 2.f;								// distance between cloth points
static constexpr int32 JfNodeMax = 520;								// and the most one garment may have
static constexpr float JfEdge = 6.f, JfLost = 14.f;					// how far a cut edge comes alive, and how far the loss of a strap or loop reaches
static constexpr float JfPress = 2.2f, JfClip = 3.f; // how close a belt must lie to press, and how close a blade must pass to break a clip
static constexpr float JfFar = 1e8f, JfLining = .35f;

// ------------------------------------------------------------------------------------------------ small tools
void FJfNear::Build(const TArray<FVector3f>& In, float InCell)
{
	P = In;
	Cell = InCell;
	uint32 N = 16;
	while (N < (uint32)P.Num() * 2) N *= 2;
	Mask = N - 1;
	Head.Init(-1, (int32)N);
	Next.Init(-1, P.Num());
	Key.SetNumUninitialized(P.Num());
	for (int32 i = 0; i < P.Num(); ++i)
	{
		Key[i] = KeyOf(P[i]);
		int32& H = Head[Slot(Key[i])];
		Next[i] = H;
		H = i;
	}
}
int32 FJfNear::Closest(const FVector3f& V, float& Dist) const
{
	int32 Best = -1;
	float B = 1e12f;
	Each(V,
		 [&](int32 i, float D)
		 {
			 if (D < B)
			 {
				 B = D;
				 Best = i;
			 }
		 });
	Dist = FMath::Sqrt(B);
	return Best;
}

namespace
{
	struct FSets
	{
		TArray<int32> P;
		explicit FSets(int32 N)
		{
			P.SetNumUninitialized(N);
			for (int32 i = 0; i < N; ++i) P[i] = i;
		}
		int32 Find(int32 A)
		{
			while (P[A] != A)
			{
				P[A] = P[P[A]];
				A = P[A];
			}
			return A;
		}
		void Join(int32 A, int32 B)
		{
			A = Find(A);
			B = Find(B);
			if (A != B) P[FMath::Max(A, B)] = FMath::Min(A, B);
		}
	};
	uint64 EdgeKey(int32 A, int32 B)
	{
		return ((uint64)FMath::Min(A, B) << 32) | (uint32)FMath::Max(A, B);
	}
	/** Links between points, with lengths, for walking along the cloth. */
	struct FWeb
	{
		TArray<int32> At, To;
		TArray<float> Len;
		void Build(int32 N, const TArray<FIntPoint>& E, const TArray<float>& L)
		{
			At.SetNumZeroed(N + 1);
			for (const FIntPoint& e : E)
			{
				++At[e.X + 1];
				++At[e.Y + 1];
			}
			for (int32 i = 0; i < N; ++i) At[i + 1] += At[i];
			TArray<int32> Fill = At;
			To.SetNumUninitialized(E.Num() * 2);
			Len.SetNumUninitialized(E.Num() * 2);
			for (int32 k = 0; k < E.Num(); ++k)
			{
				int32& a = Fill[E[k].X];
				To[a] = E[k].Y;
				Len[a++] = L[k];
				int32& b = Fill[E[k].Y];
				To[b] = E[k].X;
				Len[b++] = L[k];
			}
		}
		/** Distance to the nearest seed along the cloth, and which seed that is. D and Own may already hold closer ones. */
		void Flood(TArray<TPair<float, int32>>& Heap, TArray<float>& D, TArray<int32>* Own, float Most) const
		{
			auto Less = [](const TPair<float, int32>& a, const TPair<float, int32>& b) { return a.Key < b.Key; };
			while (Heap.Num())
			{
				TPair<float, int32> Q;
				Heap.HeapPop(Q, Less);
				if (Q.Key > D[Q.Value]) continue;
				for (int32 k = At[Q.Value]; k < At[Q.Value + 1]; ++k)
				{
					const float W = Q.Key + Len[k];
					if (W < D[To[k]] - 1e-6f && W <= Most)
					{
						D[To[k]] = W;
						if (Own) (*Own)[To[k]] = (*Own)[Q.Value];
						Heap.HeapPush(TPair<float, int32>(W, To[k]), Less);
					}
				}
			}
		}
		TArray<float> Walk(const TArray<bool>& Seed) const
		{
			TArray<float> D;
			D.Init(JfFar, Seed.Num());
			TArray<TPair<float, int32>> Heap;
			for (int32 i = 0; i < Seed.Num(); ++i)
				if (Seed[i])
				{
					D[i] = 0;
					Heap.Emplace(0.f, i);
				}
			Flood(Heap, D, nullptr, JfFar);
			return D;
		}
	};
	/** For every point of a thick cloth, the nearest point on its other side: behind it, facing the other way. */
	void OtherSide(const TArray<FVector3f>& P, const TArray<FVector3f>& N, TArray<int32>& Out)
	{
		Out.Init(-1, P.Num());
		FJfNear G;
		G.Build(P, JfThick);
		for (int32 i = 0; i < P.Num(); ++i)
		{
			float B = 1e12f;
			G.Each(P[i],
				   [&](int32 j, float D)
				   {
					   if (D < B && (N[i] | N[j]) < -.3f && (N[i] | (P[j] - P[i])) < 0)
					   {
						   B = D;
						   Out[i] = j;
					   }
				   });
		}
	}

	// the body as a set of bones to go round. T: how far past each end of the bone still counts
	struct FAxis
	{
		const TCHAR* Part;
		const TCHAR* From;
		const TCHAR* To; // empty: the far end of the same bone
		float Wide, Lo, Hi;
		TArray<int32> Next;
	};
	enum EAxisOf
	{
		AxTorso,
		AxNeck,
		AxArm,
		AxFore,
		AxHand,
		AxThigh,
		AxShin,
		AxHead,
		AxNum
	};
	const TArray<FAxis>& Axes()
	{
		static const TArray<FAxis> A = {{TEXT("Torso"), TEXT("Hips"), TEXT("Neck"), 26, -.45f, 1.1f, {AxNeck, AxArm, AxThigh}},
										{TEXT("Neck"), TEXT("Neck"), TEXT(""), 13, -.3f, 1.4f, {AxTorso, AxHead}},
										{TEXT("Arm_Upper"), TEXT("Arm"), TEXT(""), 11, -.15f, 1.15f, {AxTorso, AxFore}},
										{TEXT("Arm_Fore"), TEXT("ForeArm"), TEXT(""), 10, -.15f, 1.25f, {AxArm, AxHand}},
										{TEXT("Hand"), TEXT("ForeArm"), TEXT(""), 11, .6f, 1.9f, {AxFore}},
										{TEXT("Leg_Thigh"), TEXT("UpLeg"), TEXT(""), 17, -.1f, 1.1f, {AxTorso, AxShin}},
										{TEXT("Leg_Shin"), TEXT("Leg"), TEXT(""), 16, -.1f, 1.1f, {AxThigh}},
										{TEXT("Head"), TEXT("Neck"), TEXT(""), 13, -.3f, 1.4f, {AxNeck}}};
		return A;
	}
	/** Axis times 3 plus side: 0 middle, 1 left, 2 right. -1 for parts that are no body. */
	int32 AxisOf(const FString& Name)
	{
		for (int32 k = 0; k < AxNum; ++k)
			if (Name.StartsWith(Axes()[k].Part))
				return k * 3 + (Name.Contains(TEXT("_L_")) || Name.EndsWith(TEXT("_L"))	  ? 1
								: Name.Contains(TEXT("_R_")) || Name.EndsWith(TEXT("_R")) ? 2
																						  : 0);
		return -1;
	}
	const FJfBone* BoneOf(const TArray<FJfBone>& Bones, const FString& Name)
	{
		const FName N(*Name);
		for (const FJfBone& B : Bones)
			if (B.Name == N) return &B;
		return nullptr;
	}

	/** One island while it is being judged. */
	struct FWork
	{
		TArray<int32> Ix;  // its welds, as local numbers
		TArray<int32> Own; // for each of them, a point of the net
		FJfNet Net;
		FWeb Web;					   // of the net
		TArray<bool> Tight, Was, Ends; // held now, let go by a belt, and strap ends that are fixed
		TArray<bool> Belt;
		bool bUntied = false;
		TArray<float> D;
		TArray<FString> Why;
	};
	/** Everything of one garment, by weld. */
	struct FCloth
	{
		TArray<FVector3f> X, N;
		TArray<int32> Weld, Org, Part; // Weld: number in the mesh it came from
		TArray<uint8> Rim;
		TArray<FIntPoint> Edge, Zero, Seam;
		TMap<int32, int32> Local;
	};

	/** Spreads the points of a net over the cloth and links them. */
	void Weave(const FCloth& C, const TArray<int32>& Comp, int32 Which, FWork& W)
	{
		TArray<int32> Ren;
		Ren.Init(-1, C.X.Num());
		for (int32 i = 0; i < C.X.Num(); ++i)
			if (Comp[i] == Which) Ren[i] = W.Ix.Add(i);
		const int32 N = W.Ix.Num();
		TArray<FIntPoint> E;
		TArray<float> L;
		auto Take = [&](const TArray<FIntPoint>& From, float Fixed)
		{
			for (const FIntPoint& e : From)
				if (Ren[e.X] >= 0)
				{
					E.Add(FIntPoint(Ren[e.X], Ren[e.Y]));
					L.Add(Fixed > 0 ? Fixed : FVector3f::Distance(C.X[e.X], C.X[e.Y]));
				}
		};
		Take(C.Edge, 0);
		Take(C.Zero, .05f);
		Take(C.Seam, 0);
		FWeb Fine;
		Fine.Build(N, E, L);
		TArray<int32> Seeds;
		float Gap = JfNode;
		for (;;)
		{
			Seeds.Reset();
			TArray<float> D;
			D.Init(JfFar, N);
			TArray<TPair<float, int32>> Heap;
			for (int32 s = 0; s < N; ++s)
			{
				if (D[s] < JfFar) continue;
				Seeds.Add(s);
				D[s] = 0;
				Heap.Emplace(0.f, s);
				Fine.Flood(Heap, D, nullptr, Gap);
			}
			if (Seeds.Num() <= JfNodeMax) break;
			Gap *= FMath::Sqrt((float)Seeds.Num() / JfNodeMax) * 1.03f;
		}
		TArray<float> D;
		D.Init(JfFar, N);
		W.Own.Init(-1, N);
		TArray<TPair<float, int32>> Heap;
		for (int32 k = 0; k < Seeds.Num(); ++k)
		{
			D[Seeds[k]] = 0;
			W.Own[Seeds[k]] = k;
			Heap.Emplace(0.f, Seeds[k]);
		}
		Fine.Flood(Heap, D, &W.Own, JfFar);
		FJfNet& Net = W.Net;
		Net.Gap = Gap;
		Net.Home.Init(FVector3f::ZeroVector, Seeds.Num());
		TArray<int32> Count;
		Count.SetNumZeroed(Seeds.Num());
		for (int32 i = 0; i < N; ++i)
		{
			Net.Home[W.Own[i]] += C.X[W.Ix[i]];
			++Count[W.Own[i]];
		}
		for (int32 k = 0; k < Seeds.Num(); ++k) Net.Home[k] /= (float)FMath::Max(1, Count[k]);
		TSet<uint64> Seen;
		TArray<float> Len;
		for (const FIntPoint& e : E)
		{
			const int32 a = W.Own[e.X], b = W.Own[e.Y];
			if (a == b || Seen.Contains(EdgeKey(a, b))) continue;
			Seen.Add(EdgeKey(a, b));
			Net.Link.Add(FIntPoint(a, b));
			Len.Add(FVector3f::Distance(Net.Home[a], Net.Home[b]));
		}
		W.Web.Build(Net.Num(), Net.Link, Len);
		Net.At = W.Web.At;
		Net.To = W.Web.To;
		for (int32 i = 0; i < Net.Num(); ++i)
			for (int32 a = Net.At[i]; a < Net.At[i + 1]; ++a)
				for (int32 b = a + 1; b < Net.At[i + 1]; ++b)
				{
					const uint64 K = EdgeKey(Net.To[a], Net.To[b]);
					if (Seen.Contains(K)) continue;
					Seen.Add(K);
					Net.Fold.Add(FIntPoint(Net.To[a], Net.To[b]));
				}
	}
	/** Marks points that belong to a net that goes all the way round an axis. Every link turns a little. Walking a closed path that adds up to a full
	 * turn proves it, so a slit is never missed. */
	void Loops(const TArray<FIntPoint>& E, const TArray<float>& Turn, const TArray<bool>& On, TArray<bool>& Tight)
	{
		const int32 N = On.Num();
		TArray<int32> P;
		TArray<float> Off;
		TArray<bool> Full;
		P.SetNumUninitialized(N);
		for (int32 i = 0; i < N; ++i) P[i] = i;
		Off.SetNumZeroed(N);
		Full.SetNumZeroed(N);
		auto Root = [&](int32 i, float& S)
		{
			S = 0;
			while (P[i] != i)
			{
				S += Off[i];
				i = P[i];
			}
			return i;
		};
		for (int32 k = 0; k < E.Num(); ++k)
		{
			if (!On[E[k].X] || !On[E[k].Y]) continue;
			float X, Y;
			const int32 a = Root(E[k].X, X), b = Root(E[k].Y, Y);
			if (a == b)
			{
				if (FMath::Abs(X + Turn[k] - Y) > PI) Full[a] = true;
			}
			else
			{
				P[b] = a;
				Off[b] = X + Turn[k] - Y;
				Full[a] = Full[a] || Full[b];
			}
		}
		float S;
		for (int32 i = 0; i < N; ++i)
			if (On[i] && Full[Root(i, S)]) Tight[i] = true;
	}
	/** Which points of the net are held by a closed loop round the body, checked slice by slice along every bone. */
	bool Around(FWork& W, const TArray<int32>& Group, const TArray<FJfBone>& Bones)
	{
		const FJfNet& Net = W.Net;
		TSet<int32> Done;
		for (int32 G : Group)
		{
			if (G < 0 || Done.Contains(G)) continue;
			Done.Add(G);
			const FAxis& Q = Axes()[G / 3];
			const int32 Side = G % 3;
			const FString Pre = Side == 1 ? TEXT("Left") : Side == 2 ? TEXT("Right") : TEXT("");
			const FJfBone* B0 = BoneOf(Bones, Pre + Q.From);
			const FJfBone* B1 = Q.To[0] ? BoneOf(Bones, Pre + Q.To) : B0;
			if (!B0 || !B1) continue;
			const FVector3f A(B0->A), B(Q.To[0] ? B1->A : B1->B);
			const float Len = (B - A).Size();
			if (Len < 1) continue;
			const FVector3f Ax = (B - A) / Len;
			const FVector3f U = (Ax ^ (FMath::Abs(Ax.Z) < .8f ? FVector3f(0, 0, 1) : FVector3f(1, 0, 0))).GetSafeNormal(), V = Ax ^ U;
			TArray<bool> Ok, On;
			TArray<float> H, Th;
			Ok.SetNumZeroed(Net.Num());
			H.SetNumZeroed(Net.Num());
			Th.SetNumZeroed(Net.Num());
			int32 Many = 0;
			float Lo = JfFar, Hi = -JfFar;
			for (int32 i = 0; i < Net.Num(); ++i)
			{
				const FVector3f R = Net.Home[i] - A;
				H[i] = R | Ax;
				const FVector3f F = R - Ax * H[i];
				Th[i] = FMath::Atan2(F | V, F | U);
				const int32 g = Group[i], s = g % 3;
				const bool bMine = g == G || (g >= 0 && Q.Next.Contains(g / 3) && (s == Side || !Side || !s));
				if (!bMine || F.Size() >= Q.Wide || H[i] <= Q.Lo * Len || H[i] >= Q.Hi * Len) continue;
				Ok[i] = true;
				++Many;
				Lo = FMath::Min(Lo, H[i]);
				Hi = FMath::Max(Hi, H[i]);
			}
			if (Many < 5) continue;
			TArray<float> Turn;
			for (const FIntPoint& e : Net.Link)
			{
				float T = Th[e.Y] - Th[e.X];
				while (T > PI) T -= 2 * PI;
				while (T < -PI) T += 2 * PI;
				Turn.Add(T);
			}
			On.SetNumZeroed(Net.Num());
			for (float C = Lo; C < Hi + Net.Gap; C += Net.Gap)
			{
				int32 K = 0;
				for (int32 i = 0; i < Net.Num(); ++i)
				{
					On[i] = Ok[i] && FMath::Abs(H[i] - C) < 1.5f * Net.Gap;
					K += On[i];
				}
				if (K > 4) Loops(Net.Link, Turn, On, W.Tight);
			}
		}
		return W.Tight.Contains(true);
	}
	bool Any(const TArray<bool>& A)
	{
		return A.Contains(true);
	}
	float Smooth(float X)
	{
		X = FMath::Clamp(X, 0.f, 1.f);
		return X * X * (3 - 2 * X);
	}

	/** Gathers the cloth of one garment out of a mesh, point by point. */
	void Gather(const FJfInfo& Info, const FJfSewn& S, const FJfMesh& M, int32 Layer, FCloth& C)
	{
		TSet<uint64> Seen;
		TArray<int32> Vert;
		for (int32 t = 0; t < M.Slot.Num(); ++t)
		{
			const FJfPart& Q = Info.Parts[M.Part[M.Tri[t * 3]]];
			if (Q.Layer != Layer || Q.bRide) continue;
			int32 L[3];
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 v = M.Tri[t * 3 + k];
				if (const int32* F = C.Local.Find(M.Weld[v]))
				{
					L[k] = *F;
					continue;
				}
				L[k] = C.X.Add(M.Worn(v));
				C.Local.Add(M.Weld[v], L[k]);
				C.Weld.Add(M.Weld[v]);
				C.Org.Add(M.Org[v]);
				C.N.Add(S.Out[M.Org[v]]);
				C.Part.Add(M.Part[v]);
				C.Rim.Add(M.Rim[v]);
				Vert.Add(v);
			}
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 a = L[k], b = L[(k + 1) % 3];
				if (a == b || Seen.Contains(EdgeKey(a, b))) continue;
				Seen.Add(EdgeKey(a, b));
				C.Edge.Add(FIntPoint(a, b));
			}
		}
		for (int32 i = 0; i < Vert.Num(); ++i)
			for (int32 k = 0; k < 2; ++k)
			{
				const int32 w = (k ? M.Seam : M.Pair)[Vert[i]];
				const int32* j = w >= 0 ? C.Local.Find(w) : nullptr;
				if (!j || (k && FVector3f::Distance(C.X[i], C.X[*j]) > JfSeam * 2)) continue;
				(k ? C.Seam : C.Zero).Add(FIntPoint(i, *j));
			}
	}
	/** Closes a fresh cut edge: the two sides of the cloth meet in the middle, so nobody can look inside it. */
	void Pinch(FCloth& C)
	{
		TMap<int32, TArray<int32>> Edge;
		for (int32 i = 0; i < C.X.Num(); ++i)
			if (C.Rim[i] == JfRimNewDown || C.Rim[i] == JfRimNewUp) Edge.FindOrAdd(C.Part[i] * 2 + C.Rim[i] - 1).Add(i);
		TArray<FVector3f> To = C.X;
		for (auto& E : Edge)
		{
			TArray<FVector3f> P, N;
			for (int32 i : E.Value)
			{
				P.Add(C.X[i]);
				N.Add(C.N[i]);
			}
			TArray<int32> J;
			OtherSide(P, N, J);
			for (int32 k = 0; k < J.Num(); ++k)
				if (J[k] >= 0)
				{
					To[E.Value[k]] = (P[k] + P[J[k]]) * .5f;
					C.Zero.Add(FIntPoint(E.Value[k], E.Value[J[k]]));
				}
		}
		C.X = MoveTemp(To);
	}
	/** Splits one garment into islands and finds what holds each. Belt: where the belt that presses it lies, or null. */
	void Hold(const FJfInfo& Info, const FJfSewn& S, int32 Layer, const FCloth& C, const TArray<FJfBone>& Bones, const FJfNear* Belt,
			  const TArray<FVector3f>& Clips, const TArray<int32>& AxisOfPart, TArray<FWork>& Out)
	{
		const int32 N = C.X.Num();
		FSets U(N);
		for (const TArray<FIntPoint>* L : {&C.Edge, &C.Zero, &C.Seam})
			for (const FIntPoint& e : *L) U.Join(e.X, e.Y);
		TArray<int32> Comp;
		TArray<int32> Roots;
		for (int32 i = 0; i < N; ++i)
		{
			Comp.Add(U.Find(i));
			if (Comp[i] == i) Roots.Add(i);
		}
		FSets St(N); // straps by themselves
		for (const TArray<FIntPoint>* L : {&C.Edge, &C.Zero})
			for (const FIntPoint& e : *L)
				if (Info.Parts[C.Part[e.X]].bStrap && Info.Parts[C.Part[e.Y]].bStrap) St.Join(e.X, e.Y);
		for (int32 R : Roots)
		{
			FWork& W = Out.AddDefaulted_GetRef();
			Weave(C, Comp, R, W);
			const int32 K = W.Net.Num();
			W.Tight.SetNumZeroed(K);
			W.Was.SetNumZeroed(K);
			W.Ends.SetNumZeroed(K);
			W.Belt.SetNumZeroed(K);
			// which limb each point lies over
			TArray<TMap<int32, int32>> Vote;
			Vote.SetNum(K);
			for (int32 i = 0; i < W.Ix.Num(); ++i) ++Vote[W.Own[i]].FindOrAdd(AxisOfPart[S.Part[S.Flesh[C.Org[W.Ix[i]]]]]);
			TArray<int32> Group;
			for (const TMap<int32, int32>& V : Vote)
			{
				int32 B = -1, Most = 0;
				for (auto& P : V)
					if (P.Value > Most)
					{
						Most = P.Value;
						B = P.Key;
					}
				Group.Add(B);
			}
			if (W.Ix.Num() >= 12 && Around(W, Group, Bones)) W.Why.Add(TEXT("goes round"));
			// a strap holds while it still joins two of its roots
			TMap<int32, TArray<int32>> Strap;
			for (int32 i = 0; i < W.Ix.Num(); ++i)
				if (Info.Parts[C.Part[W.Ix[i]]].bStrap) Strap.FindOrAdd(St.Find(W.Ix[i])).Add(i);
			for (auto& Z : Strap)
			{
				TSet<int32> Spots;
				int32 One = 0;
				for (int32 i : Z.Value)
				{
					const int32 w = C.Weld[W.Ix[i]], Sp = w < S.Welds ? S.Spot[w] : 0;
					if (!Sp) continue;
					Spots.Add(Sp);
					One = Sp;
				}
				if (Spots.Num() >= 2)
				{
					for (int32 i : Z.Value) W.Tight[W.Own[i]] = true;
					W.Why.Add(TEXT("strap"));
				}
				else if (Spots.Num() == 1 && One < 0)
				{
					for (int32 i : Z.Value)
						if (C.Weld[W.Ix[i]] < S.Welds && S.Spot[C.Weld[W.Ix[i]]] == One) W.Tight[W.Own[i]] = W.Ends[W.Own[i]] = true;
					W.Why.Add(TEXT("strap end"));
				}
			}
			if (Info.Layers[Layer].Under >= 0)
			{
				for (int32 i = 0; i < W.Ix.Num(); ++i)
					if (S.Pressed.Num() && S.Pressed[C.Org[W.Ix[i]]]) W.Was[W.Own[i]] = true;
				if (Belt)
				{
					bool bAny = false;
					for (int32 k = 0; k < K; ++k)
					{
						float D;
						if (Belt->Closest(W.Net.Home[k], D) < 0 || D >= JfPress) continue;
						W.Tight[k] = W.Belt[k] = bAny = true;
					}
					if (bAny) W.Why.Add(TEXT("belt"));
				}
				for (int32 k = 0; k < K; ++k)
				{
					W.Was[k] = W.Was[k] && !W.Belt[k];
					W.bUntied |= (bool)W.Was[k];
				}
			}
			if (Info.Layers[Layer].Clips.Num())
			{
				W.Tight.Init(false, K);
				W.Why.Reset();
				int32 Many = 0;
				for (const FVector3f& P : Clips)
					for (int32 i = 0; i < W.Ix.Num(); ++i)
						if (FVector3f::DistSquared(C.X[W.Ix[i]], P) < .0025f)
						{
							Many += !W.Tight[W.Own[i]];
							W.Tight[W.Own[i]] = true;
							break;
						}
				if (Many) W.Why.Add(FString::Printf(TEXT("%d clips"), Many));
			}
			W.D = W.Web.Walk(W.Tight);
		}
	}
	float ToTriangles(const FVector3f& P, const FJfMesh& M, const TArray<int32>& Tris) // close enough for small parts
	{
		float B = 1e12f;
		for (int32 t : Tris)
		{
			const FVector3f A = M.Worn(M.Tri[t * 3]), E = M.Worn(M.Tri[t * 3 + 1]), F = M.Worn(M.Tri[t * 3 + 2]);
			for (int32 u = 0; u <= 6; ++u)
				for (int32 v = 0; v <= 6 - u; ++v) B = FMath::Min(B, FVector3f::DistSquared(P, (A * u + E * v + F * (6 - u - v)) / 6.f));
		}
		return FMath::Sqrt(B);
	}
} // namespace

// ------------------------------------------------------------------------------------------------ once per character
TSharedPtr<FJfSewn> JfLayers::Prepare(const FJfInfo& Info, const TArray<FVector3f>& Rest, const TArray<uint8>& Part, const TArray<int32>& Weld,
									  int32 Welds, const TArray<int32>& Tri, const TArray<FJfBone>& Bones)
{
	TSharedPtr<FJfSewn> O = MakeShared<FJfSewn>();
	FJfSewn& S = *O;
	const int32 NT = Tri.Num() / 3, NP = Info.Parts.Num();
	S.Welds = Welds;
	S.Rest.SetNumZeroed(Welds);
	S.Part.SetNumZeroed(Welds);
	S.Out.Init(FVector3f::ZeroVector, Welds);
	S.Flesh.Init(0, Welds);
	S.Pair.Init(-1, Welds);
	S.Seam.Init(-1, Welds);
	S.Spot.SetNumZeroed(Welds);
	S.Tight.SetNumZeroed(Welds);
	S.Pressed.SetNumZeroed(Welds);
	S.Far.Init(JfFar, Welds);
	S.Cover.Init(-1, Welds);
	S.NearUnder.SetNumZeroed(Welds);
	S.Solid.Init(false, NP);
	S.Lid.Init(false, NT);
	S.Clip.SetNum(Info.Layers.Num());
	for (int32 i = 0; i < Rest.Num(); ++i)
	{
		S.Rest[Weld[i]] = Rest[i];
		S.Part[Weld[i]] = Part[i];
	}
	for (int32 t = 0; t < NT; ++t)
	{
		const int32 a = Weld[Tri[t * 3]], b = Weld[Tri[t * 3 + 1]], c = Weld[Tri[t * 3 + 2]];
		const FVector3f F = (S.Rest[c] - S.Rest[a]) ^ (S.Rest[b] - S.Rest[a]);
		for (int32 w : {a, b, c}) S.Out[w] += F;
	}
	for (FVector3f& N : S.Out) N = N.GetSafeNormal(1e-12f);
	if (!Info.Layers.Num()) return O;
	auto PartOfTri = [&](int32 t) { return (int32)Part[Tri[t * 3]]; };
	TArray<TArray<int32>> Of; // welds by part
	Of.SetNum(NP);
	for (int32 w = 0; w < Welds; ++w) Of[S.Part[w]].Add(w);
	// the nearest flesh
	TArray<FVector3f> FP;
	TArray<int32> FW;
	for (int32 w = 0; w < Welds; ++w)
		if (Info.Parts[S.Part[w]].bFlesh)
		{
			FP.Add(S.Rest[w]);
			FW.Add(w);
		}
	FJfNear FG;
	FG.Build(FP, 9);
	TMap<int32, int32> FleshAt;
	auto NearFlesh = [&](const FVector3f& P)
	{
		float D;
		const int32 K = FG.Closest(P, D);
		return K >= 0 ? FW[K] : FW[0];
	};
	for (int32 w = 0; w < Welds; ++w)
		if (Info.Parts[S.Part[w]].Layer >= 0) S.Flesh[w] = NearFlesh(S.Rest[w]);
	// the two sides of the cloth, and seams
	for (int32 L = 0; L < Info.Layers.Num(); ++L)
	{
		TArray<int32> Ps;
		for (int32 p = 0; p < NP; ++p)
			if (Info.Parts[p].Layer == L && !Info.Parts[p].bRide) Ps.Add(p);
		for (int32 p : Ps)
		{
			TArray<FVector3f> P, N;
			for (int32 w : Of[p])
			{
				P.Add(S.Rest[w]);
				N.Add(S.Out[w]);
			}
			TArray<int32> J;
			OtherSide(P, N, J);
			int32 Two = 0;
			for (int32 k = 0; k < J.Num(); ++k)
				if (J[k] >= 0)
				{
					S.Pair[Of[p][k]] = Of[p][J[k]];
					++Two;
				}
			S.Solid[p] = Info.Layers[L].Stuff != EJfStuff::Plate && J.Num() && Two < .4f * J.Num() && Info.Parts[p].bWorn;
			TArray<FVector3f> Q;
			TArray<int32> Qw;
			for (int32 o : Ps)
				if (o != p)
					for (int32 w : Of[o])
					{
						Q.Add(S.Rest[w]);
						Qw.Add(w);
					}
			if (!Q.Num()) continue;
			FJfNear G;
			G.Build(Q, JfSeam);
			for (int32 w : Of[p])
			{
				float D;
				const int32 K = G.Closest(S.Rest[w], D);
				if (K >= 0 && D < JfSeam) S.Seam[w] = Qw[K];
			}
		}
		// where a strap is fixed: at the garment, and at its far end
		int32 Num = 1;
		for (int32 p : Ps)
		{
			if (!Info.Parts[p].bStrap) continue;
			TMap<int32, int32> Ren;
			for (int32 k = 0; k < Of[p].Num(); ++k) Ren.Add(Of[p][k], k);
			TArray<FIntPoint> E;
			TArray<float> Len;
			FSets U(Of[p].Num());
			for (int32 t = 0; t < NT; ++t)
				if (PartOfTri(t) == p)
					for (int32 k = 0; k < 3; ++k)
					{
						const int32 a = Ren[Weld[Tri[t * 3 + k]]], b = Ren[Weld[Tri[t * 3 + (k + 1) % 3]]];
						if (a >= b) continue;
						E.Add(FIntPoint(a, b));
						Len.Add(FVector3f::Distance(S.Rest[Of[p][a]], S.Rest[Of[p][b]]));
						U.Join(a, b);
					}
			FWeb Web;
			Web.Build(Of[p].Num(), E, Len);
			for (int32 r = 0; r < Of[p].Num(); ++r)
			{
				if (U.Find(r) != r) continue;
				TArray<bool> Root;
				Root.SetNumZeroed(Of[p].Num());
				const int32 First = Num;
				TArray<FVector3f> At;
				for (int32 k = r; k < Of[p].Num(); ++k)
				{
					const int32 w = Of[p][k];
					if (U.Find(k) != r || S.Seam[w] < 0) continue;
					Root[k] = true;
					int32 Sp = -1;
					for (int32 q = 0; q < At.Num(); ++q)
						if (Sp < 0 && FVector3f::Distance(At[q], S.Rest[w]) < JfSpot) Sp = q;
					if (Sp < 0) Sp = At.Add(S.Rest[w]);
					S.Spot[w] = First + Sp;
				}
				Num = First + At.Num();
				if (At.Num() != 1) continue;
				const TArray<float> D = Web.Walk(Root);
				float Most = 0;
				for (float d : D)
					if (d < JfFar) Most = FMath::Max(Most, d);
				for (int32 k = 0; k < D.Num(); ++k)
					if (D[k] < JfFar && D[k] > Most - 3) S.Spot[Of[p][k]] = -Num;
				++Num;
			}
		}
		// a plate is fixed at corners of its lower edge
		if (Info.Layers[L].Clips.Num())
		{
			int32 Main = -1;
			for (int32 p : Ps)
				if (Main < 0 || Of[p].Num() > Of[Main].Num()) Main = p;
			const FJfBone* A = BoneOf(Bones, TEXT("LeftArm"));
			const FJfBone* B = BoneOf(Bones, TEXT("RightArm"));
			if (Main >= 0 && A && B)
			{
				const FVector3f Left = FVector3f(A->A.X - B->A.X, A->A.Y - B->A.Y, 0).GetSafeNormal(), Front = FVector3f(0, 0, 1) ^ Left;
				for (const FString& C : Info.Layers[L].Clips)
				{
					const FVector3f D = (C == TEXT("front")	 ? Front
										 : C == TEXT("back") ? -Front
										 : C == TEXT("left") ? Left
															 : -Left) -
										FVector3f(0, 0, .35f);
					int32 Best = Of[Main][0];
					for (int32 w : Of[Main])
						if ((S.Rest[w] | D) > (S.Rest[Best] | D)) Best = w;
					S.Clip[L].Add(Best);
				}
			}
		}
	}
	for (int32 t = 0; t < NT; ++t)
	{
		if (!S.Solid[PartOfTri(t)]) continue;
		const FVector3f M = (S.Rest[Weld[Tri[t * 3]]] + S.Rest[Weld[Tri[t * 3 + 1]]] + S.Rest[Weld[Tri[t * 3 + 2]]]) / 3.f;
		const int32 F = NearFlesh(M);
		S.Lid[t] = ((M - S.Rest[F]) | S.Out[F]) < -.2f;
	}
	// what covers hidden skin and underwear
	TArray<FVector3f> UP, CP[3];
	TArray<int32> CW[3];
	for (int32 w = 0; w < Welds; ++w)
	{
		const FJfPart& Q = Info.Parts[S.Part[w]];
		if (Q.bUnder) UP.Add(S.Rest[w]);
		if (Q.bWorn && !Q.bRide && Info.Layers[Q.Layer].Stuff != EJfStuff::Plate && Info.Layers[Q.Layer].Order <= 1)
		{
			const int32 k = FMath::Clamp(Q.State, 0, 2); // each version by itself: only one of the three is worn, and only that one can come off
			CP[k].Add(S.Rest[w]);
			CW[k].Add(w);
		}
	}
	FJfNear UG, CG[3];
	UG.Build(UP, .9f);
	for (int32 k = 0; k < 3; ++k) CG[k].Build(CP[k], 6);
	for (TArray<int32>& T : S.Torn) T.Init(-1, Welds);
	for (int32 w = 0; w < Welds; ++w)
	{
		const FJfPart& Q = Info.Parts[S.Part[w]];
		if (!Q.bUnder && !Q.bBody) continue;
		float D;
		if (Q.bBody && UG.Closest(S.Rest[w], D) >= 0) S.NearUnder[w] = 1;
		for (int32 k = 0; k < 3; ++k)
			if (const int32 K = CP[k].Num() ? CG[k].Closest(S.Rest[w], D) : -1; K >= 0) (k ? S.Torn[k - 1] : S.Cover)[w] = CW[k][K];
	}
	{
		TArray<FVector3f> AP;
		TArray<int32> AW;
		for (int32 w = 0; w < Welds; ++w)
			if (const FJfPart& Q = Info.Parts[S.Part[w]]; Q.bWorn && !Q.bRide && Q.State == 0)
			{
				AP.Add(S.Rest[w]);
				AW.Add(w);
			}
		FJfNear AG;
		AG.Build(AP, 5);
		S.Over.Init(-1, Welds);
		for (int32 w = 0; w < Welds; ++w)
		{
			if (S.Cover[w] < 0) continue;
			const int32 L = Info.Parts[S.Part[S.Cover[w]]].Layer;
			float Best = 1.3f;
			AG.Each(S.Rest[w],
					[&](int32 i, float)
					{
						if (Info.Parts[S.Part[AW[i]]].Layer == L) return;
						const FVector3f D = AP[i] - S.Rest[w];
						const float Up = D | S.Out[w], Aside = (D - S.Out[w] * Up).Size();
						if (Up < -.5f || Aside >= Best) return;
						Best = Aside;
						S.Over[w] = AW[i];
					});
		}
	}
	// where small hard parts are fixed
	auto Cloud = [&](int32 p, TArray<FVector3f>& X, TArray<FIntVector>& T, TArray<FVector3f>& Mix)
	{
		TArray<int32> Ts;
		for (int32 t = 0; t < NT; ++t)
			if (PartOfTri(t) == p) Ts.Add(t);
		const int32 M = Ts.Num() < 120 ? 7 : 1;
		for (int32 t : Ts)
		{
			const FIntVector C(Weld[Tri[t * 3]], Weld[Tri[t * 3 + 1]], Weld[Tri[t * 3 + 2]]);
			for (int32 u = 0; u <= M; ++u)
				for (int32 v = 0; v <= M - u; ++v)
				{
					const FVector3f B((float)u / M, (float)v / M, (float)(M - u - v) / M);
					X.Add(S.Rest[C.X] * B.X + S.Rest[C.Y] * B.Y + S.Rest[C.Z] * B.Z);
					T.Add(C);
					Mix.Add(B);
				}
		}
	};
	for (int32 p = 0; p < NP; ++p)
	{
		const FJfPart& Q = Info.Parts[p];
		if (!Q.bRide || Q.On < 0) continue;
		TArray<FVector3f> X, Y, Mx, My;
		TArray<FIntVector> Tx, Ty;
		Cloud(p, X, Tx, Mx);
		Cloud(Q.On, Y, Ty, My);
		if (!X.Num() || !Y.Num()) continue;
		FJfNear G;
		G.Build(Y, 5);
		TArray<int32> J;
		TArray<float> D;
		float Least = 1e9f;
		for (const FVector3f& V : X)
		{
			float d;
			J.Add(G.Closest(V, d));
			D.Add(d);
			Least = FMath::Min(Least, d);
		}
		FVector3f Mid = FVector3f::ZeroVector;
		int32 Many = 0;
		for (int32 i = 0; i < X.Num(); ++i)
			if (J[i] >= 0 && D[i] < Least + .8f)
			{
				Mid += X[i];
				++Many;
			}
		if (!Many) continue;
		Mid /= (float)Many;
		int32 B = -1;
		for (int32 i = 0; i < X.Num(); ++i)
			if (J[i] >= 0 && D[i] < Least + .8f && (B < 0 || FVector3f::DistSquared(X[i], Mid) < FVector3f::DistSquared(X[B], Mid))) B = i;
		FJfJoint K;
		K.On = Q.On;
		const FIntVector a = Tx[B], b = Ty[J[B]];
		const FVector3f ma = Mx[B], mb = My[J[B]];
		const int32 As[3] = {a.X, a.Y, a.Z}, Bs[3] = {b.X, b.Y, b.Z};
		for (int32 k = 0; k < 3; ++k)
		{
			K.A[k] = As[k];
			K.B[k] = Bs[k];
			K.MixA[k] = ma[k];
			K.MixB[k] = mb[k];
		}
		S.Joint.Add(p, K);
	}
	// what holds each garment before anything is cut
	FJfMesh M;
	TArray<int32> Vert;
	Vert.Init(-1, Welds);
	for (int32 t = 0; t < NT; ++t)
	{
		if (S.Lid[t] || !Info.Parts[PartOfTri(t)].bWorn) continue;
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 w = Weld[Tri[t * 3 + k]];
			if (Vert[w] < 0)
			{
				Vert[w] = M.Pos.Add(S.Rest[w]);
				M.Part.Add(S.Part[w]);
				M.Weld.Add(w);
				M.Org.Add(w);
				M.Pair.Add(S.Pair[w]);
				M.Seam.Add(S.Seam[w]);
				M.Rim.Add(JfRimNone);
			}
			M.Tri.Add(Vert[w]);
		}
		M.Slot.Add(2);
	}
	TArray<int32> Ax;
	for (const FJfPart& Q : Info.Parts) Ax.Add(AxisOf(Q.Name));
	TMap<int32, TArray<FVector3f>> Belts;
	for (int32 Turn = 0; Turn < 2; ++Turn)
		for (int32 L = 0; L < Info.Layers.Num(); ++L)
		{
			const FJfLayer& Row = Info.Layers[L];
			if (Row.Order == 0 || (Row.Under >= 0) != (Turn == 1)) continue;
			FCloth C;
			Gather(Info, S, M, L, C);
			TArray<FVector3f> Clips;
			for (int32 w : S.Clip[L]) Clips.Add(S.Rest[w]);
			FJfNear Near;
			const TArray<FVector3f>* B = Row.Under >= 0 ? Belts.Find(Row.Under) : nullptr;
			if (B) Near.Build(*B, JfPress);
			TArray<FWork> Ws;
			Hold(Info, S, L, C, Bones, B && B->Num() ? &Near : nullptr, Clips, Ax, Ws);
			TArray<FVector3f>& Mine = Belts.FindOrAdd(L);
			for (const FWork& W : Ws)
			{
				for (int32 i = 0; i < W.Ix.Num(); ++i)
				{
					const int32 w = C.Weld[W.Ix[i]], k = W.Own[i];
					S.Tight[w] = W.Tight[k];
					S.Pressed[w] = W.Belt[k];
					S.Far[w] = W.D[k];
				}
				for (int32 k = 0; k < W.Net.Num(); ++k)
					if (W.Tight[k]) Mine.Add(W.Net.Home[k]);
			}
		}
	return O;
}

// ------------------------------------------------------------------------------------------------ after a cut
namespace
{
	/** Hangs every point of the garment on up to four points of the net. */
	// not called Tie: Unreal has a function of that name, and the compiler takes that one without a word
	void HangOnNet(const FCloth& C, const FWork& W, TArray<FJfBind>& Out)
	{
		const FJfNet& Net = W.Net;
		for (int32 i = 0; i < W.Ix.Num(); ++i)
		{
			const FVector3f P = C.X[W.Ix[i]];
			TArray<TPair<float, int32>> Near;
			const int32 o = W.Own[i];
			Near.Emplace(FVector3f::Distance(P, Net.Home[o]), o);
			for (int32 k = Net.At[o]; k < Net.At[o + 1]; ++k) Near.Emplace(FVector3f::Distance(P, Net.Home[Net.To[k]]), Net.To[k]);
			Near.Sort([](const TPair<float, int32>& a, const TPair<float, int32>& b) { return a.Key < b.Key; });
			FJfBind B;
			float Sum = 0;
			for (int32 k = 0; k < 4; ++k)
			{
				B.Share[k] = k < Near.Num() ? FMath::Square(FMath::Max(0.f, 1 - Near[k].Key / (2.1f * Net.Gap))) : 0;
				B.At[k] = k < Near.Num() ? Near[k].Value : o;
				Sum += B.Share[k];
			}
			if (Sum < 1e-6f)
			{
				B.Share[0] = Sum = 1;
			}
			for (float& s : B.Share) s /= Sum;
			Out.Add(B);
		}
	}
	/** Closes holes in a small hard part or a plate with flat fans. */
	void CloseHoles(FJfMesh& M, int32 FromTri, TArray<FJfBind>* Bind, TArray<int32>* Own)
	{
		TMap<int32, int32> Next; // by weld
		TMap<int32, int32> Vert;
		TSet<uint64> Has;
		auto Dir = [](int32 a, int32 b) { return ((uint64)(uint32)a << 32) | (uint32)b; };
		const int32 End = M.Slot.Num();
		for (int32 t = FromTri; t < End; ++t)
			for (int32 k = 0; k < 3; ++k) Has.Add(Dir(M.Weld[M.Tri[t * 3 + k]], M.Weld[M.Tri[t * 3 + (k + 1) % 3]]));
		TMap<int32, int32> SlotOf;
		for (int32 t = FromTri; t < End; ++t)
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 a = M.Tri[t * 3 + k], b = M.Tri[t * 3 + (k + 1) % 3];
				if (M.Weld[a] == M.Weld[b] || Has.Contains(Dir(M.Weld[b], M.Weld[a]))) continue;
				Next.Add(M.Weld[b], M.Weld[a]);
				Vert.Add(M.Weld[b], b);
				SlotOf.Add(M.Weld[b], M.Slot[t]);
			}
		TSet<int32> Used;
		TArray<int32> Starts;
		for (auto& N : Next) Starts.Add(N.Key);
		for (int32 s : Starts)
		{
			if (Used.Contains(s)) continue;
			TArray<int32> L;
			int32 w = s;
			while (!Used.Contains(w) && Next.Contains(w))
			{
				Used.Add(w);
				L.Add(Vert[w]);
				w = Next[w];
			}
			if (L.Num() < 3 || L.Num() > 400) continue;
			TArray<int32> New;
			for (int32 v : L)
			{
				const int32 n = M.AddFrom(M, v);
				M.Rim[n] = JfRimFiller;
				M.UV0[n] = M.UV0[L[0]];
				New.Add(n);
				if (Bind) Bind->Add(FJfBind((*Bind)[v]));
				if (Own) Own->Add(-1);
			}
			for (int32 k = 1; k + 1 < New.Num(); ++k)
			{
				M.Tri.Append({New[0], New[k], New[k + 1]});
				M.Slot.Add((uint8)SlotOf[s]);
			}
		}
	}
	/** Copies triangles of one mesh to another, each point once. */
	void CopyTriangles(const FJfMesh& From, const TArray<int32>& Tris, FJfMesh& To, TMap<int32, int32>& Ren)
	{
		for (int32 t : Tris)
		{
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 v = From.Tri[t * 3 + k];
				const int32* n = Ren.Find(v);
				To.Tri.Add(n ? *n : Ren.Add(v, To.AddFrom(From, v)));
			}
			To.Slot.Add(From.Slot[t]);
		}
	}
} // namespace

void JfLayers::Judge(const FJfInfo& Info, const FJfSewn& S, const FJfWear& Wear, const TArray<FJfBone>& Bones, TArray<FJfIsle>& Out)
{
	const FJfMesh& M = Wear.Mesh;
	TArray<int32> Ax;
	for (const FJfPart& Q : Info.Parts) Ax.Add(AxisOf(Q.Name));
	TMap<int32, TArray<FVector3f>> Belts;
	struct FPlace // where one island of cloth ended up
	{
		int32 Isle;
		TArray<int32> Verts; // of the mesh in Wear
	};
	TArray<TArray<FPlace>> Placed;
	Placed.SetNum(Info.Layers.Num());
	TArray<TArray<int32>> TrisOf; // of small hard parts
	TrisOf.SetNum(Info.Parts.Num());
	TArray<bool> Cut; // by garment: something of it was cut, now or before
	Cut.Init(false, Info.Layers.Num());
	for (int32 v = 0; v < M.Num(); ++v)
		if (M.Rim[v] != JfRimNone && M.Rim[v] != JfRimFiller) Cut[Info.Parts[M.Part[v]].Layer] = true;
	TArray<TArray<int32>> Whole; // triangles of the ones that were not
	Whole.SetNum(Info.Layers.Num());
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const FJfPart& Q = Info.Parts[M.Part[M.Tri[t * 3]]];
		if (!Cut[Q.Layer] && (Info.Layers[Q.Layer].Under < 0 || !Cut[Info.Layers[Q.Layer].Under]))
			Whole[Q.Layer].Add(t);
		else if (Q.bRide)
			TrisOf[M.Part[M.Tri[t * 3]]].Add(t);
	}

	for (int32 Turn = 0; Turn < 2; ++Turn)
		for (int32 L = 0; L < Info.Layers.Num(); ++L)
		{
			const FJfLayer& Row = Info.Layers[L];
			if (Row.Order == 0 || (Row.Under >= 0) != (Turn == 1)) continue;
			TArray<FVector3f>& Mine = Belts.FindOrAdd(L);
			if (!Cut[L] && (Row.Under < 0 || !Cut[Row.Under])) // the blade missed it, so it stays as it was
			{
				if (!Whole[L].Num()) continue;
				FJfIsle& I = Out.AddDefaulted_GetRef();
				I.Layer = L;
				I.bHeld = true;
				I.Why = TEXT("untouched");
				TMap<int32, int32> Ren, Vote;
				CopyTriangles(M, Whole[L], I.Mesh, Ren);
				for (auto& R : Ren)
				{
					if (Wear.Host[R.Key] >= 0) ++Vote.FindOrAdd(Wear.Host[R.Key]);
					if (S.Tight[M.Org[R.Key]]) Mine.Add(M.Worn(R.Key));
				}
				int32 Most = 0;
				for (auto& V : Vote)
					if (V.Value > Most)
					{
						Most = V.Value;
						I.Host = V.Key;
					}
				continue;
			}
			FCloth C;
			Gather(Info, S, M, L, C);
			if (!C.X.Num()) continue;
			// clips that are still whole
			TArray<FVector3f> Clips;
			TArray<int32> Broken;
			for (int32 w : S.Clip[L])
			{
				const int32* i = C.Local.Find(w);
				if (!i || C.Rim[*i] == JfRimBrokenClip) continue;
				bool bHit = false;
				for (int32 k = 0; k < C.X.Num() && !bHit; ++k)
					bHit = (C.Rim[k] == JfRimNewDown || C.Rim[k] == JfRimNewUp) && FVector3f::Distance(C.X[k], C.X[*i]) <= JfClip;
				if (bHit)
					Broken.Add(w);
				else
					Clips.Add(C.X[*i]);
			}
			const TArray<FVector3f> Before = C.X;
			Pinch(C);
			FJfNear Near;
			const TArray<FVector3f>* B = Row.Under >= 0 ? Belts.Find(Row.Under) : nullptr;
			if (B) Near.Build(*B, JfPress);
			TArray<FWork> Ws;
			Hold(Info, S, L, C, Bones, B && B->Num() ? &Near : nullptr, Clips, Ax, Ws);
			TArray<int32> WorkOf;
			WorkOf.Init(-1, C.X.Num());
			TArray<int32> Inside;
			Inside.Init(-1, C.X.Num());
			for (int32 i = 0; i < Ws.Num(); ++i)
				for (int32 k = 0; k < Ws[i].Ix.Num(); ++k)
				{
					WorkOf[Ws[i].Ix[k]] = i;
					Inside[Ws[i].Ix[k]] = k;
				}
			TArray<int32> Pressed;
			Pressed.Init(-1, C.X.Num());
			for (const FIntPoint& z : C.Zero)
				if (C.Rim[z.X] == JfRimNewDown || C.Rim[z.X] == JfRimNewUp) Pressed[z.X] = z.Y;
			TArray<TArray<int32>> Tris;
			Tris.SetNum(Ws.Num());
			for (int32 t = 0; t < M.Slot.Num(); ++t)
			{
				const FJfPart& Q = Info.Parts[M.Part[M.Tri[t * 3]]];
				if (Q.Layer == L && !Q.bRide) Tris[WorkOf[C.Local[M.Weld[M.Tri[t * 3]]]]].Add(t);
			}
			for (int32 i = 0; i < Ws.Num(); ++i)
			{
				FWork& W = Ws[i];
				for (int32 k = 0; k < W.Net.Num(); ++k)
					if (W.Tight[k]) Mine.Add(W.Net.Home[k]);
				const int32 Me = Out.AddDefaulted();
				FJfIsle& I = Out[Me];
				I.Layer = L;
				I.bHeld = Any(W.Tight);
				I.Why = FString::Join(W.Why, TEXT(", "));
				// how alive each point is
				const int32 K = W.Net.Num();
				TArray<bool> Rim, Lost, Still;
				TArray<float> Was, D0;
				TArray<int32> Many;
				Rim.SetNumZeroed(K);
				Was.SetNumZeroed(K);
				D0.SetNumZeroed(K);
				Many.SetNumZeroed(K);
				bool bTouched = false, bFresh = false;
				for (int32 k = 0; k < W.Ix.Num(); ++k)
				{
					const int32 o = W.Own[k], w = C.Org[W.Ix[k]];
					Was[o] += S.Tight[w];
					D0[o] += FMath::Min(S.Far[w], 1e4f);
					++Many[o];
					const uint8 r = C.Rim[W.Ix[k]];
					if (r == JfRimNewDown || r == JfRimNewUp || r == JfRimOld) Rim[o] = bTouched = true;
					bFresh |= r == JfRimNewDown || r == JfRimNewUp;
				}
				for (int32 k = 0; k < K; ++k) Lost.Add(Was[k] > .5f * Many[k] && !W.Tight[k]);
				const TArray<float> De = W.Web.Walk(Rim);
				if (Any(Lost)) // only where the blade was, or where a strap or a belt let go. Anything else is rounding
				{
					FSets U(K);
					for (const FIntPoint& e : W.Net.Link)
						if (Lost[e.X] && Lost[e.Y]) U.Join(e.X, e.Y);
					TSet<int32> Real;
					for (int32 k = 0; k < K; ++k)
						if (Lost[k] && (De[k] < 3 || W.Was[k])) Real.Add(U.Find(k));
					for (int32 k = 0; k < K; ++k) Lost[k] = Lost[k] && Real.Contains(U.Find(k));
				}
				for (int32 k = 0; k < K; ++k) Still.Add(W.Tight[k] || (Was[k] > .5f * Many[k] && !Lost[k]));
				const TArray<float> Dl = W.Web.Walk(Lost), D1 = W.Web.Walk(Still);
				bool bAny = false;
				for (int32 k = 0; k < K; ++k)
				{
					float a = 1 - Smooth((De[k] / JfEdge - .12f) / .88f);
					a = FMath::Max(a, 1 - Smooth(Dl[k] / JfLost));
					a = FMath::Max(a, Smooth((D1[k] - D0[k] / Many[k] - 2) / 6));
					if (Lost[k] || !I.bHeld) a = 1;
					if (W.Ends[k]) a = 0;
					I.Alive.Add(a);
					bAny |= a > .02f;
				}
				I.bMoves = bAny && (bTouched || W.bUntied || !I.bHeld);
				I.bHard = Row.Stuff == EJfStuff::Plate;
				if (I.bHard)
				{
					int32 Pins = 0;
					for (int32 k = 0; k < K; ++k) Pins += W.Tight[k];
					I.bMoves = !I.bHeld || (Row.Clips.Num() && Pins < 2);
					for (int32 k = 0; k < K; ++k) I.Alive[k] = I.bMoves && !W.Tight[k] ? 1 : 0;
				}
				else if (K < 4 || W.Ix.Num() < 12) // a scrap
				{
					I.bHard = true;
					I.bMoves = !I.bHeld;
				}
				// the piece of body it stays with
				TMap<int32, int32> Vote;
				FPlace& Pl = Placed[L].AddDefaulted_GetRef();
				Pl.Isle = Me;
				TMap<int32, int32> Ren;
				CopyTriangles(M, Tris[i], I.Mesh, Ren);
				TArray<FJfBind> Ties;
				HangOnNet(C, W, Ties);
				I.Bind.SetNum(I.Mesh.Num());
				I.Own.Init(-1, I.Mesh.Num());
				for (auto& R : Ren)
				{
					const int32* Lo = C.Local.Find(M.Weld[R.Key]);
					const int32 c = Lo ? *Lo : -1, k = Inside.IsValidIndex(c) ? Inside[c] : -1, n = R.Value;
					if (!Ties.IsValidIndex(k) || !I.Bind.IsValidIndex(n) || !I.Own.IsValidIndex(n) || !W.Own.IsValidIndex(k))
					{
						UE_LOG(LogTemp, Error,
							   TEXT("JonF layer: %s island %d of %d lost point %d. local %d of %d, inside %d of %d, new %d of %d, own %d"), *Row.Name,
							   i, Ws.Num(), R.Key, c, C.X.Num(), k, Ties.Num(), n, I.Bind.Num(), W.Own.Num());
						continue;
					}
					I.Bind[n] = Ties[k];
					I.Own[n] = W.Own[k];
					if (!I.Mesh.Flat.Num()) I.Mesh.Flat = I.Mesh.Pos;
					const FVector3f Shift = C.X[c] - Before[c];
					I.Mesh.Flat[n] += Shift;
					I.Mesh.Pos[n] += Shift;
					if (Wear.Host[R.Key] >= 0 && (!I.bHeld || W.Tight[W.Own[k]])) ++Vote.FindOrAdd(Wear.Host[R.Key]);
					Pl.Verts.Add(R.Key);
					if (Broken.Contains(I.Mesh.Weld[n])) I.Mesh.Rim[n] = JfRimBrokenClip;
				}
				int32 Most = 0;
				for (auto& V : Vote)
					if (V.Value > Most)
					{
						Most = V.Value;
						I.Host = V.Key;
					}
				// remember which points were pressed together at the new edge
				for (auto& R : Ren)
				{
					const int32 c = C.Local[M.Weld[R.Key]];
					if (Pressed[c] >= 0 && I.Mesh.Pair[R.Value] < 0) I.Mesh.Pair[R.Value] = C.Weld[Pressed[c]];
				}
				// trousers made as one filled block get an inside
				if ((I.bMoves || bTouched) && !I.bHard)
				{
					const int32 T0 = I.Mesh.Slot.Num();
					TMap<int32, FVector3f> Nm;
					TMap<int32, int32> In;
					for (int32 t = 0; t < T0; ++t)
					{
						const int32 a = I.Mesh.Tri[t * 3], b = I.Mesh.Tri[t * 3 + 1], c = I.Mesh.Tri[t * 3 + 2];
						if (!S.Solid[I.Mesh.Part[a]]) continue;
						const FVector3f F = (I.Mesh.Flat[c] - I.Mesh.Flat[a]) ^ (I.Mesh.Flat[b] - I.Mesh.Flat[a]);
						for (int32 v : {a, b, c}) Nm.FindOrAdd(I.Mesh.Weld[v], FVector3f::ZeroVector) += F;
					}
					for (int32 t = 0; t < T0 && Nm.Num(); ++t)
					{
						if (!S.Solid[I.Mesh.Part[I.Mesh.Tri[t * 3]]]) continue;
						for (int32 k = 2; k >= 0; --k)
						{
							const int32 v = I.Mesh.Tri[t * 3 + k];
							int32* n = In.Find(v);
							if (!n)
							{
								n = &In.Add(v, I.Mesh.AddFrom(I.Mesh, v));
								const FJfBind Same = I.Bind[v];
								I.Bind.Add(Same);
								I.Own.Add(-1);
								const uint8 r = I.Mesh.Rim[v];
								if (r == JfRimNone) I.Mesh.Flat[*n] -= Nm[I.Mesh.Weld[v]].GetSafeNormal(1e-12f) * JfLining;
								I.Mesh.Rim[*n] = JfRimFiller;
							}
							I.Mesh.Tri.Add(*n);
						}
						const uint8 Its = I.Mesh.Slot[t]; // copied first: Unreal stops when a list adds a part of itself
						I.Mesh.Slot.Add(Its);
					}
				}
				if (I.bHard && bFresh) CloseHoles(I.Mesh, 0, &I.Bind, &I.Own);
				I.Net = MoveTemp(W.Net);
			}
		}

	// buckles, pockets, rivets and tools: each half stays only if it still holds the spot where it was fixed
	struct FBit
	{
		TArray<int32> Tris;
		int32 Isle = -1, Loose = -1; // rides on this island, or belongs to this heap of loose bits
		FJfRide Ride;
	};
	TMap<int32, TArray<FBit>> Bits;
	TMap<int32, int32> At; // weld to point
	for (int32 v = 0; v < M.Num(); ++v)
		if (Info.Parts[M.Part[v]].bWorn && !At.Contains(M.Weld[v])) At.Add(M.Weld[v], v);
	auto Spot = [&](const int32* W, const float* Mix, FVector3f& P)
	{
		float Sum = 0;
		P = FVector3f::ZeroVector;
		for (int32 k = 0; k < 3; ++k)
			if (const int32* v = At.Find(W[k]))
			{
				P += M.Worn(*v) * (Mix[k] + 1e-4f);
				Sum += Mix[k] + 1e-4f;
			}
		if (Sum > 0) P /= Sum;
		return Sum > 0;
	};
	int32 Heaps = 0;
	TFunction<void(int32)> Fix = [&](int32 p)
	{
		if (Bits.Contains(p)) return;
		Bits.Add(p);
		if (!TrisOf[p].Num()) return;
		const FJfJoint* J = S.Joint.Find(p);
		if (J && Info.Parts[J->On].bRide) Fix(J->On);
		TArray<FBit> Mine;
		TMap<int32, int32> Ren;
		for (int32 t : TrisOf[p])
			for (int32 k = 0; k < 3; ++k) Ren.FindOrAdd(M.Weld[M.Tri[t * 3 + k]], Ren.Num());
		FSets U(Ren.Num());
		for (int32 t : TrisOf[p])
			for (int32 k = 1; k < 3; ++k) U.Join(Ren[M.Weld[M.Tri[t * 3]]], Ren[M.Weld[M.Tri[t * 3 + k]]]);
		TMap<int32, int32> Which;
		for (int32 t : TrisOf[p])
		{
			const int32 r = U.Find(Ren[M.Weld[M.Tri[t * 3]]]);
			const int32* w = Which.Find(r);
			const int32 n = w ? *w : Which.Add(r, Mine.AddDefaulted());
			Mine[n].Tris.Add(t);
		}
		FVector3f A, B;
		int32 Best = -1;
		if (J && Spot(J->A, J->MixA, A) && Spot(J->B, J->MixB, B))
		{
			float Least = 1e9f;
			for (int32 i = 0; i < Mine.Num(); ++i)
			{
				const float D = ToTriangles(A, M, Mine[i].Tris);
				if (D < Least)
				{
					Least = D;
					Best = i;
				}
			}
			if (Least > 2) Best = -1;
		}
		if (Best >= 0)
		{
			FBit& Mb = Mine[Best];
			FVector3f Mid = FVector3f::ZeroVector;
			for (int32 t : Mb.Tris) Mid += M.Worn(M.Tri[t * 3]) / (float)Mb.Tris.Num();
			if (Info.Parts[J->On].bRide)
			{
				const FBit* Host = nullptr;
				float Least = 3;
				for (const FBit& H : Bits[J->On])
				{
					const float D = ToTriangles(B, M, H.Tris);
					if (D < Least)
					{
						Least = D;
						Host = &H;
					}
				}
				if (Host)
				{
					Mb.Isle = Host->Isle;
					Mb.Loose = Host->Loose;
					Mb.Ride = Host->Ride;
				}
			}
			else
			{
				float Least = 1e9f;
				for (const FPlace& Pl : Placed[Info.Parts[p].Layer])
					for (int32 v : Pl.Verts)
					{
						const float D = FVector3f::Distance(M.Worn(v), B);
						if (D < 3 && D + .05f * FVector3f::Distance(M.Worn(v), Mid) < Least)
						{
							Least = D + .05f * FVector3f::Distance(M.Worn(v), Mid);
							Mb.Isle = Pl.Isle;
						}
					}
				if (Mb.Isle >= 0)
				{
					const TArray<FVector3f>& H = Out[Mb.Isle].Net.Home;
					for (int32 k = 0; k < 3; ++k)
					{
						int32 N = -1;
						for (int32 i = 0; i < H.Num(); ++i)
							if ((k < 1 || i != Mb.Ride.At[0]) && (k < 2 || i != Mb.Ride.At[1]) &&
								(N < 0 || FVector3f::DistSquared(H[i], B) < FVector3f::DistSquared(H[N], B)))
								N = i;
						Mb.Ride.At[k] = N >= 0 ? N : Mb.Ride.At[0];
					}
				}
			}
		}
		for (FBit& b : Mine)
			if (b.Isle < 0 && b.Loose < 0) b.Loose = Heaps++;
		Bits[p] = MoveTemp(Mine);
	};
	for (int32 p = 0; p < Info.Parts.Num(); ++p) Fix(p);
	TMap<int32, int32> HeapAt;
	for (auto& P : Bits)
		for (const FBit& b : P.Value)
		{
			int32 To = b.Isle;
			if (To < 0)
			{
				if (const int32* h = HeapAt.Find(b.Loose))
					To = *h;
				else
				{
					To = HeapAt.Add(b.Loose, Out.AddDefaulted());
					FJfIsle& N = Out[To];
					N.Layer = Info.Parts[P.Key].Layer;
					N.bMoves = N.bHard = true;
					N.Net.Home.Add(M.Worn(M.Tri[b.Tris[0] * 3]));
					N.Net.At = {0, 0};
					N.Alive.Add(1);
					N.Why = TEXT("broke off");
					N.Host = FMath::Max(0, Wear.Host[M.Tri[b.Tris[0] * 3]]);
				}
			}
			FJfIsle& I = Out[To];
			FJfBind Bd;
			Bd.Ride = I.Rides.Add(b.Ride);
			const int32 T0 = I.Mesh.Slot.Num();
			TMap<int32, int32> Ren;
			CopyTriangles(M, b.Tris, I.Mesh, Ren);
			while (I.Bind.Num() < I.Mesh.Num())
			{
				I.Bind.Add(Bd);
				I.Own.Add(-1);
			}
			CloseHoles(I.Mesh, T0, &I.Bind, &I.Own);
		}
	for (FJfIsle& I : Out)
	{
		if (!I.Mesh.Flat.Num()) I.Mesh.Flat = I.Mesh.Pos;
		for (uint8& r : I.Mesh.Rim)
			if (r == JfRimNewDown || r == JfRimNewUp) r = JfRimOld;
	}
}
int32 JfLayers::Uncover(const FJfInfo& Info, const FJfSewn& S, const TSet<int32>& Open, FJfMesh& M)
{
	int32 Many = 0;
	TSet<int32> Here; // clothes that are part of this very mesh
	for (int32 v = 0; v < M.Num(); ++v)
		if (Info.Parts[M.Part[v]].bWorn) Here.Add(M.Org[v]);
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		if (M.Slot[t] != 7) continue;
		bool bOpen = false, bUnder = true, bOver = S.Over.Num() > 0;
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 w = M.Org[M.Tri[t * 3 + k]];
			for (const TArray<int32>* C : {&S.Cover, &S.Torn[0], &S.Torn[1]}) bOpen |= (*C)[w] >= 0 && Open.Contains((*C)[w]);
			bUnder &= S.NearUnder[w] != 0;
			bOver = bOver && S.Over[w] >= 0 && Here.Contains(S.Over[w]) && !Open.Contains(S.Over[w]);
		}
		if (!bOpen || bOver) continue; // another garment still lies over it
		const FJfPart& Q = Info.Parts[M.Part[M.Tri[t * 3]]];
		if (Q.bBody && bUnder) continue; // underwear covers this. It stays hidden for good
		M.Slot[t] = Q.bBody ? 0 : 2;
		++Many;
	}
	return Many;
}

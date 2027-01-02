#include "JfShape.h"
#include "Async/ParallelFor.h"
#include "HAL/PlatformTime.h"

static constexpr float JfShown = .15f; // how loose cloth must be before what is under it is drawn

TArray<FVector> JfShape::Spread(const TArray<FVector>& P, int32 Want)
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
/** Points for one collision shape. Flat or thin ones get a little thickness, because the physics cannot build a shape without any. */
static TArray<FVector> JfSolid(const TArray<FVector>& P, int32 Want)
{
	TArray<FVector> Q = JfShape::Spread(P, Want);
	auto Box = [&]
	{
		const FBox B(P);
		const FVector E = B.GetExtent().ComponentMax(FVector(.5)), C = B.GetCenter();
		TArray<FVector> O;
		for (int32 k = 0; k < 8; ++k) O.Add(C + E * FVector(k & 1 ? 1 : -1, k & 2 ? 1 : -1, k & 4 ? 1 : -1));
		return O;
	};
	if (Q.Num() < 4) return Box();
	FVector Far = Q[0], N = FVector::ZeroVector;
	for (const FVector& V : Q)
		if (FVector::DistSquared(V, Q[0]) > FVector::DistSquared(Far, Q[0])) Far = V;
	for (const FVector& V : Q)
		if (const FVector X = (Far - Q[0]) ^ (V - Q[0]); X.SizeSquared() > N.SizeSquared()) N = X;
	if (N.Size() < .3 * FVector::Dist(Far, Q[0]) || !N.Normalize()) return Box(); // as thin as a thread
	double Lo = 0, Hi = 0;
	for (const FVector& V : Q)
	{
		const double d = (V - Q[0]) | N;
		Lo = FMath::Min(Lo, d);
		Hi = FMath::Max(Hi, d);
	}
	if (Hi - Lo > .5) return Q;
	TArray<FVector> O;
	for (const FVector& V : Q)
	{
		O.Add(V + N * .3);
		O.Add(V - N * .3);
	}
	return O;
}
TArray<FVector> JfShape::Solid(const TArray<FVector>& P, int32 Want)
{
	return JfSolid(P, Want);
}
static void JfInk(FJfSection& Ink, const FJfSection& F)
{
	const int32 B0 = Ink.V.Num();
	Ink.V.Append(F.V);
	Ink.N.Append(F.N);
	Ink.A.Append(F.A);
	Ink.B.Append(F.B);
	Ink.C.Append(F.C);
	for (int32 i : F.T) Ink.T.Add(B0 + i);
}
void FJfShape::Make(const FJfInfo& Info, const FJfSewn* Sewn, const TSet<int32>& Gone, FJfChunk&& Chunk)
{
	Mesh = MoveTemp(Chunk.Mesh);
	Caps = MoveTemp(Chunk.Caps);
	bFront = Chunk.bFront;
	const int32 NV = Mesh.Num(), NT = Mesh.Slot.Num();
	// shading: smooth across every seam, flat on hard parts
	TArray<FVector> Acc, Face;
	TArray<int32> Same; // points with the same weld share one sum
	{
		TMap<int32, int32> First;
		First.Reserve(NV);
		Same.SetNumUninitialized(NV);
		for (int32 i = 0; i < NV; ++i)
		{
			const int32* Q = First.Find(Mesh.Weld[i]);
			Same[i] = Q ? *Q : First.Add(Mesh.Weld[i], i);
		}
	}
	Acc.Init(FVector::ZeroVector, NV);
	Face.SetNumUninitialized(NT);
	for (int32 t = 0; t < NT; ++t)
	{
		const FVector A(Mesh.Pos[Mesh.Tri[t * 3]]), B(Mesh.Pos[Mesh.Tri[t * 3 + 1]]), C(Mesh.Pos[Mesh.Tri[t * 3 + 2]]);
		Face[t] = (C - A) ^ (B - A);
		for (int32 k = 0; k < 3; ++k) Acc[Same[Mesh.Tri[t * 3 + k]]] += Face[t];
	}
	int32 Many[7] = {0};
	for (uint8 S : Mesh.Slot)
		if (S < 7) ++Many[S];
	TArray<FJfSection> Made;
	Made.SetNum(7);
	ParallelFor(
		7,
		[&](int32 S)
		{
			if (!Many[S]) return;
			FJfSection& F = Made[S];
			F.Slot = S;
			TArray<int32> Map;
			Map.Init(-1, NV);
			F.T.Reserve(Many[S] * 3);
			for (TArray<FVector>* Q : {&F.V, &F.N}) Q->Reserve(Many[S] * 2);
			for (TArray<FVector2D>* Q : {&F.A, &F.B, &F.C, &F.D}) Q->Reserve(Many[S] * 2);
			for (int32 t = 0; t < NT; ++t)
			{
				if (Mesh.Slot[t] != S) continue;
				const bool bSm = Info.Parts[Mesh.Part[Mesh.Tri[t * 3]]].bSmooth;
				for (int32 k = 0; k < 3; ++k)
				{
					const int32 i = Mesh.Tri[t * 3 + k];
					if (bSm && Map[i] >= 0)
					{
						F.T.Add(Map[i]);
						continue;
					}
					const int32 n = F.V.Add(FVector(Mesh.Pos[i]));
					F.Point.Add(i);
					F.N.Add((bSm ? Acc[Same[i]] : Face[t]).GetSafeNormal());
					F.A.Add(FVector2D(Mesh.UV0[i]));
					F.B.Add(FVector2D(
						Mesh.UV1[i].X + 8,
						Mesh.UV1[i].Y)); // + 8: the material never hides this one, see HideParts. + 4 would also draw it closer, like loose clothes
					F.C.Add(FVector2D(Mesh.UV2[i]));
					F.D.Add(FVector2D(Mesh.UV3[i]));
					F.T.Add(n);
					if (bSm) Map[i] = n;
				}
			}
		});
	for (FJfSection& F : Made)
	{
		if (!F.T.Num()) continue;
		if (F.Slot != 6) JfInk(Ink, F);
		Faces.Add(MoveTemp(F));
	}
	auto FleshPart = [&](int32 Weld) { return Sewn && Sewn->Flesh.IsValidIndex(Weld) ? (int32)Sewn->Part[Sewn->Flesh[Weld]] : -1; };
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
	TArray<uint8> Foot; // 1 and 2: left and right sole. 3: the rest of a boot or a shin
	for (const FJfPart& Q : Info.Parts)
		Foot.Add(Q.Name.StartsWith(TEXT("Boot_L_Sole"))									  ? 1
				 : Q.Name.StartsWith(TEXT("Boot_R_Sole"))								  ? 2
				 : Q.Name.StartsWith(TEXT("Boot")) || Q.Name.StartsWith(TEXT("Leg_Shin")) ? 3
																						  : 0);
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
		const uint8 Pt = Mesh.Part[i];
		const int32 Fw = Info.Parts[Pt].bWorn && !PartHull[Pt] && Mesh.Org.IsValidIndex(i) ? FleshPart(Mesh.Org[i]) : -1;
		if (const FHullOf* H = PartHull[Fw >= 0 ? Fw : Pt])
		{
			Hull.FindOrAdd(H->Group).Add(P);
			Split.Add(H->Group, H->Pieces);
		}
		if (NV < 1500 || i % 6 == 0) All.Add(P);
		if (Foot[Pt] == 1 || Foot[Pt] == 2)
		{
			bFoot[Foot[Pt] - 1] = true;
			FootMiddle += P;
			++Soles;
		}
		bFeet |= Foot[Pt] > 0;
	}
	for (auto& H : Hull)
		if (H.Value.Num() > 12)
		{
			TArray<FVector> Q;
			for (int32 i = 0; i < H.Value.Num(); i += FMath::Max(1, H.Value.Num() / 1200)) Q.Add(H.Value[i]);
			const TArray<FVector> Mid = JfShape::Spread(Q, Split[H.Key]);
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
				if (P.Num() > 7) Hulls.Add(JfSolid(P, 40));
		}
	if (!Hulls.Num()) Hulls.Add(JfSolid(All, 32));
	if (Soles) FootMiddle /= Soles;
	Spread = JfShape::Spread(All, 40);
	Cloud.Build(Info, Mesh, Gone);
}
void FJfHang::Make(const FJfInfo& Info, FJfIsle&& In)
{
	Isle = MoveTemp(In);
	const FJfMesh& M = Isle.Mesh;
	bSoft = Isle.bMoves && Isle.Net.Num() > 0;
	// each place once
	TMap<int64, int32> Seen;
	for (int32 v = 0; v < M.Num(); ++v)
	{
		const int64 K = (int64)M.Weld[v] * 1024 + (M.Rim[v] == JfRimFiller ? 512 : 0) + M.Part[v];
		int32* P = Seen.Find(K);
		if (!P)
		{
			P = &Seen.Add(K, Worn.Num());
			Worn.Add(M.Worn(v));
			Pos.Add(FVector(M.Pos[v]));
			Out.Add(FVector3f::ZeroVector);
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
			Out[PointOf[v]] += F;
		}
	}
	TArray<int32> Map;
	Map.SetNumUninitialized(M.Num());
	for (int32 S = 0; S < 7; ++S)
	{
		FJfSection F;
		F.Slot = S;
		for (int32& m : Map) m = -1;
		for (int32 t = 0; t < M.Slot.Num(); ++t)
			if (M.Slot[t] == S)
				for (int32 k = 0; k < 3; ++k)
				{
					const int32 v = M.Tri[t * 3 + k];
					if (Map[v] >= 0)
					{
						F.T.Add(Map[v]);
						continue;
					}
					const FVector3f Nm = (Info.Parts[M.Part[v]].bSmooth ? Out[PointOf[v]] : Flat[v]).GetSafeNormal(1e-12f);
					Map[v] = F.V.Add(FVector(M.Pos[v]));
					F.T.Add(Map[v]);
					F.N.Add(FVector(Nm));
					F.Point.Add(PointOf[v]);
					F.Way.Add(Nm);
					F.A.Add(FVector2D(M.UV0[v]));
					// read by the materials, see HIDE in import_unreal.py: 4 and up is never hidden, 4 to 8 is also drawn a little closer
					F.B.Add(FVector2D(M.UV1[v].X + (Isle.bHeld && bSoft ? 4 : 8), M.UV1[v].Y));
					F.C.Add(FVector2D(M.UV2[v]));
					F.D.Add(FVector2D(M.UV3[v]));
				}
		if (!F.T.Num()) continue;
		if (S < 6) JfInk(Ink, F);
		Faces.Add(MoveTemp(F));
	}
}
bool JfShape::Trace(const FJfMesh& M, const FTransform& T, const FVector& From, const FVector& Dir, FJfHit& Out)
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
			Out.Part = M.Part[a];
			Out.At = From + Dir * d;
			FVector N = T.TransformVectorNoScale((E1 ^ E2).GetSafeNormal());
			Out.Normal = (N | Dir) > 0 ? -N : N;
			Out.Soft = FMath::Max3(M.UV1[a].Y, M.UV1[b].Y, M.UV1[c].Y);
			bHit = true;
		}
	}
	return bHit;
}
TSharedPtr<FJfHang> JfShape::Under(const FJfInfo& Info, const FJfSewn& S, const TSet<int32>& Gone, FJfMesh M)
{
	if (!Gone.Num()) return nullptr;
	const TArray<uint8> Was = M.Slot;
	if (!JfLayers::Uncover(Info, S, Gone, M)) return nullptr;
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
	int32 Last = 0;
	for (int32 t = 0; t < M.Slot.Num(); ++t) Last += Info.Parts[M.Part[M.Tri[t * 3]]].bUnder;
	UE_LOG(LogTemp, Display, TEXT("JonF uncovered: %d pieces of skin and %d of underwear"), M.Slot.Num() - Last, Last);
	FJfIsle I;
	I.Mesh.Append(M, true);
	I.bHeld = true;
	TSharedPtr<FJfHang> H = MakeShared<FJfHang>();
	H->Make(Info, MoveTemp(I));
	return H;
}
/** Where a bone was cut, a short clean end of it stands out of the smaller piece. The cut faces themselves are closed, so nothing deeper is ever
 * seen. */
static void JfStubs(TArray<FJfChunk>& Chunks, const TArray<FJfBone>& Bones, const FVector& C, const FVector& N, const FJfMesh& From, int32 One,
					int32& Welds)
{
	auto Shows = [](const FJfCap& K, const FVector& X) // is this point on the painted part of the cut face
	{
		if (!K.Art.Num() || K.Pos.Num() < 3 || FMath::Abs((X - K.Pos[0]) | K.Normal) > .5) return false;
		for (int32 t = 0; t + 2 < K.Pos.Num(); t += 3)
		{
			const FVector W = FMath::ComputeBaryCentric2D(X, K.Pos[t], K.Pos[t + 1], K.Pos[t + 2]);
			if (W.X < -.001 || W.Y < -.001 || W.Z < -.001) continue;
			const FVector2D U = K.UV[t] * W.X + K.UV[t + 1] * W.Y + K.UV[t + 2] * W.Z;
			const int32 x = FMath::Clamp((int32)(U.X * K.Wide), 0, K.Wide - 1), y = FMath::Clamp((int32)(U.Y * K.High), 0, K.High - 1);
			return K.Art.IsValidIndex(y * K.Wide + x) && K.Art[y * K.Wide + x].A > 127;
		}
		return false;
	};
	for (const FJfBone& B : Bones)
	{
		const double a = (B.A - C) | N, b = (B.B - C) | N;
		const FVector Way = (B.B - B.A).GetSafeNormal();
		if (a * b >= 0 || FMath::Abs(Way | N) < .45) continue;
		const FVector X = FMath::Lerp(B.A, B.B, a / (a - b));
		int32 Best = -1, Out = 1;
		for (int32 i = 0; i < Chunks.Num(); ++i)
			for (const FJfCap& K : Chunks[i].Caps)
				if (FMath::Abs(K.Normal | N) > .999 && Shows(K, X) && (Best < 0 || Chunks[i].Mesh.Num() < Chunks[Best].Mesh.Num()))
				{
					Best = i;
					Out = (K.Normal | N) > 0 ? 1 : -1;
				}
		if (Best < 0) continue;
		FJfMesh& M = Chunks[Best].Mesh;
		int32 Near = -1; // the stub belongs to the skin around it
		double Bd = 1e18;
		for (int32 i = 0; i < M.Num(); ++i)
			if (const double d = FVector::DistSquared(FVector(M.Pos[i]), X); d < Bd)
			{
				Bd = d;
				Near = i;
			}
		if (Near < 0) continue;
		const int32 Ref = M.Weld[Near];
		constexpr int32 Sides = 9;
		const FVector P = (Way ^ (FMath::Abs(Way.Z) < .9 ? FVector::UpVector : FVector::ForwardVector)).GetSafeNormal(), Q = Way ^ P;
		const double Lift = (Way | N) * Out;
		const int32 First = M.Num();
		auto Add = [&](const FVector& At)
		{
			const int32 i = M.AddFrom(From, One);
			M.Pos[i] = FVector3f(At);
			if (M.Flat.IsValidIndex(i)) M.Flat[i] = M.Pos[i];
			M.Weld[i] = Welds++;
			M.Ref[i] = Ref;
			M.RefDist[i] = 1;
			return i;
		};
		for (int32 r = 0; r < 3; ++r) // below the face, the rim, and a slightly smaller top
			for (int32 k = 0; k < Sides; ++k)
			{
				const double w = 2 * PI * k / Sides, R = B.Radius * (r == 2 ? .82 : .97);
				const FVector V = X + (P * FMath::Cos(w) + Q * FMath::Sin(w)) * R;
				Add(V + Way * ((((r == 0 ? -.3 : r == 1 ? .48 : .62) * Out) - ((V - X) | N)) / (Way | N)));
			}
		const int32 Low = Add(X - Way * (.3 / Lift)), High = Add(X + Way * (.62 / Lift));
		auto Face = [&](int32 i, int32 j, int32 k, const FVector& To)
		{
			const FVector F = (FVector(M.Pos[k]) - FVector(M.Pos[i])) ^ (FVector(M.Pos[j]) - FVector(M.Pos[i]));
			if ((F | To) < 0) Swap(j, k);
			M.Tri.Append({i, j, k});
			M.Slot.Add(2);
		};
		for (int32 k = 0; k < Sides; ++k)
		{
			const int32 n = (k + 1) % Sides;
			for (int32 r = 0; r < 2; ++r)
			{
				const int32 i = First + r * Sides + k, j = First + r * Sides + n, u = i + Sides, v = j + Sides;
				const FVector To = (FVector(M.Pos[i]) + FVector(M.Pos[j])) / 2 - (X + Way * ((FVector(M.Pos[i]) - X) | Way));
				Face(i, j, v, To);
				Face(i, v, u, To);
			}
			Face(First + k, First + n, Low, N * -Out);
			Face(First + 2 * Sides + k, First + 2 * Sides + n, High, N * Out);
		}
	}
}
void FJfJob::Work()
{
	const double T0 = FPlatformTime::Seconds();
	const FVector E = T.InverseTransformPosition(Eye), A = T.InverseTransformVectorNoScale(RayA), B = T.InverseTransformVectorNoScale(RayB);
	if (!Info || !Sewn) return;
	auto Drop = [](FJfMesh& X, const TArray<bool>& Off)
	{
		TArray<int32> Tri;
		TArray<uint8> Slot;
		for (int32 t = 0; t < X.Slot.Num(); ++t)
		{
			if (Off[X.Part[X.Tri[t * 3]]]) continue;
			for (int32 k = 0; k < 3; ++k) Tri.Add(X.Tri[t * 3 + k]);
			Slot.Add(X.Slot[t]);
		}
		X.Tri = MoveTemp(Tri);
		X.Slot = MoveTemp(Slot);
	};
	if (Pose.Num() && Asleep.Contains(true)) Drop(Pose, Asleep);
	FJfMesh Own;
	const FJfMesh* M = &Pose;
	if (Shape) // clothes that were cut before hang differently now
	{
		Own.Append(Shape->Mesh, false);
		M = &Own;
	}
	else if (Taken.Contains(true) || !Pose.Num())
	{
		Own = Pose;
		if (Pose.Num()) Drop(Own, Taken);
		M = &Own;
	}
	if (M == &Own)
		for (const FJfMesh& G : More) Own.Append(G, false);
	TArray<FJfChunk> Chunks;
	TArray<FJfIsle> Isles;
	FJfWear Cloth;
	if (Pull == -2)
	{
		Under = JfShape::Under(*Info, *Sewn, *Gone, Pose);
		Cloud = MakeShared<FJfCloud>();
		Cloud->Build(*Info, Pose, *Gone);
		return;
	}
	if (Pull >= 0) // every garment as it is, but the cloth around the hand counts as loose
	{
		const FVector3f P(T.InverseTransformPosition(PullAt));
		TMap<int32, int32> Ren;
		FJfMesh& W = Cloth.Mesh;
		for (int32 t = 0; t < M->Slot.Num(); ++t)
		{
			if (!Info->Parts[M->Part[M->Tri[t * 3]]].bWorn) continue;
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 v = M->Tri[t * 3 + k];
				const int32* n = Ren.Find(v);
				W.Tri.Add(n ? *n : Ren.Add(v, W.AddFrom(*M, v)));
			}
			W.Slot.Add(M->Slot[t]);
		}
		Cloth.Host.Init(0, W.Num());
		auto Its = [&](int32 v) { return Info->Parts[W.Part[v]].Layer == Pull && !Info->Parts[W.Part[v]].bRide; };
		float Near = 1e9f;
		for (int32 v = 0; v < W.Num(); ++v)
			if (Its(v)) Near = FMath::Min(Near, FVector3f::Dist(W.Pos[v], P));
		for (int32 v = 0; v < W.Num(); ++v)
			if (Its(v) && W.Rim[v] == JfRimNone && FVector3f::Dist(W.Pos[v], P) < Near + 1.5f) W.Rim[v] = JfRimOld;
		bCut = Near < 30;
	}
	else
		bCut =
			JfCutter::Cut(*M, Shape ? Shape->Caps : TArray<FJfCap>(), Bones, *Info, E, A, B, Reach, bHeavy, Welds, Chunks, Cloth, N, Power, Splits);
	const double T1 = FPlatformTime::Seconds();
	CutMs = (T1 - T0) * 1000;
	if (bCut && Pull < 0)
	{
		auto Last = [&](const FJfMesh& X)
		{
			int32 n = 0;
			for (int32 t = 0; t < X.Slot.Num(); ++t) n += Info->Parts[X.Part[X.Tri[t * 3]]].bUnder && X.Slot[t] != 7;
			return n;
		};
		FString Say;
		int32 Ua = 0, Ub = 0, Uc = 0;
		for (int32 t = 0; t < M->Slot.Num(); ++t) Ua += Info->Parts[M->Part[M->Tri[t * 3]]].bUnder;
		for (int32 v = 0; v < M->Num(); ++v)
			if (Info->Parts[M->Part[v]].bUnder)
			{
				++Ub;
				Uc += Sewn->Cover[M->Org[v]] >= 0;
			}
		Say = FString::Printf(TEXT(" [%d triangles, %d points, %d covered]"), Ua, Ub, Uc);
		for (const FJfChunk& Q : Chunks) Say += FString::Printf(TEXT(" %d/%d"), Last(Q.Mesh), Q.Mesh.Slot.Num());
		UE_LOG(LogTemp, Display, TEXT("JonF underwear of %s: %d before, in the pieces:%s"), *Who, Last(*M), *Say);
	}
	if (bCut) JfLayers::Judge(*Info, *Sewn, Cloth, Bones, Isles);
	if (Pull >= 0)
	{
		const FVector3f P(T.InverseTransformPosition(PullAt));
		for (FJfIsle& I : Isles)
		{
			if (I.Layer != Pull || !I.Net.Num()) continue;
			float Near = 1e9f;
			for (const FVector3f& H : I.Net.Home) Near = FMath::Min(Near, FVector3f::Dist(H, P));
			if (Near > 8) continue;
			I.bMoves = true;
			for (int32 k = 0; k < I.Net.Num(); ++k)
				I.Alive[k] =
					I.bHard || !I.bHeld ? I.Alive[k] : FMath::Max(.0f, 1 - FMath::SmoothStep(0.f, 1.f, (FVector3f::Dist(I.Net.Home[k], P) - 4) / 11));
			for (int32 v = 0; v < I.Mesh.Num(); ++v) // what is under it may show as soon as it is pulled
				if (I.Mesh.Weld[v] < Sewn->Welds && FVector3f::Dist(I.Mesh.Pos[v], P) < 30) Went.Add(I.Mesh.Weld[v]);
		}
	}
	const double T2 = FPlatformTime::Seconds();
	ClothMs = (T2 - T1) * 1000;
	for (const FJfIsle& I : Isles) // which clothes are no longer where they were
	{
		if (I.bWhole()) continue;
		Again.Add(I.Layer);
		int32 Free = 0;
		for (float a : I.Alive) Free += a > .02f;
		UE_LOG(LogTemp, Display, TEXT("JonF layer %s %s: %s (%s), %d points, %d of them free, %d small parts"), *Who, *Info->Layers[I.Layer].Name,
			   I.bHeld ? TEXT("held") : TEXT("loose"), *I.Why, I.Net.Num(), Free, I.Rides.Num());
		if (!I.bMoves) continue;
		for (int32 v = 0; v < I.Mesh.Num(); ++v)
			if (I.Mesh.Weld[v] < Sewn->Welds && (!I.bHeld || (I.Own[v] >= 0 && I.Alive[I.Own[v]] > JfShown))) Went.Add(I.Mesh.Weld[v]);
	}
	for (FJfIsle& I : Isles) // shreds as small as a fingertip only cost time, nobody sees them fall
	{
		if (I.bHeld || !I.Mesh.Num()) continue;
		FBox3f Size(ForceInit);
		for (const FVector3f& V : I.Mesh.Pos) Size += V;
		if (Size.GetSize().Size() < 4.5f) I.Mesh = FJfMesh();
	}
	TSet<int32> All = *Gone;
	All.Append(Went);
	const bool bStays = Kind == EKind::Whole && (!bCut || Chunks.Num() < 2);
	if (bStays)
	{
		bHit = Pull < 0 && JfShape::Trace(Pose, T, Eye, (RayA + RayB).GetSafeNormal(), Hit) && Hit.Distance < Reach;
		if (bCut)
		{
			Isles.RemoveAll([&](const FJfIsle& I) { return !Again.Contains(I.Layer); });
			Under = JfShape::Under(*Info, *Sewn, All, Pose);
			Cloud = MakeShared<FJfCloud>();
			Cloud->Build(*Info, Pose, All);
		}
	}
	else if (bCut && Kind != EKind::Floor)
	{
		// clothes that did not move go into the piece they belong to
		for (int32 i = Isles.Num() - 1; i >= 0; --i)
		{
			FJfIsle& I = Isles[i];
			if (!I.bHeld || I.bMoves || !Chunks.IsValidIndex(I.Host)) continue;
			Chunks[I.Host].Mesh.Append(I.Mesh, true);
			Isles.RemoveAt(i);
		}
		int32 One = -1;
		FJfMesh Ink;
		if (!Shape)
			for (int32 i = 0; i < Pose.Num() && One < 0; ++i)
				if (Info->Parts[Pose.Part[i]].bInside) One = Ink.AddFrom(Pose, i);
		const FJfMesh& Bone = Shape ? Shape->BoneInk : Ink;
		if (Bone.Num()) JfStubs(Chunks, Bones, E, N, Bone, 0, Welds);
		for (int32 i = 0; i < Chunks.Num(); ++i)
		{
			Pieces.Add(MakeShared<FJfShape>());
			Pieces.Last()->BoneInk = Bone;
		}
		ParallelFor(Chunks.Num(),
					[&](int32 i)
					{
						JfLayers::Uncover(*Info, *Sewn, All, Chunks[i].Mesh);
						Pieces[i]->Make(*Info, Sewn, All, MoveTemp(Chunks[i]));
					});
	}
	Loose.SetNum(Isles.Num());
	ParallelFor(Isles.Num(),
				[&](int32 n)
				{
					FJfIsle& I = Isles[n];
					if (!I.Mesh.Slot.Num()) return;
					if (Kind == EKind::Floor)
					{
						I.bHeld = false;
						I.Host = -1;
						if (!I.Net.Num()) I.bHard = true;
					}
					FJfLoose& L = Loose[n];
					L.Host = I.Host;
					L.bHeld = I.bHeld && (bStays || Pieces.IsValidIndex(I.Host));
					for (const FVector3f& V : I.Mesh.Pos) L.Middle += FVector(V) / I.Mesh.Num();
					if (!L.bHeld && I.bHard)
					{
						if (I.Mesh.Slot.Num() < 4) return; // plates and small hard parts fall like any other solid thing
						FJfChunk C;
						C.Mesh = MoveTemp(I.Mesh);
						C.Mesh.Flat.Reset();
						L.Hard = MakeShared<FJfShape>();
						L.Hard->Make(*Info, Sewn, All, MoveTemp(C));
					}
					else
					{
						if (!L.bHeld)
						{
							I.bHeld = false;
							I.bMoves = true;
							for (float& a : I.Alive) a = 1;
						}
						L.Cloth = MakeShared<FJfHang>();
						L.Cloth->Make(*Info, MoveTemp(I));
					}
				});
	Loose.RemoveAll([](const FJfLoose& L) { return !L.Cloth && !L.Hard; });
	ShapeMs = (FPlatformTime::Seconds() - T2) * 1000;
}

// ------------------------------------------------------------------------------------------------ torn cloth
bool FJfHang::Rip(const FJfCloth& Net, const TArray<int32>& Of)
{
	for (FJfBind& B : Bind) // no point hangs on the other side of a tear
	{
		if (B.Ride >= 0) continue;
		float Sum = 0;
		for (int32 k = 0; k < 4; ++k)
		{
			if (k && B.Share[k] > 0 && (Of[B.At[k]] != Of[B.At[0]] || Net.Apart(B.At[0], B.At[k]))) B.Share[k] = 0;
			Sum += B.Share[k];
		}
		if (Sum > 1e-4f)
			for (float& S : B.Share) S /= Sum;
		else
			B.Share[0] = 1;
	}
	auto Torn = [&](int32 a, int32 b, int32 c)
	{
		const FJfBind &A = Bind[a], &B = Bind[b], &C = Bind[c];
		if (A.Ride >= 0) return false;
		const int32 x = A.At[0], y = B.At[0], z = C.At[0];
		return Of[x] != Of[y] || Of[y] != Of[z] || Net.Apart(x, y) || Net.Apart(y, z) || Net.Apart(z, x);
	};
	bool bAny = false;
	auto Thin = [&](FJfSection& F)
	{
		TArray<int32> T;
		T.Reserve(F.T.Num());
		for (int32 t = 0; t < F.T.Num(); t += 3)
			if (!Torn(F.Point[F.T[t]], F.Point[F.T[t + 1]], F.Point[F.T[t + 2]])) T.Append({F.T[t], F.T[t + 1], F.T[t + 2]});
		bAny |= T.Num() != F.T.Num();
		F.T = MoveTemp(T);
	};
	// the ink has the sections up to slot 5 behind each other, each triangle turned around
	TArray<int32> At;
	for (const FJfSection& F : Faces)
		if (F.Slot < 6) At.Append(F.Point);
	for (FJfSection& F : Faces) Thin(F);
	if (At.Num() == Ink.V.Num())
	{
		TArray<int32> T;
		for (int32 t = 0; t < Ink.T.Num(); t += 3)
			if (!Torn(At[Ink.T[t]], At[Ink.T[t + 1]], At[Ink.T[t + 2]])) T.Append({Ink.T[t], Ink.T[t + 1], Ink.T[t + 2]});
		Ink.T = MoveTemp(T);
	}
	FJfMesh& M = Isle.Mesh;
	TArray<int32> Tri;
	TArray<uint8> Slot;
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const int32 a = M.Tri[t * 3], b = M.Tri[t * 3 + 1], c = M.Tri[t * 3 + 2];
		if (Torn(PointOf[a], PointOf[b], PointOf[c]))
		{
			for (int32 v : {a, b, c})
				if (M.Rim[v] == JfRimNone) M.Rim[v] = JfRimOld; // the next blade sees an edge here
			continue;
		}
		Tri.Append({a, b, c});
		Slot.Add(M.Slot[t]);
	}
	M.Tri = MoveTemp(Tri);
	M.Slot = MoveTemp(Slot);
	return bAny;
}
TSharedPtr<FJfHang> FJfHang::Off(const FJfInfo& Info, const FJfCloth& Net, const TArray<int32>& Of, int32 Which, const TArray<FVector3f>& Now,
								 TSet<int32>& Gone, TArray<int32>& NewPoint) const
{
	const FJfMesh& M = Isle.Mesh;
	FJfIsle I;
	I.Layer = Isle.Layer;
	I.Host = -1;
	I.bMoves = true;
	I.Why = TEXT("torn off");
	NewPoint.Init(-1, Of.Num());
	for (int32 i = 0; i < Of.Num(); ++i)
		if (Of[i] == Which)
		{
			NewPoint[i] = I.Net.Home.Add(Isle.Net.Home[i]);
			I.Alive.Add(1);
		}
	const int32 N = I.Net.Num();
	I.Net.Gap = Isle.Net.Gap;
	auto Keep = [&](const TArray<FIntPoint>& From, TArray<FIntPoint>& To, bool bTorn)
	{
		for (const FIntPoint& e : From)
			if (NewPoint[e.X] >= 0 && NewPoint[e.Y] >= 0 && !(bTorn && Net.Apart(e.X, e.Y))) To.Add(FIntPoint(NewPoint[e.X], NewPoint[e.Y]));
	};
	Keep(Isle.Net.Link, I.Net.Link, true);
	TArray<TArray<int32>> Around;
	Around.SetNum(N);
	TSet<uint64> Two; // stiff links only where the cloth is whole in between
	for (const FIntPoint& e : I.Net.Link)
	{
		Around[e.X].Add(e.Y);
		Around[e.Y].Add(e.X);
	}
	for (const FIntPoint& e : Isle.Net.Fold)
	{
		const int32 a = NewPoint[e.X], b = NewPoint[e.Y];
		if (a >= 0 && b >= 0 && Around[a].ContainsByPredicate([&](int32 m) { return Around[b].Contains(m); })) I.Net.Fold.Add(FIntPoint(a, b));
	}
	for (const TArray<int32>& A : Around)
	{
		I.Net.At.Add(I.Net.To.Num());
		I.Net.To.Append(A);
	}
	I.Net.At.Add(I.Net.To.Num());
	I.bHard = Isle.bHard || N < 4;
	TArray<int32> RideOf;
	RideOf.Init(-1, Isle.Rides.Num());
	for (int32 r = 0; r < Isle.Rides.Num(); ++r)
	{
		const int32* A = Isle.Rides[r].At;
		if (NewPoint[A[0]] < 0) continue;
		FJfRide Q;
		for (int32 k = 0; k < 3; ++k) Q.At[k] = NewPoint[A[k]] >= 0 ? NewPoint[A[k]] : NewPoint[A[0]];
		RideOf[r] = I.Rides.Add(Q);
	}
	TMap<int32, int32> Ren;
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const FJfBind& B0 = Bind[PointOf[M.Tri[t * 3]]];
		if (B0.Ride >= 0 ? !RideOf.IsValidIndex(B0.Ride) || RideOf[B0.Ride] < 0 : Of[B0.At[0]] != Which) continue;
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 v = M.Tri[t * 3 + k], p = PointOf[v];
			if (const int32* n = Ren.Find(v))
			{
				I.Mesh.Tri.Add(*n);
				continue;
			}
			const int32 n = I.Mesh.AddFrom(M, v);
			Ren.Add(v, n);
			if (!I.Mesh.Flat.Num()) I.Mesh.Flat = I.Mesh.Pos;
			I.Mesh.Flat[n] = Worn[p];
			I.Mesh.Pos[n] = Now[p];
			FJfBind B = Bind[p];
			if (B.Ride >= 0)
				B.Ride = RideOf[B.Ride];
			else
				for (int32& a : B.At) a = NewPoint[a] >= 0 ? NewPoint[a] : 0;
			I.Bind.Add(B);
			I.Own.Add(Own[p] >= 0 ? NewPoint[Own[p]] : -1);
			I.Mesh.Tri.Add(n);
			Gone.Add(M.Weld[v]);
		}
		I.Mesh.Slot.Add(M.Slot[t]);
	}
	if (!I.Mesh.Slot.Num() || !N) return nullptr;
	TSharedPtr<FJfHang> O = MakeShared<FJfHang>();
	O->Make(Info, MoveTemp(I));
	return O;
}
TSharedPtr<FJfHang> FJfHang::Sheet(const FJfInfo& Info, float W, float H, float Gap, const TArray<float>& Nails, TArray<uint8>& Nailed)
{
	const int32 Nx = FMath::RoundToInt(W / Gap) + 1, Ny = FMath::RoundToInt(H / Gap) + 1, N = Nx * Ny;
	FJfIsle I;
	I.Layer = 0;
	I.bHeld = I.bMoves = true;
	I.Why = TEXT("nailed");
	I.Net.Gap = Gap;
	auto Id = [&](int32 x, int32 y) { return y * Nx + x; };
	TArray<TArray<int32>> Around;
	Around.SetNum(N);
	for (int32 y = 0; y < Ny; ++y)
		for (int32 x = 0; x < Nx; ++x)
		{
			const float u = (float)x / (Nx - 1), v = (float)y / (Ny - 1);
			I.Net.Home.Add(FVector3f((u - .5f) * W, FMath::Sin(u * 21) * 1.1f * (.4f + v) + FMath::Sin(u * 9 + 1) * .9f, -v * H));
			bool bNail = false;
			for (float n : Nails) bNail |= y == 0 && FMath::Abs(n - u) * W < Gap * .75f;
			Nailed.Add(bNail);
			I.Alive.Add(bNail ? 0.f : 1.f);
			for (const FIntPoint& d : {FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(1, 1), FIntPoint(-1, 1)})
				if (x + d.X >= 0 && x + d.X < Nx && y + d.Y < Ny)
				{
					I.Net.Link.Add(FIntPoint(Id(x, y), Id(x + d.X, y + d.Y)));
					Around[Id(x, y)].Add(Id(x + d.X, y + d.Y));
					Around[Id(x + d.X, y + d.Y)].Add(Id(x, y));
				}
			if (x + 2 < Nx) I.Net.Fold.Add(FIntPoint(Id(x, y), Id(x + 2, y)));
			if (y + 2 < Ny) I.Net.Fold.Add(FIntPoint(Id(x, y), Id(x, y + 2)));
		}
	for (const TArray<int32>& A : Around)
	{
		I.Net.At.Add(I.Net.To.Num());
		I.Net.To.Append(A);
	}
	I.Net.At.Add(I.Net.To.Num());
	// two sheets a few millimeters apart, sewn together all the way round, so it is a closed shape
	FJfMesh& M = I.Mesh;
	for (int32 s = 0; s < 2; ++s)
		for (int32 i = 0; i < N; ++i)
		{
			const FVector3f& P = I.Net.Home[i];
			M.Pos.Add(P + FVector3f(0, s ? -.25f : .25f, 0));
			M.UV0.Add(FVector2f(P.X / 100, P.Z / 100));
			M.UV1.Add(FVector2f(.002f, 0));
			M.UV2.Add(FVector2f(0, 0));
			M.UV3.Add(FVector2f(0, 0));
			M.Part.Add(0);
			M.Weld.Add(s * N + i);
			M.Ref.Add(0);
			M.RefDist.Add(0);
			M.Org.Add(s * N + i);
			M.Pair.Add((1 - s) * N + i);
			M.Seam.Add(-1);
			M.Rim.Add(0);
			M.Src.Add(FJfMix());
			FJfBind B;
			B.At[0] = B.At[1] = B.At[2] = B.At[3] = i;
			I.Bind.Add(B);
			I.Own.Add(i);
		}
	auto Face = [&](int32 a, int32 b, int32 c)
	{
		M.Tri.Append({a, b, c});
		M.Slot.Add(2);
	};
	for (int32 y = 0; y + 1 < Ny; ++y)
		for (int32 x = 0; x + 1 < Nx; ++x)
		{
			const int32 a = Id(x, y), b = Id(x + 1, y), c = Id(x + 1, y + 1), d = Id(x, y + 1);
			Face(a, b, c);
			Face(a, c, d);
			Face(N + a, N + c, N + b);
			Face(N + a, N + d, N + c);
		}
	auto Side = [&](int32 a, int32 b)
	{
		Face(a, N + a, N + b);
		Face(a, N + b, b);
	};
	for (int32 x = 0; x + 1 < Nx; ++x)
	{
		Side(Id(x, 0), Id(x + 1, 0));
		Side(Id(x + 1, Ny - 1), Id(x, Ny - 1));
	}
	for (int32 y = 0; y + 1 < Ny; ++y)
	{
		Side(Id(0, y + 1), Id(0, y));
		Side(Id(Nx - 1, y), Id(Nx - 1, y + 1));
	}
	TSharedPtr<FJfHang> O = MakeShared<FJfHang>();
	O->Make(Info, MoveTemp(I));
	return O;
}
void FJfHang::Only(const TArray<bool>& Keep)
{
	auto Ours = [&](int32 Point)
	{
		const FJfBind& B = Bind[Point];
		return Keep[B.Ride >= 0 ? Isle.Rides[B.Ride].At[0] : B.At[0]];
	};
	TArray<int32> At;
	for (const FJfSection& F : Faces)
		if (F.Slot < 6) At.Append(F.Point);
	auto Thin = [&](TArray<int32>& T, const TArray<int32>& Point)
	{
		TArray<int32> O;
		for (int32 t = 0; t < T.Num(); t += 3)
			if (Ours(Point[T[t]])) O.Append({T[t], T[t + 1], T[t + 2]});
		T = MoveTemp(O);
	};
	for (FJfSection& F : Faces) Thin(F.T, F.Point);
	if (At.Num() == Ink.V.Num()) Thin(Ink.T, At);
	FJfMesh& M = Isle.Mesh;
	TArray<int32> Tri;
	TArray<uint8> Slot;
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		if (!Ours(PointOf[M.Tri[t * 3]])) continue;
		Tri.Append({M.Tri[t * 3], M.Tri[t * 3 + 1], M.Tri[t * 3 + 2]});
		Slot.Add(M.Slot[t]);
	}
	M.Tri = MoveTemp(Tri);
	M.Slot = MoveTemp(Slot);
}

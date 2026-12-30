#include "JfCutter.h"
#include "Animation/MorphTarget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

TSharedPtr<FJfInfo> FJfInfo::Load(const FString& Name)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("JonF/Data") / Name + TEXT("_Parts.txt"))))
	{
		UE_LOG(LogTemp, Error, TEXT("JonF: no parts list for %s"), *Name);
		return nullptr;
	}
	TSharedPtr<FJsonObject> J;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) || !J) return nullptr;
	auto Color = [](const TArray<TSharedPtr<FJsonValue>>& A)
	{ return FColor((uint8)A[0]->AsNumber(), (uint8)A[1]->AsNumber(), (uint8)A[2]->AsNumber()); };
	TSharedPtr<FJfInfo> O = MakeShared<FJfInfo>();
	O->Skin = Color(J->GetArrayField(TEXT("skin")));
	for (const TSharedPtr<FJsonValue>& V : J->GetArrayField(TEXT("parts")))
	{
		TSharedPtr<FJsonObject> P = V->AsObject();
		FJfPart R;
		R.Name = P->GetStringField(TEXT("name"));
		R.Kind = P->GetStringField(TEXT("kind"));
		R.bBody = P->GetBoolField(TEXT("body"));
		R.bFlesh = P->GetBoolField(TEXT("flesh"));
		R.bSmooth = P->GetBoolField(TEXT("smooth"));
		R.Host = (int32)P->GetNumberField(TEXT("host"));
		R.Color = Color(P->GetArrayField(TEXT("color")));
		O->Parts.Add(R);
	}
	for (const TSharedPtr<FJsonValue>& V : J->GetArrayField(TEXT("bones")))
		O->Bones.Emplace(V->AsObject()->GetStringField(TEXT("name")), (float)V->AsObject()->GetNumberField(TEXT("radius")));
	const TArray<TSharedPtr<FJsonValue>>* Soft = nullptr;
	if (J->TryGetArrayField(TEXT("soft"), Soft))
		for (const TSharedPtr<FJsonValue>& V : *Soft)
		{
			TSharedPtr<FJsonObject> P = V->AsObject();
			FJfSoftSpec S;
			S.Bone = P->GetStringField(TEXT("bone"));
			S.Size = (float)P->GetNumberField(TEXT("size"));
			S.Firm = (float)P->GetNumberField(TEXT("firm"));
			S.Reach = (float)P->GetNumberField(TEXT("reach"));
			S.Narrow = (float)P->GetNumberField(TEXT("narrow"));
			S.Lift = (float)P->GetNumberField(TEXT("lift"));
			S.Aside = (float)P->GetNumberField(TEXT("aside"));
			O->Soft.Add(S);
		}
	return O;
}

namespace
{
	struct FSets // groups things that hang together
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
	struct FShapeKey // one shape key: which points it moves and how far, in the rest pose
	{
		FName Name;
		TArray<int32> At;
		TArray<FVector3f> Move;
	};
	struct FStatic
	{
		TArray<FShapeKey> Keys;
		TArray<FVector2f> UV0, UV1, UV2, UV3;
		TArray<uint8> Part, Slot;
		TArray<int32> Weld, Ref, Tri;
		TArray<float> RefDist;
		int32 Welds = 0;
		const void* Source = nullptr;
	};
	TMap<FObjectKey, TSharedPtr<FStatic>> Known;

	struct FGrid // finds the nearest point quickly
	{
		static constexpr float Cell = 3.f;
		TMultiMap<FIntVector, int32> Map;
		const TArray<FVector3f>& P;
		TArray<int32> All;
		explicit FGrid(const TArray<FVector3f>& In) : P(In) {}
		static FIntVector Key(const FVector3f& V)
		{
			return FIntVector(FMath::FloorToInt(V.X / Cell), FMath::FloorToInt(V.Y / Cell), FMath::FloorToInt(V.Z / Cell));
		}
		void Add(int32 I)
		{
			Map.Add(Key(P[I]), I);
			All.Add(I);
		}
		int32 Nearest(const FVector3f& V, float& Dist) const
		{
			const FIntVector K = Key(V);
			int32 Best = -1;
			float B = 1e12f;
			TArray<int32> L;
			for (int32 R = 0; R <= 6; ++R)
			{
				for (int32 X = -R; X <= R; ++X)
					for (int32 Y = -R; Y <= R; ++Y)
						for (int32 Z = -R; Z <= R; ++Z)
						{
							if (FMath::Max3(FMath::Abs(X), FMath::Abs(Y), FMath::Abs(Z)) != R) continue;
							L.Reset();
							Map.MultiFind(K + FIntVector(X, Y, Z), L);
							for (int32 I : L)
							{
								const float D = FVector3f::DistSquared(P[I], V);
								if (D < B)
								{
									B = D;
									Best = I;
								}
							}
						}
				if (Best >= 0 && B <= FMath::Square(R * Cell)) break;
			}
			if (Best < 0)
				for (int32 i = 0; i < All.Num(); i += 5)
				{
					const float D = FVector3f::DistSquared(P[All[i]], V);
					if (D < B)
					{
						B = D;
						Best = All[i];
					}
				}
			Dist = FMath::Sqrt(B);
			return Best;
		}
	};
	struct FPosKey
	{
		int32 G;
		uint32 X, Y, Z;
		bool operator==(const FPosKey& O) const { return G == O.G && X == O.X && Y == O.Y && Z == O.Z; }
		friend uint32 GetTypeHash(const FPosKey& K)
		{
			return HashCombineFast(HashCombineFast(K.X * 73856093u, K.Y * 19349663u), HashCombineFast(K.Z * 83492791u, (uint32)K.G));
		}
	};

	/** Copies the shape keys out of the mesh. */
	void ReadKeys(USkeletalMesh* Asset, int32 NumPoints, TArray<FShapeKey>& Out)
	{
		for (UMorphTarget* T : Asset->GetMorphTargets())
		{
			if (!T) continue;
			FShapeKey& K = Out.AddDefaulted_GetRef();
			K.Name = T->GetFName();
			// If GetDeltaIteratorForLOD does not compile, this older way holds the same data:
			//   int32 Num = 0; const FMorphTargetDelta* D = T->GetMorphTargetDelta(0, Num);   then D[0] to D[Num - 1]
			for (FMorphTargetDeltaIterator It = T->GetDeltaIteratorForLOD(0); !It.AtEnd(); ++It)
			{
				if ((int32)It->SourceIdx >= NumPoints) continue;
				K.At.Add((int32)It->SourceIdx);
				K.Move.Add(It->PositionDelta);
			}
			if (!K.At.Num()) UE_LOG(LogTemp, Warning, TEXT("JonF: shape key %s of %s is empty here"), *K.Name.ToString(), *Asset->GetName());
		}
	}
	/** Adds the shape keys that are on to a posed mesh. Plain skinning leaves them out. A key is a move in the rest pose, so the bones that hold a
	 * point also turn its move. Points at the same place have the same move and the same bones, so they stay together. */
	void AddKeys(USkeletalMeshComponent* Body, const TArray<FShapeKey>& Keys, const TArray<FMatrix44f>& Bones, const FSkeletalMeshLODRenderData& L,
				 TArray<FVector3f>& Pos)
	{
		TArray<FVector3f> Move;
		for (const FShapeKey& K : Keys)
		{
			const float On = Body->GetMorphTarget(K.Name);
			if (FMath::Abs(On) < 1e-4f) continue;
			if (!Move.Num()) Move.SetNumZeroed(Pos.Num());
			for (int32 i = 0; i < K.At.Num(); ++i) Move[K.At[i]] += K.Move[i] * On;
		}
		if (!Move.Num()) return;
		const FSkinWeightVertexBuffer& Skin = *Body->GetSkinWeightBuffer(0);
		for (const FSkelMeshRenderSection& Sec : L.RenderSections)
			for (int32 v = (int32)Sec.BaseVertexIndex, End = v + (int32)Sec.NumVertices; v < End; ++v)
			{
				if (Move[v].IsZero()) continue;
				FVector3f Turned = FVector3f::ZeroVector;
				float Sum = 0;
				for (uint32 k = 0; k < Skin.GetMaxBoneInfluences(); ++k)
				{
					const float W = Skin.GetBoneWeight(v, k);
					if (W <= 0) continue;
					Turned += FVector3f(Bones[Sec.BoneMap[Skin.GetBoneIndex(v, k)]].TransformVector(Move[v])) * W;
					Sum += W;
				}
				if (Sum > 0) Pos[v] += Turned / Sum;
			}
	}
} // namespace

bool JfCutter::ReadPose(USkeletalMeshComponent* Body, const FJfInfo& Info, FJfMesh& Out, int32& OutWelds)
{
	USkeletalMesh* Asset = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	FSkeletalMeshRenderData* RD = Body ? Body->GetSkeletalMeshRenderData() : nullptr;
	if (!Asset || !RD || !RD->LODRenderData.Num()) return false;
	const FSkeletalMeshLODRenderData& L = RD->LODRenderData[0];
	TSharedPtr<FStatic>& S = Known.FindOrAdd(FObjectKey(Asset));
	if (S && S->Source != RD) S.Reset(); // she was imported again while the editor was open
	if (!S)
	{
		S = MakeShared<FStatic>();
		S->Source = RD;
		const FStaticMeshVertexBuffer& B = L.StaticVertexBuffers.StaticMeshVertexBuffer;
		const int32 N = (int32)L.GetNumVertices();
		if (B.GetNumTexCoords() < 4 || !B.GetTexCoordData())
		{
			UE_LOG(LogTemp, Error, TEXT("JonF: %s needs four UV sets and CPU access"), *Asset->GetName());
			Known.Remove(FObjectKey(Asset));
			return false;
		}
		TArray<FVector3f> P;
		P.SetNumUninitialized(N);
		S->UV0.SetNum(N);
		S->UV1.SetNum(N);
		S->UV2.SetNum(N);
		S->UV3.SetNum(N);
		S->Part.SetNum(N);
		S->Weld.SetNum(N);
		S->Ref.SetNum(N);
		S->RefDist.SetNumZeroed(N);
		for (int32 i = 0; i < N; ++i)
		{
			P[i] = L.StaticVertexBuffers.PositionVertexBuffer.VertexPosition(i);
			S->UV0[i] = B.GetVertexUV(i, 0);
			S->UV1[i] = B.GetVertexUV(i, 1);
			S->UV2[i] = B.GetVertexUV(i, 2);
			S->UV3[i] = B.GetVertexUV(i, 3);
			S->Part[i] = (uint8)FMath::Clamp(FMath::FloorToInt(S->UV1[i].X * 256.f), 0, Info.Parts.Num() - 1);
		}
		TMap<FPosKey, int32> Seen;
		TArray<int32> First;
		for (int32 i = 0; i < N; ++i)
		{
			auto Q = [](float V) { return (uint32)FMath::RoundToInt(V * 2000.f); };
			const FPosKey K{Info.Parts[S->Part[i]].bBody ? -1 : (int32)S->Part[i], Q(P[i].X), Q(P[i].Y), Q(P[i].Z)};
			int32* W = Seen.Find(K);
			if (!W)
			{
				W = &Seen.Add(K, First.Num());
				First.Add(i);
			}
			S->Weld[i] = *W;
		}
		S->Welds = First.Num();
		FGrid BodyG(P), FleshG(P);
		for (int32 i : First)
		{
			const FJfPart& Q = Info.Parts[S->Part[i]];
			if (Q.bBody) BodyG.Add(i);
			if (Q.bFlesh) FleshG.Add(i);
		}
		for (int32 i = 0; i < N; ++i)
		{
			const FJfPart& Q = Info.Parts[S->Part[i]];
			if (Q.bBody)
			{
				S->Ref[i] = S->Weld[i];
				continue;
			}
			const int32 K = (Q.bFlesh ? BodyG : FleshG).Nearest(P[i], S->RefDist[i]);
			S->Ref[i] = K >= 0 ? S->Weld[K] : 0;
		}
		TArray<uint32> Ix;
		L.MultiSizeIndexContainer.GetIndexBuffer(Ix);
		S->Tri.SetNumUninitialized(Ix.Num());
		for (int32 i = 0; i < Ix.Num(); ++i) S->Tri[i] = (int32)Ix[i];
		S->Slot.SetNumZeroed(Ix.Num() / 3);
		for (const FSkelMeshRenderSection& Sec : L.RenderSections)
			for (uint32 t = 0; t < Sec.NumTriangles; ++t) S->Slot[Sec.BaseIndex / 3 + t] = (uint8)Sec.MaterialIndex;
		// slots may come back in another order after import, so go by their names
		static const TCHAR* Names[] = {TEXT("Skin"),  TEXT("Face"), TEXT("Cloth"), TEXT("Hair"),
									   TEXT("Metal"), TEXT("Glow"), TEXT("Mask"),  TEXT("Hidden")};
		TArray<uint8> Order;
		for (const FSkeletalMaterial& M : Asset->GetMaterials())
		{
			uint8 K = 2;
			for (uint8 k = 0; k < 8; ++k)
			{
				bool bThis = M.MaterialSlotName.ToString().Contains(Names[k]);
#if WITH_EDITORONLY_DATA
				bThis |= M.ImportedMaterialSlotName.ToString().Contains(Names[k]);
#endif
				if (bThis) K = k;
			}
			Order.Add(K);
		}
		for (uint8& K : S->Slot) K = Order.IsValidIndex(K) ? Order[K] : K;
		ReadKeys(Asset, N, S->Keys);
	}
	TArray<FMatrix44f> M;
	Body->GetCurrentRefToLocalMatrices(M, 0);
	USkinnedMeshComponent::ComputeSkinnedPositions(Body, Out.Pos, M, L, *Body->GetSkinWeightBuffer(0));
	if (Out.Pos.Num() == S->Part.Num()) AddKeys(Body, S->Keys, M, L, Out.Pos);
	Out.UV0 = S->UV0;
	Out.UV1 = S->UV1;
	Out.UV2 = S->UV2;
	Out.UV3 = S->UV3;
	Out.Part = S->Part;
	Out.Weld = S->Weld;
	Out.Ref = S->Ref;
	Out.RefDist = S->RefDist;
	Out.Tri = S->Tri;
	Out.Slot = S->Slot;
	OutWelds = S->Welds;
	return Out.Pos.Num() == Out.Part.Num();
}

namespace
{
	struct FSeg
	{
		int32 A, B;
		uint8 Part;
	};
	struct FLoop
	{
		TArray<FSeg> Seg;
		int32 In = 0;
		uint8 Part = 0;
		bool bCut = false;
	};
	using FLine = TArray<FVector2D>;

	/** Joins loose segments into outlines. Outlines with a gap, left by an earlier cut, are closed with a straight line. */
	void Chain(const FLoop& L, const TMap<int32, FVector2D>& P, TArray<FLine>& Fill, TArray<TPair<FVector2D, FVector2D>>& Edge)
	{
		TMap<int32, int32> Next;
		TSet<int32> Has, Used;
		for (const FSeg& S : L.Seg)
		{
			if (S.A == S.B) continue;
			Next.Add(S.A, S.B);
			Has.Add(S.B);
			Edge.Emplace(P[S.A], P[S.B]);
		}
		TArray<int32> Start;
		for (auto& K : Next)
			if (!Has.Contains(K.Key)) Start.Add(K.Key);
		for (auto& K : Next) Start.Add(K.Key);
		TArray<FLine> Open;
		for (int32 S : Start)
		{
			if (Used.Contains(S)) continue;
			FLine O;
			O.Add(P[S]);
			Used.Add(S);
			bool bClosed = false;
			const int32* K = Next.Find(S);
			while (K)
			{
				const int32 V = *K;
				if (V == S)
				{
					bClosed = true;
					break;
				}
				O.Add(P[V]);
				if (Used.Contains(V)) break;
				Used.Add(V);
				K = Next.Find(V);
			}
			if (O.Num() > 1) (bClosed ? Fill : Open).Add(MoveTemp(O));
		}
		while (Open.Num())
		{
			FLine C = MoveTemp(Open[0]);
			Open.RemoveAt(0);
			for (;;)
			{
				int32 Bi = -1;
				double Bd = FVector2D::Distance(C[0], C.Last());
				for (int32 i = 0; i < Open.Num(); ++i)
				{
					const double D = FVector2D::Distance(Open[i][0], C.Last());
					if (D < Bd)
					{
						Bd = D;
						Bi = i;
					}
				}
				if (Bi < 0) break;
				C.Append(Open[Bi]);
				Open.RemoveAt(Bi);
			}
			Fill.Add(MoveTemp(C));
		}
	}
	/** Paints the cut face: cloth and hair first, then flesh in flat cartoon rings with bone in the middle. No blood. */
	bool PaintCap(const TArray<const FLoop*>& Loops, const TMap<int32, FVector>& At, const FVector& C, const FVector& N, const FVector& X,
				  const FVector& Y, const TArray<FJfBone>& Bones, const FJfInfo& Info, FJfCap& Out)
	{
		TMap<int32, FVector2D> P;
		FVector2D Lo(1e9, 1e9), Hi(-1e9, -1e9);
		for (const FLoop* L : Loops)
			for (const FSeg& S : L->Seg)
				for (int32 K : {S.A, S.B})
					if (!P.Contains(K))
					{
						const FVector D = At[K] - C;
						const FVector2D Q(D | X, D | Y);
						P.Add(K, Q);
						Lo = FVector2D::Min(Lo, Q);
						Hi = FVector2D::Max(Hi, Q);
					}
		if (Hi.X - Lo.X < .2 || Hi.Y - Lo.Y < .2) return false;
		Lo -= FVector2D(.6, .6);
		Hi += FVector2D(.6, .6);
		const FVector2D Size = Hi - Lo;
		const double Px = FMath::Min(14., 1000. / Size.GetMax());
		const int32 W = FMath::Max(4, FMath::CeilToInt(Size.X * Px)), H = FMath::Max(4, FMath::CeilToInt(Size.Y * Px));
		TArray<FColor> Img;
		Img.Init(FColor(Info.Skin.R, Info.Skin.G, Info.Skin.B, 0), W * H);
		TArray<uint8> Mask;
		Mask.SetNumUninitialized(W * H);
		auto FillMask = [&](const TArray<FLine>& F, bool bEvenOdd)
		{
			FMemory::Memzero(Mask.GetData(), W * H);
			TArray<TPair<double, int32>> Hit;
			for (int32 y = 0; y < H; ++y)
			{
				const double V = Lo.Y + (y + .5) / Px;
				Hit.Reset();
				for (const FLine& L : F)
					for (int32 i = 0; i < L.Num(); ++i)
					{
						const FVector2D &A = L[i], &B = L[(i + 1) % L.Num()];
						if ((A.Y <= V) != (B.Y <= V)) Hit.Emplace(A.X + (B.X - A.X) * (V - A.Y) / (B.Y - A.Y), A.Y < B.Y ? 1 : -1);
					}
				Hit.Sort([](const TPair<double, int32>& a, const TPair<double, int32>& b) { return a.Key < b.Key; });
				int32 Wind = 0;
				for (int32 i = 0; i + 1 < Hit.Num(); ++i)
				{
					Wind += Hit[i].Value;
					if (bEvenOdd ? (i % 2 == 0) : Wind != 0)
						for (int32 x = FMath::Max(0, FMath::CeilToInt((Hit[i].Key - Lo.X) * Px - .5)); x < W && (x + .5) / Px + Lo.X < Hit[i + 1].Key;
							 ++x)
							Mask[y * W + x] = 1;
				}
			}
		};
		TMap<uint8, TArray<FLine>> Gear;
		TArray<FLine> Flesh;
		TArray<TPair<FVector2D, FVector2D>> Edge, Skip;
		for (const FLoop* L : Loops)
		{
			const FJfPart& Q = Info.Parts[L->Part];
			if (Q.bBody || Q.bFlesh)
				Chain(*L, P, Flesh, Edge);
			else
				Chain(*L, P, Gear.FindOrAdd(L->Part), Skip);
		}
		for (auto& G : Gear)
		{
			FillMask(G.Value, true);
			const FColor K = Info.Parts[G.Key].Color,
						 Pale((uint8)(K.R + (255 - K.R) / 4), (uint8)(K.G + (255 - K.G) / 4), (uint8)(K.B + (255 - K.B) / 4), 255);
			for (int32 i = 0; i < W * H; ++i)
				if (Mask[i]) Img[i] = Pale;
		}
		if (Flesh.Num())
		{
			FillMask(Flesh, false);
			TArray<float> D;
			D.Init(9.f, W * H);
			const double R = 1.95;
			for (auto& E : Edge)
			{
				const FVector2D A = E.Key, B = E.Value, AB = B - A;
				const double LL = FMath::Max(AB.SizeSquared(), 1e-9);
				const int32 X0 = FMath::Max(0, FMath::FloorToInt((FMath::Min(A.X, B.X) - R - Lo.X) * Px)),
							X1 = FMath::Min(W - 1, FMath::CeilToInt((FMath::Max(A.X, B.X) + R - Lo.X) * Px)),
							Y0 = FMath::Max(0, FMath::FloorToInt((FMath::Min(A.Y, B.Y) - R - Lo.Y) * Px)),
							Y1 = FMath::Min(H - 1, FMath::CeilToInt((FMath::Max(A.Y, B.Y) + R - Lo.Y) * Px));
				for (int32 y = Y0; y <= Y1; ++y)
					for (int32 x = X0; x <= X1; ++x)
					{
						if (!Mask[y * W + x]) continue;
						const FVector2D Q(Lo.X + (x + .5) / Px, Lo.Y + (y + .5) / Px);
						const double T = FMath::Clamp(((Q - A) | AB) / LL, 0., 1.);
						D[y * W + x] = FMath::Min(D[y * W + x], (float)FVector2D::Distance(Q, A + AB * T));
					}
			}
			TArray<TTuple<FVector2D, double>> Holes;
			for (const FJfBone& B : Bones)
			{
				const double Da = (B.A - C) | N, Db = (B.B - C) | N;
				if ((Da > 0) == (Db > 0)) continue;
				const FVector Q = B.A + (B.B - B.A) * (Da / (Da - Db)) - C;
				Holes.Emplace(FVector2D(Q | X, Q | Y), B.Radius / FMath::Max(FMath::Abs((B.B - B.A).GetSafeNormal() | N), .45));
			}
			const FColor Skin(Info.Skin.R, Info.Skin.G, Info.Skin.B, 255);
			for (int32 y = 0; y < H; ++y)
				for (int32 x = 0; x < W; ++x)
				{
					const int32 i = y * W + x;
					if (!Mask[i]) continue;
					const float d = D[i];
					FColor K = d < .34f ? Skin : d < .60f ? FColor(251, 224, 196) : d < 1.90f ? FColor(217, 82, 92) : FColor(192, 64, 79);
					const FVector2D Q(Lo.X + (x + .5) / Px, Lo.Y + (y + .5) / Px);
					for (auto& O : Holes)
					{
						const double r = FVector2D::Distance(Q, O.Get<0>());
						if (r < O.Get<1>())
							K = FColor(248, 238, 216);
						else if (r < O.Get<1>() + .35)
							K = FColor(125, 36, 54);
					}
					K.A = 255;
					Img[i] = K;
				}
		}
		Out.Texture = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
		if (!Out.Texture) return false;
		Out.Texture->SRGB = true;
		Out.Texture->Filter = TF_Bilinear;
		Out.Texture->AddressX = Out.Texture->AddressY = TA_Clamp;
		Out.Texture->NeverStream = true;
		FTexture2DMipMap& Mip = Out.Texture->GetPlatformData()->Mips[0];
		FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Img.GetData(), W * H * 4);
		Mip.BulkData.Unlock();
		Out.Texture->UpdateResource();
		const FVector A = C + X * Lo.X + Y * Lo.Y, B = C + X * Hi.X + Y * Lo.Y, D = C + X * Hi.X + Y * Hi.Y, E = C + X * Lo.X + Y * Hi.Y;
		Out.Pos = {A, B, D, A, D, E};
		Out.UV = {{0, 0}, {1, 0}, {1, 1}, {0, 0}, {1, 1}, {0, 1}};
		return true;
	}
	/** The part of an older cut face that lies on one side of a new cut. */
	bool ClipCap(const FJfCap& In, const FVector& C, const FVector& N, bool bFront, FJfCap& Out)
	{
		Out.Texture = In.Texture;
		Out.Normal = In.Normal;
		const double Sg = bFront ? 1 : -1;
		struct FV
		{
			FVector P;
			FVector2D U;
		};
		for (int32 t = 0; t + 2 < In.Pos.Num(); t += 3)
		{
			TArray<FV, TInlineAllocator<5>> O;
			for (int32 i = 0; i < 3; ++i)
			{
				const FV A{In.Pos[t + i], In.UV[t + i]}, B{In.Pos[t + (i + 1) % 3], In.UV[t + (i + 1) % 3]};
				const double Da = ((A.P - C) | N) * Sg, Db = ((B.P - C) | N) * Sg;
				if (Da >= 0) O.Add(A);
				if ((Da >= 0) != (Db >= 0))
				{
					const double F = Da / (Da - Db);
					O.Add({A.P + (B.P - A.P) * F, A.U + (B.U - A.U) * F});
				}
			}
			for (int32 i = 1; i + 1 < O.Num(); ++i)
				for (const FV& V : {O[0], O[i], O[i + 1]})
				{
					Out.Pos.Add(V.P);
					Out.UV.Add(V.U);
				}
		}
		return Out.Pos.Num() > 0;
	}
} // namespace

bool JfCutter::Cut(const FJfMesh& G, const TArray<FJfCap>& Caps, const TArray<FJfBone>& Bones, const FJfInfo& Info, const FVector& C,
				   const FVector& RayA, const FVector& RayB, float Reach, int32& Welds, TArray<FJfChunk>& Out, FVector& N)
{
	const FVector Fan = RayA ^ RayB;
	if (Fan.Size() < .02) return false;
	N = Fan.GetSafeNormal();
	const FVector A = RayA.GetSafeNormal(), B = RayB.GetSafeNormal(), FanN = A ^ B;
	const double FL = FanN.Size();
	const int32 NV = G.Num(), NT = G.Slot.Num();
	constexpr float None = 1e30f;
	TArray<float> D;
	D.Init(None, Welds);
	bool bUp = false, bDown = false;
	for (int32 i = 0; i < NV; ++i)
	{
		float& d = D[G.Weld[i]];
		if (d == None)
		{
			d = (float)((FVector(G.Pos[i]) - C) | N);
			if (FMath::Abs(d) < 1e-4f) d = 1e-4f;
			(d > 0 ? bUp : bDown) = true;
		}
	}
	if (!bUp || !bDown) return false;
	auto Near = [&](const FVector& V)
	{
		const FVector d = V - C;
		const double L = d.Size();
		return L < Reach && ((A ^ d) | FanN) > -.03 * L * FL && ((d ^ B) | FanN) > -.03 * L * FL;
	};
	// split every triangle on the line
	struct FMid
	{
		int32 Lo, Hi;
		float F;
		int32 W;
	};
	TArray<FMid> Mid;
	TMap<uint64, int32> EdgeV, EdgeW;
	TMap<int32, FVector> At;
	TArray<FSeg> Seg;
	int32 NW = Welds;
	TArray<int32> Tri;
	TArray<uint8> Slot, Side;
	Tri.Reserve(G.Tri.Num() + 30000);
	Slot.Reserve(NT + 10000);
	Side.Reserve(NT + 10000);
	auto Split = [&](int32 a, int32 b)
	{
		const int32 Lo = FMath::Min(a, b), Hi = FMath::Max(a, b);
		const uint64 K = ((uint64)Lo << 32) | (uint32)Hi;
		if (const int32* I = EdgeV.Find(K)) return *I;
		const float Da = D[G.Weld[Lo]], Db = D[G.Weld[Hi]], F = Da / (Da - Db);
		const int32 Wl = FMath::Min(G.Weld[Lo], G.Weld[Hi]), Wh = FMath::Max(G.Weld[Lo], G.Weld[Hi]);
		const uint64 KW = ((uint64)Wl << 32) | (uint32)Wh;
		int32 W;
		if (const int32* Q = EdgeW.Find(KW))
			W = *Q;
		else
		{
			W = NW++;
			EdgeW.Add(KW, W);
			At.Add(W, FMath::Lerp(FVector(G.Pos[Lo]), FVector(G.Pos[Hi]), (double)F));
		}
		const int32 I = NV + Mid.Add({Lo, Hi, F, W});
		EdgeV.Add(K, I);
		return I;
	};
	auto WOf = [&](int32 i) { return i < NV ? G.Weld[i] : Mid[i - NV].W; };
	auto PartOf = [&](int32 i) { return i < NV ? G.Part[i] : G.Part[Mid[i - NV].Lo]; };
	auto PosOf = [&](int32 i) { return i < NV ? FVector(G.Pos[i]) : At[Mid[i - NV].W]; };
	for (int32 t = 0; t < NT; ++t)
	{
		const int32 a = G.Tri[t * 3], b = G.Tri[t * 3 + 1], c = G.Tri[t * 3 + 2];
		const bool Sa = D[G.Weld[a]] > 0, Sb = D[G.Weld[b]] > 0, Sc = D[G.Weld[c]] > 0;
		if (Sa == Sb && Sb == Sc)
		{
			Tri.Append({a, b, c});
			Slot.Add(G.Slot[t]);
			Side.Add(Sa);
			continue;
		}
		int32 x, y, z;
		if (Sa != Sb && Sa != Sc)
		{
			x = a;
			y = b;
			z = c;
		}
		else if (Sb != Sa && Sb != Sc)
		{
			x = b;
			y = c;
			z = a;
		}
		else
		{
			x = c;
			y = a;
			z = b;
		} // x is alone on its side
		const bool S = D[G.Weld[x]] > 0;
		const int32 u = Split(x, y), w = Split(x, z);
		Tri.Append({x, u, w, u, y, z, u, z, w});
		for (int32 k = 0; k < 3; ++k)
		{
			Slot.Add(G.Slot[t]);
			Side.Add(k == 0 ? S : !S);
		}
		Seg.Add(S ? FSeg{WOf(u), WOf(w), G.Part[x]} : FSeg{WOf(w), WOf(u), G.Part[x]});
	}
	if (!Seg.Num()) return false;
	const int32 Total = Slot.Num();
	// outlines on the cut, and which of them the blade really reached
	FSets LS(NW - Welds);
	for (const FSeg& S : Seg) LS.Join(S.A - Welds, S.B - Welds);
	TMap<int32, FLoop> Loops;
	for (const FSeg& S : Seg)
	{
		FLoop& L = Loops.FindOrAdd(LS.Find(S.A - Welds));
		L.Part = S.Part;
		L.Seg.Add(S);
		if (Near(At[S.A])) ++L.In;
	}
	FSets U(NW * 2);
	for (int32 t = 0; t < Total; ++t)
	{
		const int32 s = Side[t], a = WOf(Tri[t * 3]) * 2 + s;
		U.Join(a, WOf(Tri[t * 3 + 1]) * 2 + s);
		U.Join(a, WOf(Tri[t * 3 + 2]) * 2 + s);
	}
	bool bAny = false;
	for (auto& L : Loops)
	{
		L.Value.bCut = L.Value.In * 2 > L.Value.Seg.Num();
		if (L.Value.bCut)
			bAny = true;
		else
			for (const FSeg& S : L.Value.Seg)
			{
				U.Join(S.A * 2, S.A * 2 + 1);
				U.Join(S.B * 2, S.B * 2 + 1);
			}
	}
	if (!bAny) return false;
	TSet<int32> Torn;
	for (auto& L : Loops)
		if (L.Value.bCut)
			for (const FSeg& S : L.Value.Seg)
			{
				Torn.Add(U.Find(S.A * 2));
				Torn.Add(U.Find(S.A * 2 + 1));
			}
	// clothes, hair and gear go with the flesh they sit on
	struct FIsle
	{
		int32 R = 0;
		uint8 Part = 0;
		TArray<int32> V;
	};
	TMap<int32, FIsle> Isles;
	for (int32 t = 0; t < Total; ++t)
	{
		const int32 R = U.Find(WOf(Tri[t * 3]) * 2 + Side[t]);
		FIsle& I = Isles.FindOrAdd(R);
		if (!I.V.Num())
		{
			I.R = R;
			I.Part = PartOf(Tri[t * 3]);
		}
		if (I.V.Num() < 2400 || t % 7 == 0) I.V.Append({Tri[t * 3], Tri[t * 3 + 1], Tri[t * 3 + 2]});
	}
	TMap<int32, int32> J;
	auto Top = [&](int32 R)
	{
		while (const int32* K = J.Find(R)) R = *K;
		return R;
	};
	TArray<FIsle*> Meat, Rest, Hang;
	for (auto& I : Isles)
	{
		const FJfPart& Q = Info.Parts[I.Value.Part];
		if (Q.bBody) continue;
		(Q.bFlesh ? Meat : Q.Host >= 0 ? Hang : Rest).Add(&I.Value);
	}
	auto Attach = [&](const FIsle& O)
	{
		TMap<int32, int32> Strong, Weak;
		for (int32 i : O.V)
		{
			if (i >= NV) continue;
			const int32 R = G.Ref[i];
			const float d = D[R];
			if (d == None) continue;
			const int32 K = Top(U.Find(R * 2 + (d > 0 ? 1 : 0)));
			if (K == O.R) continue;
			++((G.RefDist[i] <= 4.5f && (d > 0) == (D[G.Weld[i]] > 0)) ? Strong : Weak).FindOrAdd(K);
		}
		auto Best = [](const TMap<int32, int32>& M)
		{
			int32 K = -1, Nn = 0;
			for (auto& V : M)
				if (V.Value > Nn)
				{
					Nn = V.Value;
					K = V.Key;
				}
			return K;
		};
		const FJfPart& Q = Info.Parts[O.Part];
		int32 K = Best(Strong);
		if (K < 0 && Torn.Contains(O.R)) return;
		if (K >= 0 && Q.Kind == TEXT("Cloth"))
		{
			const int32 Lead = Strong[K];
			for (auto& V : Strong)
				if (V.Key != K && V.Value > 30 && V.Value > .2 * Lead && Top(V.Key) != Top(K)) J.Add(Top(V.Key), Top(K));
		} // trousers still in one piece hold both legs together
		if (Q.Host >= 0)
		{
			double Bd = 1e18;
			const FVector P0 = PosOf(O.V[0]);
			for (FIsle* I : Rest)
				if (I->Part == Q.Host)
					for (int32 i = 0; i < I->V.Num(); i += 3)
					{
						const double d = FVector::DistSquared(PosOf(I->V[i]), P0);
						if (d < Bd)
						{
							Bd = d;
							K = Top(I->R);
						}
					}
		}
		if (K < 0) K = Best(Weak);
		if (K >= 0 && Top(K) != O.R) J.Add(O.R, Top(K));
	};
	for (FIsle* I : Meat) Attach(*I);
	for (FIsle* I : Rest) Attach(*I);
	for (FIsle* I : Hang) Attach(*I);
	TMap<int32, TArray<int32>> Comp;
	{
		TMap<int32, int32> Fast;
		for (int32 t = 0; t < Total; ++t)
		{
			const int32 R = U.Find(WOf(Tri[t * 3]) * 2 + Side[t]);
			int32* K = Fast.Find(R);
			if (!K) K = &Fast.Add(R, Top(R));
			Comp.FindOrAdd(*K).Add(t);
		}
	}
	if (Comp.Num() < 2) return false;
	const FVector X = (N ^ (FMath::Abs(N.Z) < .9 ? FVector::UpVector : FVector::ForwardVector)).GetSafeNormal(), Y = N ^ X;
	TArray<int32> Remap;
	Remap.Init(-1, NV + Mid.Num());
	for (auto& K : Comp)
	{
		const TArray<int32>& List = K.Value;
		bool bMeat = false;
		for (int32 t : List)
			if (Info.Parts[PartOf(Tri[t * 3])].bFlesh || Info.Parts[PartOf(Tri[t * 3])].bBody)
			{
				bMeat = true;
				break;
			}
		if (!bMeat && List.Num() < 14 && Comp.Num() > 2) continue;
		FJfChunk& H = Out.AddDefaulted_GetRef();
		FJfMesh& M = H.Mesh;
		H.bFront = Side[List[0]] != 0;
		TArray<int32> Src;
		M.Tri.Reserve(List.Num() * 3);
		for (int32 t : List)
		{
			M.Slot.Add(Slot[t]);
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 i = Tri[t * 3 + k];
				if (Remap[i] < 0) Remap[i] = Src.Add(i);
				M.Tri.Add(Remap[i]);
			}
		}
		for (int32 i : Src)
		{
			Remap[i] = -1;
			if (i < NV)
			{
				M.Pos.Add(G.Pos[i]);
				M.UV0.Add(G.UV0[i]);
				M.UV1.Add(G.UV1[i]);
				M.UV2.Add(G.UV2[i]);
				M.UV3.Add(G.UV3[i]);
				M.Part.Add(G.Part[i]);
				M.Weld.Add(G.Weld[i]);
				M.Ref.Add(G.Ref[i]);
				M.RefDist.Add(G.RefDist[i]);
			}
			else
			{
				const FMid& Q = Mid[i - NV];
				const int32 S = Q.F < .5f ? Q.Lo : Q.Hi;
				M.Pos.Add(FVector3f(At[Q.W]));
				M.UV0.Add(FMath::Lerp(G.UV0[Q.Lo], G.UV0[Q.Hi], Q.F));
				M.UV1.Add(FMath::Lerp(G.UV1[Q.Lo], G.UV1[Q.Hi], Q.F));
				M.UV2.Add(FMath::Lerp(G.UV2[Q.Lo], G.UV2[Q.Hi], Q.F));
				M.UV3.Add(FMath::Lerp(G.UV3[Q.Lo], G.UV3[Q.Hi], Q.F));
				M.Part.Add(G.Part[S]);
				M.Weld.Add(Q.W);
				M.Ref.Add(G.Ref[S]);
				M.RefDist.Add(G.RefDist[S]);
			}
		}
		for (const FJfCap& Cp : Caps)
			for (int32 s = 0; s < 2; ++s)
			{
				FJfCap Q;
				if (!ClipCap(Cp, C, N, s == 1, Q)) continue;
				FVector Mdl = FVector::ZeroVector;
				for (const FVector& V : Q.Pos) Mdl += V / Q.Pos.Num();
				double Bd = 1e18;
				int32 Sv = -1;
				for (int32 i = 0; i < M.Num(); i += 2)
				{
					const double d = FVector::DistSquared(FVector(M.Pos[i]), Mdl);
					if (d < Bd)
					{
						Bd = d;
						Sv = i;
					}
				}
				bool bMine = Sv >= 0;
				for (auto& O : Comp)
				{
					if (!bMine || &O == &K) continue;
					for (int32 k = 0; k < O.Value.Num(); k += 2)
						if (FVector::DistSquared(PosOf(Tri[O.Value[k] * 3]), Mdl) < Bd * .98)
						{
							bMine = false;
							break;
						}
				}
				if (bMine) H.Caps.Add(MoveTemp(Q));
			}
		for (int32 s = 0; s < 2; ++s)
		{
			TArray<const FLoop*> Ls;
			for (auto& L : Loops)
				if (L.Value.bCut && Top(U.Find(L.Value.Seg[0].A * 2 + s)) == K.Key) Ls.Add(&L.Value);
			FJfCap Cp;
			if (Ls.Num() && PaintCap(Ls, At, C, N, X, Y, Bones, Info, Cp))
			{
				Cp.Normal = s ? -N : N;
				H.Caps.Add(MoveTemp(Cp));
			}
		}
	}
	Welds = NW;
	return Out.Num() > 1;
}

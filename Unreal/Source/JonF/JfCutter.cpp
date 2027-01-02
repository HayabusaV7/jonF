#include "JfCutter.h"
#include "Async/ParallelFor.h"
#include "JfFace.h"
#include "JfLayers.h"
#include "Animation/MorphTarget.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "ReferenceSkeleton.h"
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
		P->TryGetNumberField(TEXT("on"), R.On);
		FString Word;
		if (P->TryGetStringField(TEXT("role"), Word))
		{
			R.bStrap = Word == TEXT("strap");
			R.bRide = Word == TEXT("ride");
		}
		P->TryGetStringField(TEXT("garment"), R.Garment);
		O->Parts.Add(R);
	}
	// how each garment is worn, from Tools/unreal/layer_data.py. An older list has none, and then clothes stay on the skin they sit on
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (J->TryGetArrayField(TEXT("layers"), Rows))
	{
		TArray<FString> Under;
		for (const TSharedPtr<FJsonValue>& V : *Rows)
		{
			TSharedPtr<FJsonObject> P = V->AsObject();
			FJfLayer L;
			L.Name = P->GetStringField(TEXT("name"));
			const FString Stuff = P->GetStringField(TEXT("stuff"));
			L.Stuff = Stuff == TEXT("plate") ? EJfStuff::Plate : Stuff == TEXT("leather") ? EJfStuff::Leather : EJfStuff::Cloth;
			L.Order = (int32)P->GetNumberField(TEXT("layer"));
			for (const TSharedPtr<FJsonValue>& C : P->GetArrayField(TEXT("clips"))) L.Clips.Add(C->AsString());
			Under.Add(P->GetStringField(TEXT("under")));
			O->Layers.Add(L);
		}
		for (int32 i = 0; i < O->Layers.Num(); ++i)
			for (int32 k = 0; k < O->Layers.Num(); ++k)
				if (!Under[i].IsEmpty() && O->Layers[k].Name == Under[i]) O->Layers[i].Under = k;
		for (FJfPart& R : O->Parts)
			for (int32 k = 0; k < O->Layers.Num(); ++k)
				if (!R.Garment.IsEmpty() && O->Layers[k].Name == R.Garment)
				{
					R.Layer = k;
					R.bUnder = O->Layers[k].Order == 0;
					R.bWorn = !R.bUnder;
				}
	}
	else
		UE_LOG(LogTemp, Warning, TEXT("JonF: %s has no layer table. Run Tools/unreal/layer_data.py on her parts list"), *Name);
	const TSharedPtr<FJsonObject>* Torn = nullptr;
	if (J->TryGetObjectField(TEXT("damage"), Torn))
		for (const auto& K : (*Torn)->Values)
			for (int32 k = 0; k < O->Layers.Num(); ++k)
			{
				if (O->Layers[k].Name != FString(K.Key)) continue;
				TArray<int32>& Row = O->Damage.Add(k);
				for (const TSharedPtr<FJsonValue>& V : K.Value->AsArray())
				{
					const int32 p = (int32)V->AsNumber();
					if (!O->Parts.IsValidIndex(p)) continue;
					O->Parts[p].State = Row.Num();
					Row.Add(p);
				}
			}
	const TArray<TSharedPtr<FJsonValue>>* Inside = nullptr;
	if (J->TryGetArrayField(TEXT("bones_inside"), Inside))
		for (const TSharedPtr<FJsonValue>& V : *Inside)
			if (O->Parts.IsValidIndex((int32)V->AsNumber())) O->Parts[(int32)V->AsNumber()].bInside = true;
	for (const TSharedPtr<FJsonValue>& V : J->GetArrayField(TEXT("bones")))
		O->Bones.Emplace(V->AsObject()->GetStringField(TEXT("name")), (float)V->AsObject()->GetNumberField(TEXT("radius")));
	O->Face = FJfFaceSet::Load(J);
	if (O->Face)
		for (int32 i = 0; i < O->Parts.Num(); ++i)
		{
			const FString& N = O->Parts[i].Name;
			if (N == TEXT("Eye_L_Iris")) O->Face->PartL = i;
			if (N == TEXT("Eye_R_Iris")) O->Face->PartR = i;
			if (N == TEXT("Eyelids")) O->Face->PartLids = i;
		}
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

// ------------------------------------------------------------------------------------------------ points
FJfMix FJfMix::Between(const FJfMix& A, const FJfMix& B, float F)
{
	int32 At[6];
	float Share[6];
	int32 N = 0;
	for (int32 s = 0; s < 2; ++s)
		for (int32 k = 0; k < 3; ++k)
		{
			const FJfMix& M = s ? B : A;
			if (M.At[k] < 0 || M.Share[k] <= 0) continue;
			int32 i = 0;
			while (i < N && At[i] != M.At[k]) ++i;
			if (i == N)
			{
				At[N] = M.At[k];
				Share[N++] = 0;
			}
			Share[i] += M.Share[k] * (s ? F : 1 - F);
		}
	FJfMix O; // the three that count most. There are never more in one triangle, except by rounding
	float Sum = 0;
	for (int32 k = 0; k < 3; ++k)
	{
		int32 B0 = -1;
		for (int32 i = 0; i < N; ++i)
			if (At[i] >= 0 && (B0 < 0 || Share[i] > Share[B0])) B0 = i;
		if (B0 < 0) break;
		O.At[k] = At[B0];
		O.Share[k] = Share[B0];
		Sum += Share[B0];
		At[B0] = -1;
	}
	if (Sum > 0)
		for (float& x : O.Share) x /= Sum;
	return O;
}
int32 FJfMesh::AddFrom(const FJfMesh& M, int32 i) // M may be this very mesh, so every value is copied first
{
	auto Take = [i](auto& To, const auto& From, auto Else)
	{
		if (From.IsValidIndex(i)) Else = From[i];
		To.Add(MoveTemp(Else));
	};
	const bool bFlat = M.Flat.Num() > 0;
	const FVector3f F = M.Worn(i);
	Take(Pos, M.Pos, FVector3f::ZeroVector);
	Take(UV0, M.UV0, FVector2f::ZeroVector);
	Take(UV1, M.UV1, FVector2f::ZeroVector);
	Take(UV2, M.UV2, FVector2f::ZeroVector);
	Take(UV3, M.UV3, FVector2f::ZeroVector);
	Take(Part, M.Part, (uint8)0);
	Take(Weld, M.Weld, (int32)0);
	Take(Ref, M.Ref, (int32)0);
	Take(RefDist, M.RefDist, 0.f);
	Take(Org, M.Org, (int32)0);
	Take(Pair, M.Pair, (int32)-1);
	Take(Seam, M.Seam, (int32)-1);
	Take(Rim, M.Rim, (uint8)0);
	Take(Src, M.Src, FJfMix());
	if (bFlat || Flat.Num())
	{
		while (Flat.Num() < Pos.Num() - 1) Flat.Add(FVector3f(Pos[Flat.Num()]));
		Flat.Add(F);
	}
	return Pos.Num() - 1;
}
int32 FJfMesh::AddBetween(const FJfMesh& M, int32 a, int32 b, float F, const FVector& At, int32 InWeld)
{
	const int32 i = AddFrom(M, F < .5f ? a : b);
	Pos[i] = FVector3f(At);
	UV0[i] = FMath::Lerp(M.UV0[a], M.UV0[b], F);
	UV1[i] = FMath::Lerp(M.UV1[a], M.UV1[b], F);
	UV2[i] = FMath::Lerp(M.UV2[a], M.UV2[b], F);
	UV3[i] = FMath::Lerp(M.UV3[a], M.UV3[b], F);
	Weld[i] = InWeld;
	Pair[i] = Seam[i] = -1;
	Rim[i] = JfRimNone;
	if (Flat.Num()) Flat[i] = FMath::Lerp(M.Worn(a), M.Worn(b), F);
	if (Src.Num() && M.Src.Num()) Src[i] = FJfMix::Between(M.Src[a], M.Src[b], F);
	return i;
}
void FJfMesh::Append(const FJfMesh& M, bool bAll)
{
	TArray<int32> Ren;
	Ren.Init(-1, M.Num());
	for (int32 t = 0; t < M.Slot.Num(); ++t)
	{
		const int32 a = M.Tri[t * 3], b = M.Tri[t * 3 + 1], c = M.Tri[t * 3 + 2];
		if (!bAll && M.Rim.Num() && M.Rim[a] == JfRimFiller && M.Rim[b] == JfRimFiller && M.Rim[c] == JfRimFiller) continue;
		for (int32 v : {a, b, c})
		{
			if (Ren[v] < 0) Ren[v] = AddFrom(M, v);
			Tri.Add(Ren[v]);
		}
		Slot.Add(M.Slot[t]);
	}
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
		TArray<FJfMix> Src;
		TSharedPtr<FJfSewn> Sewn;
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
		// how her clothes are sewn and held
		TArray<FJfBone> Rested;
		const FReferenceSkeleton& Sk = Asset->GetRefSkeleton();
		auto RestOf = [&](int32 i)
		{
			FTransform T;
			for (; i != INDEX_NONE; i = Sk.GetParentIndex(i)) T = T * Sk.GetRefBonePose()[i];
			return T.GetLocation();
		};
		for (int32 b = 0; b < Sk.GetNum(); ++b)
		{
			if (Helper(Sk.GetBoneName(b))) continue;
			FVector End = RestOf(b);
			for (int32 c = b + 1; c < Sk.GetNum(); ++c)
				if (Sk.GetParentIndex(c) == b && !Helper(Sk.GetBoneName(c)))
				{
					End = RestOf(c);
					break;
				}
			Rested.Add({RestOf(b), End, 1.f, Sk.GetBoneName(b)});
		}
		S->Sewn = JfLayers::Prepare(Info, P, S->Part, S->Weld, S->Welds, S->Tri, Rested);
		// the ends of trousers made as one filled block lie inside her body. Nobody ever sees them, so they are left out here
		TArray<int32> Tri;
		TArray<uint8> Slot;
		for (int32 t = 0; t < S->Slot.Num(); ++t)
		{
			if (S->Sewn->Lid[t]) continue;
			Tri.Append({S->Tri[t * 3], S->Tri[t * 3 + 1], S->Tri[t * 3 + 2]});
			Slot.Add(S->Slot[t]);
		}
		S->Tri = MoveTemp(Tri);
		S->Slot = MoveTemp(Slot);
		S->Src.SetNum(N);
		for (int32 i = 0; i < N; ++i)
		{
			S->Src[i].At[0] = i;
			S->Src[i].Share[0] = 1;
		}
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
	Out.Org = S->Weld;
	Out.Src = S->Src;
	Out.Flat.Reset();
	Out.Pair.SetNumUninitialized(Out.Part.Num());
	Out.Seam.SetNumUninitialized(Out.Part.Num());
	Out.Rim.SetNumZeroed(Out.Part.Num());
	for (int32 i = 0; i < Out.Part.Num(); ++i)
	{
		Out.Pair[i] = S->Sewn->Pair[S->Weld[i]];
		Out.Seam[i] = S->Sewn->Seam[S->Weld[i]];
	}
	OutWelds = S->Welds;
	return Out.Pos.Num() == Out.Part.Num();
}
const FJfSewn* JfCutter::Sewn(const USkeletalMeshComponent* Body)
{
	const USkeletalMesh* Asset = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	const TSharedPtr<FStatic>* S = Asset ? Known.Find(FObjectKey(Asset)) : nullptr;
	return S && *S ? (*S)->Sewn.Get() : nullptr;
}

// ------------------------------------------------------------------------------------------------ following the bones
bool FJfFollow::Init(USkeletalMeshComponent* Body, const TArray<FJfMix>& In)
{
	const USkeletalMesh* Asset = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	const FSkeletalMeshRenderData* RD = Body ? Body->GetSkeletalMeshRenderData() : nullptr;
	const TSharedPtr<FStatic>* S = Asset ? Known.Find(FObjectKey(Asset)) : nullptr;
	if (!RD || !S || !*S) return false;
	const FSkeletalMeshLODRenderData& L = RD->LODRenderData[0];
	const FSkinWeightVertexBuffer& Skin = *Body->GetSkinWeightBuffer(0);
	Points = In;
	TArray<int32> Ren, Used;
	Ren.Init(-1, L.GetNumVertices());
	for (FJfMix& M : Points)
		for (int32 k = 0; k < 3; ++k)
		{
			if (M.At[k] < 0) continue;
			int32& n = Ren[M.At[k]];
			if (n < 0) n = Used.Add(M.At[k]);
			M.At[k] = n;
		}
	for (int32 v : Used)
	{
		Rest.Add(L.StaticVertexBuffers.PositionVertexBuffer.VertexPosition(v));
		FHold H;
		H.First = Bone.Num();
		for (const FSkelMeshRenderSection& Sec : L.RenderSections)
		{
			if (v < (int32)Sec.BaseVertexIndex || v >= (int32)(Sec.BaseVertexIndex + Sec.NumVertices)) continue;
			for (uint32 k = 0; k < Skin.GetMaxBoneInfluences(); ++k)
			{
				const float W = Skin.GetBoneWeight(v, k);
				if (W <= 0) continue;
				Bone.Add(Sec.BoneMap[Skin.GetBoneIndex(v, k)]);
				Weight.Add(W);
				++H.Num;
			}
			break;
		}
		float Sum = 0;
		for (int32 k = 0; k < H.Num; ++k) Sum += Weight[H.First + k];
		for (int32 k = 0; k < H.Num; ++k) Weight[H.First + k] /= FMath::Max(Sum, 1e-6f);
		Hold.Add(H);
	}
	for (const FShapeKey& K : (*S)->Keys)
	{
		FKey Q;
		Q.Name = K.Name;
		for (int32 i = 0; i < K.At.Num(); ++i)
			if (const int32 n = Ren[K.At[i]]; n >= 0)
			{
				Q.At.Add(n);
				Q.Move.Add(K.Move[i]);
			}
		if (Q.At.Num()) Keys.Add(MoveTemp(Q));
	}
	return true;
}
FMatrix44f FJfFollow::Blend(const TArray<FMatrix44f>& Bones, int32 Point) const
{
	const FJfMix& M = Points[Point];
	int32 B = 0;
	for (int32 k = 1; k < 3; ++k)
		if (M.At[k] >= 0 && M.Share[k] > M.Share[B]) B = k;
	const FHold& H = Hold[M.At[B]];
	FMatrix44f O(ForceInitToZero);
	for (int32 k = H.First, End = k + H.Num; k < End; ++k) O += Bones[Bone[k]] * Weight[k];
	return O;
}
void FJfFollow::Unturn(const TArray<FMatrix44f>& Bones, TArray<FVector3f>& Way) const
{
	if (Way.Num() != Points.Num()) return;
	ParallelFor(Points.Num(), [&](int32 i) { Way[i] = Blend(Bones, i).GetTransposed().TransformVector(Way[i]).GetSafeNormal(); });
}
void FJfFollow::Now(USkeletalMeshComponent* Body, const TArray<FMatrix44f>& Bones, TArray<FVector3f>& Out, const TArray<FVector3f>* Way,
					TArray<FVector3f>* OutWay)
{
	Moved = Rest;
	for (const FKey& K : Keys)
	{
		const float On = Body->GetMorphTarget(K.Name);
		if (FMath::Abs(On) < 1e-4f) continue;
		for (int32 i = 0; i < K.At.Num(); ++i) Moved[K.At[i]] += K.Move[i] * On;
	}
	Placed.SetNumUninitialized(Rest.Num());
	const EParallelForFlags Few = Rest.Num() < 4000 ? EParallelForFlags::ForceSingleThread : EParallelForFlags::None;
	ParallelFor(
		TEXT("JfFollow"), Rest.Num(), 1500,
		[&](int32 i)
		{
			FVector3f P = FVector3f::ZeroVector;
			for (int32 k = Hold[i].First, End = k + Hold[i].Num; k < End; ++k) P += FVector3f(Bones[Bone[k]].TransformPosition(Moved[i])) * Weight[k];
			Placed[i] = P;
		},
		Few);
	Out.SetNumUninitialized(Points.Num());
	const bool bWay = Way && OutWay && Way->Num() == Points.Num();
	if (bWay) OutWay->SetNumUninitialized(Points.Num());
	ParallelFor(
		TEXT("JfFollow"), Points.Num(), 1500,
		[&](int32 i)
		{
			const FJfMix& M = Points[i];
			FVector3f P = Placed[M.At[0]] * M.Share[0];
			if (M.At[1] >= 0) P += Placed[M.At[1]] * M.Share[1];
			if (M.At[2] >= 0) P += Placed[M.At[2]] * M.Share[2];
			Out[i] = P;
			if (bWay) (*OutWay)[i] = FVector3f(Blend(Bones, i).TransformVector((*Way)[i])).GetSafeNormal();
		},
		Few);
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
	constexpr double JfLightDepth = 1.6; // a light slash goes this far past the first skin it meets, in cm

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
				for (const auto& Q : Hit) Wind += Q.Value;
				if (Hit.Num() % 2 || Wind) // the outline has a gap on this row: take the row below, or a needle would stick out
				{
					if (y) FMemory::Memcpy(&Mask[y * W], &Mask[(y - 1) * W], W);
					continue;
				}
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
		Out.Art = MoveTemp(Img);
		Out.Wide = W;
		Out.High = H;
		const FVector A = C + X * Lo.X + Y * Lo.Y, B = C + X * Hi.X + Y * Lo.Y, D = C + X * Hi.X + Y * Hi.Y, E = C + X * Lo.X + Y * Hi.Y;
		Out.Pos = {A, B, D, A, D, E};
		Out.UV = {{0, 0}, {1, 0}, {1, 1}, {0, 0}, {1, 1}, {0, 1}};
		return true;
	}
	/** The part of an older cut face that lies on one side of a new cut. */
	bool ClipCap(const FJfCap& In, const FVector& C, const FVector& N, bool bFront, FJfCap& Out)
	{
		Out.Texture = In.Texture;
		Out.Art = In.Art;
		Out.Wide = In.Wide;
		Out.High = In.High;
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

void FJfCap::Bake()
{
	if (Texture || Art.Num() != Wide * High || !Art.Num()) return;
	Texture = UTexture2D::CreateTransient(Wide, High, PF_B8G8R8A8);
	if (!Texture) return;
	Texture->SRGB = true;
	Texture->Filter = TF_Bilinear;
	Texture->AddressX = Texture->AddressY = TA_Clamp;
	Texture->NeverStream = true;
	FTexture2DMipMap& Mip = Texture->GetPlatformData()->Mips[0];
	FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE), Art.GetData(), Art.Num() * sizeof(FColor));
	Mip.BulkData.Unlock();
	Texture->UpdateResource();
	Art.Empty();
}
bool JfCutter::Cut(const FJfMesh& G, const TArray<FJfCap>& Caps, const TArray<FJfBone>& Bones, const FJfInfo& Info, const FVector& C,
				   const FVector& RayA, const FVector& RayB, float Reach, bool bHeavy, int32& Welds, TArray<FJfChunk>& Out, FJfWear& Wear, FVector& N,
				   float Power, TArray<FJfSplit>& Splits)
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
	TArray<int32> MidOf; // one split edge for every new weld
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
			MidOf.Add(Mid.Num());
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
	const int32 NewW = NW - Welds;
	TArray<bool> Torn; // new points where the blade really parted things
	Torn.Init(false, NewW);
	TArray<uint8> PartW;
	PartW.SetNumZeroed(NewW);
	for (const FSeg& S : Seg) PartW[S.A - Welds] = PartW[S.B - Welds] = S.Part;
	auto Worn = [&](uint8 P) { return Info.Parts[P].bWorn; };
	// a light slash stops at the first skin or underwear along every line of sight
	constexpr int32 Bins = 400;
	TArray<double> Stop;
	const FVector Side0 = N ^ A;
	const double Arc = FMath::Max(1e-3, (double)FMath::Atan2(B | Side0, B | A));
	auto BinOf = [&](const FVector& V)
	{ return FMath::Clamp((int32)FMath::FloorToInt((FMath::Atan2(V | Side0, V | A) / Arc * .94 + .03) * Bins), 0, Bins - 1); };
	// how much flesh lies in the way, lump by lump: an arm, a neck, a trunk. What is too thick for this blow is only split
	struct FLump
	{
		FBox B = FBox(ForceInit);
		double Area = 0;
		bool bPass = true, bThin = false; // thin: a tail, an ear, a horn. Clothes do not hang on it
		TArray<int32> W;
		TArray<const FLoop*> L;
		int32 Part = -1, In = 0, All = 0; // how many of its points the blade reached
	};
	TArray<FLump> Lump;
	TMap<const FLoop*, int32> LumpOf;
	auto Meat_ = [&](uint8 P) { return (Info.Parts[P].bFlesh || Info.Parts[P].bBody) && !Info.Parts[P].bInside; };
	for (auto& K : Loops)
	{
		const FLoop& L = K.Value;
		if (!Meat_(L.Part) || L.In < 2) continue;
		FLump M;
		M.Part = L.Part;
		M.L.Add(&L);
		M.In = L.In;
		M.All = L.Seg.Num();
		for (const FSeg& S : L.Seg)
		{
			const FVector P = At[S.A], Q = At[S.B];
			M.B += P;
			M.W.Add(S.A);
			M.Area += ((P - C) ^ (Q - C)) | N;
		}
		M.Area = FMath::Abs(M.Area) * .5;
		for (int32 i = Lump.Num() - 1; i >= 0; --i) // parts that touch are one lump
		{
			if (!Lump[i].B.ExpandBy(1.2).Intersect(M.B)) continue;
			bool bNear = false;
			for (int32 a = 0; a < M.W.Num() && !bNear; a += 2)
				for (int32 b = 0; b < Lump[i].W.Num() && !bNear; b += 2) bNear = FVector::DistSquared(At[M.W[a]], At[Lump[i].W[b]]) < 1.5;
			if (!bNear) continue;
			if (Lump[i].Area > M.Area) M.Part = Lump[i].Part;
			M.B += Lump[i].B;
			M.Area += Lump[i].Area;
			M.In += Lump[i].In;
			M.All += Lump[i].All;
			M.W.Append(Lump[i].W);
			M.L.Append(Lump[i].L);
			Lump.RemoveAt(i);
		}
		Lump.Add(MoveTemp(M));
	}
	bool bSome = false;
	for (int32 i = 0; i < Lump.Num(); ++i)
	{
		Lump[i].bPass = bHeavy && Lump[i].In * 2 > Lump[i].All &&
						Lump[i].Area * (Info.Parts[Lump[i].Part].Name.StartsWith(TEXT("Torso")) ? 1.7 : 1.) <
							Power * FMath::FRandRange(.92f, 1.08f); // a trunk has a spine in it
		bSome |= !Lump[i].bPass;
		for (const FLoop* L : Lump[i].L) LumpOf.Add(L, i);
	}
	for (FLump& M : Lump)
		for (const TCHAR* K : {TEXT("Tail"), TEXT("Ear"), TEXT("Horn"), TEXT("Fin"), TEXT("Antenna"), TEXT("Tendril")})
			M.bThin |= Info.Parts[M.Part].Name.StartsWith(K);
	if (bHeavy)
	{
		FString Say;
		int32 Meat = 0, MeatIn = 0;
		for (auto& K : Loops)
			if (Meat_(K.Value.Part))
			{
				++Meat;
				MeatIn += K.Value.In;
			}
		Say = FString::Printf(TEXT(" [%d outlines, %d of flesh, %d points reached]"), Loops.Num(), Meat, MeatIn);
		for (const FLump& M : Lump)
			Say += FString::Printf(TEXT(" %s %.0f cm2 %s (%d of %d, %d loops),"), *Info.Parts[M.Part].Name, M.Area,
								   M.bPass ? TEXT("through") : TEXT("split"), M.In, M.All, M.L.Num());
		UE_LOG(LogTemp, Display, TEXT("JonF in the way, %.0f cm2 of force:%s"), FMath::Min(Power, 9999.f), *Say);
	}
	auto NearLump = [&](const FVector& P, double Most, bool bWide = false) // the lump of flesh this point belongs to, or -1
	{
		double Bd = Most * Most;
		int32 O = -1;
		for (int32 i = 0; i < Lump.Num(); ++i)
			if (!(bWide && Lump[i].bThin) && Lump[i].B.ComputeSquaredDistanceToPoint(P) < Bd)
				for (int32 k = 0; k < Lump[i].W.Num(); k += 2)
					if (const double d = FVector::DistSquared(At[Lump[i].W[k]], P); d < Bd)
					{
						Bd = d;
						O = i;
					}
		return O;
	};
	if (!bHeavy || bSome)
	{
		Stop.Init(1e9, Bins);
		for (const FSeg& S : Seg)
			if (Info.Parts[S.Part].bBody || Info.Parts[S.Part].bFlesh || Info.Parts[S.Part].bUnder)
			{
				const FVector P = At[S.A] - C, Q = At[S.B] - C;
				for (int32 k = 0; k <= 8; ++k)
				{
					const FVector V = P + (Q - P) * (k / 8.);
					double& D0 = Stop[BinOf(V)];
					D0 = FMath::Min(D0, V.Size());
				}
			}
	}
	// the splits: where the blade first meets each lump that stays in one piece
	for (const FLump& M : Lump)
	{
		if (M.bPass) continue;
		TArray<FVector> First;
		TArray<double> Far;
		First.SetNumZeroed(Bins);
		Far.Init(1e9, Bins);
		for (const FLoop* L : M.L)
			for (const FSeg& S : L->Seg)
				for (int32 k = 0; k <= 4; ++k)
				{
					const FVector V = FMath::Lerp(At[S.A], At[S.B], k / 4.) - C;
					const int32 b = BinOf(V);
					const double d = V.Size();
					if (d < Far[b] && d < Reach && ((A ^ V) | FanN) > 0 && ((V ^ B) | FanN) > 0)
					{
						Far[b] = d;
						First[b] = V + C;
					}
				}
		int32 From = -1, To = -1;
		for (int32 b = 0, s = -1, Gap = 0; b < Bins; ++b) // the longest stretch that nothing else covers
		{
			const bool bOn = Far[b] < 1e8 && Far[b] < Stop[b] + 2.5;
			Gap = bOn ? 0 : Gap + 1;
			if (bOn && s < 0) s = b;
			if (bOn && (From < 0 || b - s > To - From))
			{
				From = s;
				To = b;
			}
			if (Gap > 6) s = -1;
		}
		if (From < 0) continue;
		FJfSplit O;
		int32 Mid_ = (From + To) / 2;
		while (Mid_ > From && Far[Mid_] > 1e8) --Mid_;
		O.At = First[Mid_];
		const FVector D0 = First[To] - First[From];
		O.Half = (float)FMath::Max(1.2, D0.Size() * .5);
		O.Along = D0.Size() > .5 ? D0.GetSafeNormal() : ((O.At - C) ^ N).GetSafeNormal();
		O.Along = (O.Along - N * (O.Along | N)).GetSafeNormal();
		O.Out = (O.Along ^ N).GetSafeNormal();
		if ((O.Out | (C - O.At)) < 0) O.Out *= -1;
		O.Area = (float)M.Area;
		O.Part = M.Part;
		Splits.Add(O);
	}
	Splits.Sort([&](const FJfSplit& a, const FJfSplit& b) { return FVector::DistSquared(a.At, C) < FVector::DistSquared(b.At, C); });
	bool bAny = false, bBond = false;
	for (auto& K : Loops)
	{
		FLoop& L = K.Value;
		const bool bMost = L.In * 2 > L.Seg.Num();
		if (!Worn(L.Part))
		{
			L.bCut = bHeavy && bMost;
			if (L.bCut && bSome && !Info.Parts[L.Part].bUnder) // bones, hair and ears go with the flesh around them
			{
				const int32* Own = LumpOf.Find(&L);
				FVector Q = FVector::ZeroVector;
				for (const FSeg& S : L.Seg) Q += At[S.A] / L.Seg.Num();
				int32 i = Own ? *Own : -1;
				if (!Own)
					for (int32 k = 0; k < Lump.Num() && i < 0; ++k)
						if (Lump[k].B.ExpandBy(1).IsInside(Q)) i = k;
				if (!Own && i < 0) i = NearLump(Q, 6);
				if (i >= 0) L.bCut = Lump[i].bPass;
			}
			if (Info.Parts[L.Part].bUnder)
			{
				L.bCut = false; // decided below, once it is known how the body comes apart
				bBond |= bHeavy && bMost;
			}
			else if (L.bCut)
				for (const FSeg& S : L.Seg) Torn[S.A - Welds] = Torn[S.B - Welds] = true;
			continue;
		}
		for (const FSeg& S : L.Seg)
			for (int32 W : {S.A, S.B})
			{
				const FVector V = At[W] - C;
				bool bThrough = bHeavy;
				if (bHeavy && bSome) // over flesh that is only split, clothes open at the front and no further
					if (const int32 i = NearLump(At[W], 12, true); i >= 0) bThrough = Lump[i].bPass;
				if (bThrough ? bMost || Near(At[W]) : Near(At[W]) && V.Size() < Stop[BinOf(V)] + JfLightDepth) Torn[W - Welds] = true;
			}
	}
	auto Mend = [&](int32 w) { U.Join((Welds + w) * 2, (Welds + w) * 2 + 1); };
	for (int32 w = 0; w < NewW; ++w)
		if (!Torn[w] && !Info.Parts[PartW[w]].bUnder) Mend(w);
	// underwear is only ever cut together with the body under it
	auto Parted = [&](const FVector& P) // did the body come apart at the cut point closest to P
	{
		double Bd = 25;
		bool bApart = false;
		for (int32 w = 0; w < NewW; ++w)
		{
			const FJfPart& Q = Info.Parts[PartW[w]];
			if (!Q.bBody && !Q.bFlesh) continue;
			const double d = FVector::DistSquared(At[Welds + w], P);
			if (d >= Bd) continue;
			Bd = d;
			bApart = Torn[w] && U.Find((Welds + w) * 2) != U.Find((Welds + w) * 2 + 1);
		}
		return bApart;
	};
	for (auto& K : Loops)
	{
		FLoop& L = K.Value;
		if (!Info.Parts[L.Part].bUnder) continue;
		int32 Apart = 0, All = 0;
		if (bBond)
			for (const FSeg& S : L.Seg)
			{
				const FMid& M = Mid[MidOf[S.A - Welds]];
				const int32 Ra = G.Ref[M.Lo], Rb = G.Ref[M.Hi];
				if (D[Ra] == None || D[Rb] == None || (D[Ra] > 0) == (D[Rb] > 0)) continue; // both on one side of the blade: says nothing
				++All;
				Apart += U.Find(Ra * 2 + (D[Ra] > 0)) != U.Find(Rb * 2 + (D[Rb] > 0));
			}
		if (bBond && All < 3) // too few to tell, so look at the body right under it
			for (int32 i = 0; i < L.Seg.Num(); i += FMath::Max(1, L.Seg.Num() / 9))
			{
				++All;
				Apart += Parted(At[L.Seg[i].A]);
			}
		L.bCut = Apart * 2 > All;
		if (L.bCut && (bSome || !bHeavy)) // a lost tail or a trunk that is only split never takes it along
			for (int32 i = 0; i < L.Seg.Num() && L.bCut; i += FMath::Max(1, L.Seg.Num() / 24))
				if (const int32 k = NearLump(At[L.Seg[i].A], 8, true); k >= 0) L.bCut = Lump[k].bPass;
		if (L.bCut)
			for (const FSeg& S : L.Seg) Torn[S.A - Welds] = Torn[S.B - Welds] = true;
	}
	bool bClothes = false;
	for (int32 w = 0; w < NewW; ++w)
	{
		bAny |= Torn[w];
		bClothes |= Torn[w] && Worn(PartW[w]);
		if (!Torn[w] && Info.Parts[PartW[w]].bUnder) Mend(w);
	}
	if (!bAny) return false;
	TSet<int32> TornSet;
	for (int32 w = 0; w < NewW; ++w)
		if (Torn[w])
		{
			TornSet.Add(U.Find((Welds + w) * 2));
			TornSet.Add(U.Find((Welds + w) * 2 + 1));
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
		if (Worn(PartOf(Tri[t * 3]))) continue; // clothes are judged by JfLayers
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
		if (K < 0 && TornSet.Contains(O.R) && !Q.bUnder) return;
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
			if (Worn(PartOf(Tri[t * 3]))) continue;
			const int32 R = U.Find(WOf(Tri[t * 3]) * 2 + Side[t]);
			int32* K = Fast.Find(R);
			if (!K) K = &Fast.Add(R, Top(R));
			Comp.FindOrAdd(*K).Add(t);
		}
	}
	if (Comp.Num() < 2 && !bClothes) return false;
	TMap<int32, int32> ChunkOf;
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
		ChunkOf.Add(K.Key, Out.Num());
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
				M.AddFrom(G, i);
			else
			{
				const FMid& Q = Mid[i - NV];
				M.AddBetween(G, Q.Lo, Q.Hi, Q.F, At[Q.W], Q.W);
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
				if (L.Value.bCut && !Worn(L.Value.Part) && Top(U.Find(L.Value.Seg[0].A * 2 + s)) == K.Key) Ls.Add(&L.Value);
			FJfCap Cp;
			if (Ls.Num() && PaintCap(Ls, At, C, N, X, Y, Bones, Info, Cp))
			{
				Cp.Normal = s ? -N : N;
				H.Caps.Add(MoveTemp(Cp));
			}
		}
	}
	// the clothes, with every point on a cut edge once for each side
	TArray<uint8> Layer; // 1: this garment was touched, or the belt that holds it was
	Layer.SetNumZeroed(Info.Layers.Num());
	const bool bApart = ChunkOf.Num() > 1 || !Out.Num();
	for (int32 w = 0; w < NewW; ++w)
		if (Torn[w] && Worn(PartW[w])) Layer[Info.Parts[PartW[w]].Layer] = 1;
	for (int32 k = 0; k < Layer.Num(); ++k)
		if (Info.Layers[k].Under >= 0 && Layer[Info.Layers[k].Under] == 1 && !Layer[k]) Layer[k] = 2;
	for (int32 k = 0; k < Layer.Num(); ++k)
		if (Info.Layers[k].Under >= 0 && Layer[k] && !Layer[Info.Layers[k].Under])
			Layer[Info.Layers[k].Under] = 3; // comes along so the garment can feel it
	TMap<int64, int32> Done;
	FJfMesh& M = Wear.Mesh;
	for (int32 t = 0; t < Total; ++t)
	{
		const FJfPart& P = Info.Parts[PartOf(Tri[t * 3])];
		if (!P.bWorn || (!bApart && !Layer[P.Layer])) continue;
		M.Slot.Add(Slot[t]);
		for (int32 k = 0; k < 3; ++k)
		{
			const int32 i = Tri[t * 3 + k], s = Side[t];
			const bool bCut = i >= NV && Torn[Mid[i - NV].W - Welds];
			const int64 Key = (int64)i * 2 + (bCut ? s : 0);
			if (const int32* n = Done.Find(Key))
			{
				M.Tri.Add(*n);
				continue;
			}
			int32 n;
			if (i < NV)
			{
				n = M.AddFrom(G, i);
				const bool bHere = D[G.Weld[i]] > 0; // what lies on the other side of the blade is no longer next to it
				for (TArray<int32>* L : {&M.Pair, &M.Seam})
				{
					int32& w = (*L)[n];
					if (w >= 0 && (!D.IsValidIndex(w) || D[w] == None || (D[w] > 0) != bHere)) w = -1;
				}
			}
			else
			{
				const FMid& Q = Mid[i - NV];
				n = M.AddBetween(G, Q.Lo, Q.Hi, Q.F, At[Q.W], Q.W + (bCut && s ? NewW : 0));
				if (bCut) M.Rim[n] = s ? JfRimNewUp : JfRimNewDown;
			}
			Done.Add(Key, n);
			M.Tri.Add(n);
			const int32 R = M.Ref[n];
			const int32* H = D.IsValidIndex(R) && D[R] != None ? ChunkOf.Find(Top(U.Find(R * 2 + (D[R] > 0)))) : nullptr;
			Wear.Host.Add(H ? *H : -1);
		}
	}
	Welds = NW + NewW;
	return true;
}

#include "JfFace.h"
#include "JfFighter.h"
#include "JfPlayer.h"
#include "JfSoft.h"
#include "Camera/CameraComponent.h"
#include "Dom/JsonObject.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

// how far a neck and a pair of eyes go, in degrees
static constexpr double JfNeckSide = 48, JfNeckUp = 20, JfNeckDown = 26, JfEyeSide = 36, JfEyeUp = 22, JfSeen = 105;
static constexpr double JfHalf = .035, JfShut = .075, JfOpen = .045; // the parts of a blink, in seconds

int32 FJfFaceSet::Find(const FString& Mood) const
{
	const int32 i = Moods.IndexOfByPredicate([&](const FMood& M) { return M.Name == Mood; });
	return FMath::Max(i, 0);
}
TSharedPtr<FJfFaceSet> FJfFaceSet::Load(const TSharedPtr<FJsonObject>& In)
{
	const TSharedPtr<FJsonObject>* Q = nullptr;
	if (!In || !In->TryGetObjectField(TEXT("face"), Q)) return nullptr;
	const FJsonObject& J = **Q;
	TSharedPtr<FJfFaceSet> O = MakeShared<FJfFaceSet>();
	auto Pair = [&](const TCHAR* Name)
	{
		const TArray<TSharedPtr<FJsonValue>>& A = J.GetArrayField(Name);
		return FVector2D(A[0]->AsNumber(), A[1]->AsNumber());
	};
	O->Cell = Pair(TEXT("cell"));
	O->Size = Pair(TEXT("size"));
	O->Eye = Pair(TEXT("eye"));
	O->Reach = Pair(TEXT("reach"));
	O->Columns = (int32)J.GetNumberField(TEXT("columns"));
	O->Lids = (int32)J.GetNumberField(TEXT("lids"));
	O->Iris = (int32)J.GetNumberField(TEXT("iris"));
	O->Split = (float)J.GetNumberField(TEXT("split"));
	const TSharedPtr<FJsonObject> Eyes = J.GetObjectField(TEXT("eyes")), Mouths = J.GetObjectField(TEXT("mouths"));
	for (const auto& K : J.GetObjectField(TEXT("moods"))->Values)
	{
		const TArray<TSharedPtr<FJsonValue>>& A = K.Value->AsArray();
		FMood M;
		M.Name = FString(K.Key);
		const TArray<TSharedPtr<FJsonValue>>& E = Eyes->GetArrayField(A[0]->AsString());
		for (int32 i = 0; i < 3; ++i) M.Eyes[i] = (int32)E[i]->AsNumber();
		M.Mouth = (int32)Mouths->GetNumberField(A[1]->AsString());
		O->Moods.Add(M);
	}
	// moods that are only another pair of eyes with another mouth need no new pictures, so older parts lists get them here
	auto Both = [&](const TCHAR* Name, const TCHAR* EyesOf, const TCHAR* MouthOf)
	{
		if (O->Moods.ContainsByPredicate([&](const FMood& M) { return M.Name == Name; })) return;
		FMood M = O->Moods[O->Find(EyesOf)];
		M.Name = Name;
		M.Mouth = O->Moods[O->Find(MouthOf)].Mouth;
		O->Moods.Add(M);
	};
	if (O->Moods.Num())
	{
		Both(TEXT("Yawn"), TEXT("Out"), TEXT("Surprised"));
		Both(TEXT("Relaxed"), TEXT("Out"), TEXT("Smile"));
	}
	if (J.TryGetObjectField(TEXT("speech"), Q))
		for (const auto& K : (*Q)->Values) O->Speech.Add(FString(K.Key), (int32)K.Value->AsNumber());
	J.TryGetStringArrayField(TEXT("lines"), O->Lines);
	for (const auto& K : J.GetObjectField(TEXT("acts"))->Values)
	{
		TArray<FAct>& L = O->Acts.Add(FString(K.Key));
		for (const TSharedPtr<FJsonValue>& V : K.Value->AsArray())
		{
			const TArray<TSharedPtr<FJsonValue>>& A = V->AsArray();
			L.Add({O->Find(A[0]->AsString()), (float)A[1]->AsNumber()});
		}
	}
	return O->Moods.Num() ? O : nullptr;
}

// ------------------------------------------------------------------------------------------------ feelings, blinking and looking
static int32 JfRank(const FString& Act) // stronger things win
{
	static const TMap<FString, int32> R = {{TEXT("cut"), 9},  {TEXT("clothes"), 6}, {TEXT("ball_face"), 6}, {TEXT("friend"), 5},
										   {TEXT("back"), 5}, {TEXT("ball"), 4},	{TEXT("touch"), 4},		{TEXT("swing"), 3},
										   {TEXT("hop"), 3},  {TEXT("stretch"), 3}, {TEXT("notice"), 1},	{TEXT("close"), 1}};
	const int32* i = R.Find(Act);
	return i ? *i : 0;
}
void FJfFace::Feel(const FString& Act)
{
	const TArray<FJfFaceSet::FAct>* A = Set ? Set->Acts.Find(Act) : nullptr;
	if (!A || !A->Num() || bOut || (bDying && Act != TEXT("cut"))) return;
	const int32 R = JfRank(Act);
	if (R > 1) Quiet = 0;
	if (Queue.Num() && R < Rank) return;
	Queue = *A;
	Rank = R;
	if (Heard) Heard(Act);
	bOut = Act == TEXT("cut") && !bKeep;
	if (bOut) Mouths.Reset();
	if (R >= 3 && Blink < 0 && FMath::FRand() < .5f) Blink = 0; // a start makes her blink
}
void FJfFace::Fade(float Seconds)
{
	if (!Set) return;
	bDying = true;
	Rank = 10;
	Blink = -1;
	Queue = {{Set->Find(TEXT("Shout")), .45f},
			 {Set->Find(TEXT("Pain")), Seconds * .25f},
			 {Set->Find(TEXT("Surprised")), Seconds * .25f},
			 {Set->Find(TEXT("Worried")), FMath::Max(.1f, Seconds * .5f - .45f)},
			 {Set->Find(TEXT("Out")), 1e7f}};
}
void FJfFace::Show(int32 Mood, float Seconds)
{
	if (!Set || bOut || bDying) return;
	Queue = {{Mood, Seconds}};
	Rank = 8;
	Blink = -1;
	NextBlink = FMath::Max(NextBlink, 1.5f);
	Quiet = 0;
}
void FJfFace::Calmly(const FString& Name, float Seconds)
{
	if (!Set || bOut || bDying || (Queue.Num() && Rank > 1)) return;
	Queue = {{Set->Find(Name), Seconds}};
	Rank = 1;
	Quiet = 0;
}
void FJfFace::Reset()
{
	Queue.Reset();
	bOut = bDying = bKeep = false;
	Rank = 0;
	Blink = -1;
	Quiet = 0;
	Mouths.Reset();
	Head = HeadV = Gaze = FVector2D::ZeroVector;
}
/** The mouth for the letters at i, and how many letters it covers. Rough, but it reads as speech. A recorded voice can bring its own timing later. */
static const TCHAR* JfMouth(const FString& T, int32 i, int32& Used, float& Long)
{
	const TCHAR C = T[i], N = i + 1 < T.Len() ? T[i + 1] : TEXT(' ');
	Used = 1;
	Long = 1;
	auto Pair = [&](TCHAR A, TCHAR B) { return C == A && N == B; };
	if (Pair('t', 'h') || Pair('n', 'g') || Pair('l', 'l') || Pair('t', 't')) return Used = 2, TEXT("L");
	if (Pair('o', 'o') || Pair('o', 'u') || Pair('w', 'h')) return Used = 2, Long = 1.4f, TEXT("U");
	if (Pair('e', 'e') || Pair('e', 'a')) return Used = 2, Long = 1.4f, TEXT("E");
	if (Pair('s', 'h') || Pair('c', 'h')) return Used = 2, TEXT("U");
	switch (C)
	{
	case 'a':
		return Long = 1.3f, TEXT("A");
	case 'e':
		return Long = 1.1f, TEXT("E");
	case 'i':
	case 'y':
		return Long = 1.1f, TEXT("I");
	case 'o':
		return Long = 1.3f, TEXT("O");
	case 'u':
	case 'w':
	case 'q':
		return TEXT("U");
	case 'm':
	case 'b':
	case 'p':
		return TEXT("Rest");
	case 'f':
	case 'v':
		return TEXT("F");
	case 'l':
	case 't':
	case 'd':
	case 'n':
		return Long = .7f, TEXT("L");
	case 's':
	case 'z':
	case 'c':
	case 'x':
	case 'j':
		return Long = .8f, TEXT("I");
	case '.':
	case '!':
	case '?':
		return Long = 5, TEXT("Rest");
	case ',':
	case ';':
	case ':':
		return Long = 3, TEXT("Rest");
	default:
		return nullptr; // spaces, k, g, h and r keep the mouth as it is
	}
}
void FJfFace::Say(const FString& Text, float Seconds)
{
	Mouths.Reset();
	if (!Set || bOut || Set->Speech.IsEmpty()) return;
	const FString T = Text.ToLower();
	float All = 0;
	for (int32 i = 0, Used = 1; i < T.Len(); i += Used)
	{
		float Long = .4f;
		const TCHAR* Name = JfMouth(T, i, Used, Long);
		const int32* Cell = Name ? Set->Speech.Find(Name) : nullptr;
		if (!Cell && Name) continue;
		if (!Cell) // a silent letter only makes the last mouth last longer
		{
			if (Mouths.Num()) Mouths.Last().Seconds += .4f, All += .4f;
			continue;
		}
		if (Mouths.Num() && Mouths.Last().Cell == *Cell)
			Mouths.Last().Seconds += Long * .6f, All += Long * .6f;
		else
			Mouths.Add({*Cell, Long}), All += Long;
	}
	const float Scale = Seconds > 0 && All > 0 ? Seconds / All : .085f;
	for (FMouth& M : Mouths) M.Seconds *= Scale;
}
void FJfFace::Lips(const TArray<TPair<FString, float>>& In)
{
	Mouths.Reset();
	if (!Set || bOut || Set->Speech.IsEmpty()) return;
	for (const TPair<FString, float>& M : In)
	{
		const int32* Cell = Set->Speech.Find(M.Key);
		if (Cell)
			Mouths.Add({*Cell, M.Value});
		else if (Mouths.Num())
			Mouths.Last().Seconds += M.Value;
	}
}
const FString& FJfFace::Mood() const
{
	static const FString None;
	return Set ? Set->Moods[Now()].Name : None;
}
void FJfFace::Step(float Dt, const FVector2D& Dir, float Far, float Loose)
{
	if (!Set || bOut) return;
	Quiet += Dt;
	FarOff = Far;
	for (float Left = Dt * Pace; Mouths.Num() && Left > 0;) // a slow frame may skip a mouth, so the sentence never falls behind the voice
	{
		const float Use = FMath::Min(Left, Mouths[0].Seconds);
		Mouths[0].Seconds -= Use;
		Left -= Use;
		if (Mouths[0].Seconds <= 0) Mouths.RemoveAt(0);
		Quiet = 0;
	}
	if (Queue.Num())
	{
		Queue[0].Seconds -= Dt;
		if (Queue[0].Seconds <= 0) Queue.RemoveAt(0);
		if (!Queue.Num()) Rank = 0;
	}
	// eyes jump to a new place, then follow it smoothly. They are never perfectly still
	Jump -= Dt;
	if (Jump <= 0)
	{
		Jump = FMath::FRandRange(.5f, 1.7f);
		Twitch = FVector2D(FMath::FRandRange(-1.6f, 1.6f), FMath::FRandRange(-.9f, .9f));
	}
	const FVector2D Want = Dir + Twitch, Way = Want - Gaze;
	const double Off = Way.Size();
	if (Off > 25 && Blink < 0 && FMath::FRand() < .4f) Blink = 0; // people often blink when they look somewhere else
	Gaze += Off > 5 ? Way * FMath::Min(1., 620 * Dt / Off) : Way * (1 - FMath::Exp(-16. * Dt));
	// the head comes after the eyes and leaves small moves to them
	auto Share = [&](double A, double Low, double High)
	{ return FMath::Clamp(FMath::Sign(A) * FMath::Max(0., FMath::Abs(A) - 7) * .82, Low, High) * Loose; };
	const FVector2D Goal(Share(Gaze.X, -JfNeckSide, JfNeckSide), Share(Gaze.Y, -JfNeckDown, JfNeckUp));
	for (int32 i = FMath::CeilToInt(Dt * 120), n = i; i > 0; --i)
	{
		const double h = Dt / n;
		HeadV += ((Goal - Head) * 46. - HeadV * 12.) * h;
		Head += HeadV * h;
	}
	if (Blink >= 0)
	{
		Blink += Dt;
		if (Blink > JfHalf + JfShut + JfOpen)
		{
			Blink = -1;
			NextBlink = bTwice ? .12f : FMath::FRandRange(1.8f, 5.2f);
			bTwice = !bTwice && FMath::FRand() < .16f;
		}
	}
	else if ((NextBlink -= Dt) <= 0)
		Blink = 0;
}
FLinearColor FJfFace::Cells() const
{
	const FJfFaceSet::FMood& M = Set->Moods[Now()];
	const int32 Lid = Blink < 0 ? 0 : Blink < JfHalf ? 1 : Blink < JfHalf + JfShut ? 2 : 1, E = M.Eyes[Lid];
	return FLinearColor(E, Set->Lids + E, Set->Iris + E, Mouths.Num() ? Mouths[0].Cell : M.Mouth);
}
FLinearColor FJfFace::Look() const
{
	auto Vec = [](const FVector2D& A) // x to her left, y ahead, z up
	{
		const double Y = FMath::DegreesToRadians(A.X), P = FMath::DegreesToRadians(A.Y);
		return FVector(FMath::Sin(Y) * FMath::Cos(P), FMath::Cos(Y) * FMath::Cos(P), FMath::Sin(P));
	};
	const FVector At = Vec(Gaze - Head) * FMath::Clamp(FarOff, 35.f, 2000.f);
	FVector2D O[2];
	for (int32 i = 0; i < 2; ++i) // each eye by itself, so they turn in when something comes close
	{
		const FVector D = (At - FVector(i ? -Set->Eye.X : Set->Eye.X, 0, 0)).GetSafeNormal();
		O[i].X = FMath::Clamp(D.X / FMath::Sin(FMath::DegreesToRadians(JfEyeSide)), -1., 1.) * Set->Reach.X / Set->Size.X;
		O[i].Y = FMath::Clamp(D.Z / FMath::Sin(FMath::DegreesToRadians(JfEyeUp)), -1., 1.) * Set->Reach.Y / Set->Size.Y;
	}
	return FLinearColor((float)O[0].X, (float)O[0].Y, (float)O[1].X, (float)O[1].Y);
}

// ------------------------------------------------------------------------------------------------ what the character makes of the world
void AJfFighter::Notice(const FVector& At, float Seconds)
{
	WatchAt = At;
	Watch = Seconds;
}
void AJfFighter::Struck(const FVector& At)
{
	if (!bWhole) return;
	Face.Feel(FVector::Dist(At, EyesAt()) < 15 ? TEXT("ball_face") : TEXT("ball"));
}
FVector AJfFighter::EyesAt() const
{
	const UJfSoftMesh* S = Soft();
	if (!S || !Face.Set) return GetActorLocation() + FVector(0, 0, 60);
	const FVector Rested(0, S->HeadRest.GetLocation().Y + 9, Face.Set->Eye.Y);
	return S->GetComponentTransform().TransformPosition(S->HeadRaw.TransformPosition(S->HeadRest.InverseTransformPosition(Rested)));
}
void AJfFighter::ShowFace()
{
	if (!Face.Set) return;
	const FLinearColor C = Face.Cells(), L = Face.Look();
	for (int32 k : {1, 6}) // Face and Mask
		if (Looks.IsValidIndex(k) && Looks[k])
		{
			Looks[k]->SetVectorParameterValue(TEXT("FaceEyes"), C);
			Looks[k]->SetVectorParameterValue(TEXT("FaceLook"), L);
		}
}
void AJfFighter::BeginFace()
{
	Face.Set = Info->Face;
	if (!Face.Set)
	{
		UE_LOG(LogTemp, Warning, TEXT("JonF: %s has no faces in her parts list. Export her again with export_fbx.py"), *Who);
		return;
	}
	const FJfFaceSet& S = *Face.Set;
	for (int32 k : {1, 6})
		if (Looks[k])
		{
			Looks[k]->SetVectorParameterValue(TEXT("FaceGrid"), FLinearColor((float)S.Cell.X, (float)S.Cell.Y, S.Columns, 0));
			Looks[k]->SetVectorParameterValue(TEXT("FaceIris"), FLinearColor(S.PartL, S.PartR, S.PartLids, S.Split));
			Looks[k]->SetScalarParameterValue(TEXT("FaceOn"), 1);
		}
	ShowFace();
}
void AJfFighter::LiveFace(float Dt)
{
	UJfSoftMesh* S = Soft();
	if (!Face.Set || !S || Dt <= 0) return;
	if (!IsAlive()) // she sees nothing any more, but her face still moves
	{
		if (Face.bOut && !Face.bDying) return;
		Face.Step(Dt, FVector2D(0, bDead ? -6 : 0), 300, 0);
		if (bWhole) S->HeadTurn = Face.Head;
		ShowFace();
		return;
	}
	const FTransform& World = S->GetComponentTransform();
	const FVector Eyes = EyesAt();
	const FQuat Head = World.GetRotation() * S->HeadRaw.GetRotation() * S->HeadRest.GetRotation().Inverse();
	const FVector Ahead = Head.RotateVector(FVector(0, 1, 0)), Left = Head.RotateVector(FVector(1, 0, 0)), Up = Head.RotateVector(FVector(0, 0, 1));
	auto Angles = [&](const FVector& At)
	{
		const FVector D = (At - Eyes).GetSafeNormal();
		return FVector2D(FMath::RadiansToDegrees(FMath::Atan2(D | Left, D | Ahead)),
						 FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(D | Up, -1., 1.))));
	};
	auto Seen = [&](const FVector& At, double Far) { return FVector::Dist(At, Eyes) < Far && FMath::Abs(Angles(At).X) < JfSeen; };
	const AJfPlayer* P = Cast<AJfPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
	const FVector You = P ? P->Eye->GetComponentLocation() : FVector::ZeroVector;
	const bool bYou = P && Seen(You, 1200);
	Unseen = bYou ? 0 : Unseen + Dt;
	if (bYou && !bKnown) Face.Feel(TEXT("notice"));
	if (bYou)
		bKnown = true;
	else if (Unseen > 5)
		bKnown = false;
	const double Near = bYou ? FVector::Dist2D(You, Eyes) : 1e9;
	Closeness = Near < 95 ? Closeness + Dt : FMath::Min(Closeness, 0.f);
	if (Closeness > .5f)
	{
		Face.Feel(TEXT("close"));
		Closeness = -14; // not again for a while
	}
	if (Hurt()) // it does not stop hurting
	{
		if (!Face.Busy())
		{
			const float Any = FMath::FRand(); // her eyes stay open, apart from a short wince
			Face.Calmly(Any < .18f	 ? TEXT("Pain")
						: Any < .62f ? TEXT("Worried")
						: Any < .85f ? TEXT("Wary")
									 : TEXT("Angry"),
						Any < .18f ? FMath::FRandRange(.35f, .7f) : FMath::FRandRange(1.4f, 3.4f));
		}
		Face.Quiet = 0;
	}
	else if (Face.Quiet > 24)
	{
		Face.Feel(TEXT("bored"));
		Face.Quiet = 0;
	}
	// what to look at: a ball in the air, then something that just happened, then you, then whatever is around
	Watch -= Dt;
	Glance -= Dt;
	FVector At = You;
	bool bHas = bYou;
	double Best = 420;
	for (TActorIterator<AJfBall> It(GetWorld()); It; ++It)
	{
		const FVector B = It->GetActorLocation();
		const double D = FVector::Dist(B, Eyes);
		if (!It->Moving() || D > Best || !Seen(B, 420)) continue;
		Best = D;
		At = B;
		bHas = true;
	}
	const bool bBall = Best < 420;
	if (!bBall && Watch > 0 && Seen(WatchAt, 1500))
	{
		At = WatchAt;
		bHas = true;
	}
	else if (!bBall && Glance <= 0) // now and then she looks away for a moment. Staring without a break is odd
	{
		bAway = !bAway;
		Glance = bAway ? FMath::FRandRange(.5f, 1.1f) : FMath::FRandRange(4.f, 9.f);
		if (!bHas && !bAway) Glance = FMath::FRandRange(1.f, 2.8f);
		Aside = FVector2D(FMath::FRandRange(12.f, 34.f) * (FMath::RandBool() ? 1 : -1), FMath::FRandRange(-10.f, 9.f));
	}
	FVector2D Dir = bHas ? Angles(At) : Aside;
	if (bHas && bAway && !bBall && Watch <= 0 && !Face.Busy()) Dir = Dir * .4 + Aside;
	Face.Step(Dt, Dir, bHas ? (float)FVector::Dist(At, Eyes) : 300, Mind && Mind->Acting() ? .25f : ClipLeft > 0 ? .4f : 1.f);
	S->HeadTurn = Face.Head;
	ShowFace();
}

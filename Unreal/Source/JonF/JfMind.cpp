#include "JfMind.h"
#include "Animation/AnimSequence.h"
#include "Components/ArrowComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "JfFighter.h"
#include "JfPlayer.h"
#include "JfSoft.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static constexpr float JfTurnSpeed = 190;				  // degrees per second. life.py uses the same
static constexpr float JfBodyRadius = 17;				  // how close she gets to furniture, in cm
static constexpr float JfRestMin = .8f, JfRestMax = 4.5f; // seconds of plain idle between two things
static constexpr float JfWander = .55f;					  // how often she goes somewhere instead of doing something right here

bool FJfMind::bOn = true;
int32 FJfMind::Gait = 0;

/** The player, unless he is only a camera for a film. */
static const APawn* JfVisitor(const AActor* Me)
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(Me, 0);
	const AJfPlayer* J = Cast<AJfPlayer>(P);
	return J && J->bFilm ? nullptr : P;
}

AJfSpot::AJfSpot()
{
	PrimaryActorTick.bCanEverTick = false;
	UArrowComponent* A = CreateDefaultSubobject<UArrowComponent>(TEXT("Way"));
	RootComponent = A;
	A->ArrowColor = FColor(255, 160, 60);
}

// ------------------------------------------------------------------------------------------------ her list of moves
static void JfReadMoves(const FString& Who, const TCHAR* File, const TCHAR* Folder, TArray<FJfMove>& Out, AJfFighter& Me)
{
	FString Text;
	TSharedPtr<FJsonObject> J;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("JonF/Data") / Who + File)) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) || !J)
		return;
	const TArray<TSharedPtr<FJsonValue>>* L = nullptr;
	if (!J->TryGetArrayField(TEXT("clips"), L)) return;
	for (const TSharedPtr<FJsonValue>& V : *L)
	{
		const TSharedPtr<FJsonObject>& C = V->AsObject();
		if (!C) continue;
		FJfMove M;
		C->TryGetStringField(TEXT("name"), M.Name);
		UAnimSequence* Clip = LoadObject<UAnimSequence>(
			nullptr, *FString::Printf(TEXT("/Game/JonF/Characters/%s/%sAN_%s_%s"), *Who, Folder, *Who, *M.Name), nullptr, LOAD_Quiet | LOAD_NoWarn);
		if (!Clip) continue;
		auto Number = [&](const TCHAR* Key, float& To, float Times = 1)
		{
			double D = 0;
			if (C->TryGetNumberField(Key, D)) To = (float)D * Times;
		};
		Number(TEXT("speed"), M.Speed);
		Number(TEXT("near"), M.Near, 100);
		Number(TEXT("likes"), M.Likes);
		M.Seconds = Clip->GetPlayLength();
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (C->TryGetArrayField(TEXT("loop"), A) && A->Num() == 2)
		{
			M.LoopA = (float)(*A)[0]->AsNumber();
			M.LoopB = (float)(*A)[1]->AsNumber();
		}
		if (C->TryGetArrayField(TEXT("seat"), A) && A->Num() == 2) M.Seat = FVector2D((*A)[0]->AsNumber(), (*A)[1]->AsNumber());
		if (C->TryGetArrayField(TEXT("faces"), A))
			for (const TSharedPtr<FJsonValue>& F : *A)
			{
				const TArray<TSharedPtr<FJsonValue>>& P = F->AsArray();
				if (P.Num() == 2) M.Faces.Add({(float)P[0]->AsNumber(), P[1]->AsString()});
			}
		M.Clip = Me.MoveClips.Add(Clip);
		Out.Add(M);
	}
}
TSharedPtr<FJfMind> FJfMind::Make(AJfFighter& Me)
{
	const TCHAR* Line = FCommandLine::Get();
	FString S;
	for (const TCHAR* K : {TEXT("JfTest"), TEXT("JfFace"), TEXT("JfStress")}) // tests need her to stand still
		if (FParse::Param(Line, K)) return nullptr;
	if (FParse::Value(Line, TEXT("JfFilm="), S)) return nullptr;
	if (FParse::Value(Line, TEXT("JfTour="), S) && S != TEXT("life") && S != TEXT("mind") && S != TEXT("walk") && S != TEXT("fight") &&
		S != TEXT("gaits") && S != TEXT("touch") && S != TEXT("wound") && S != TEXT("meet"))
		return nullptr;
	TSharedPtr<FJfMind> O = MakeShared<FJfMind>();
	O->Me = &Me;
	JfReadMoves(Me.Who, TEXT("_Drop.txt"), TEXT("Drop/"), O->Moves, Me); // first, so a dropped clip called Walk or Yawn replaces ours
	JfReadMoves(Me.Who, TEXT("_Moves.txt"), TEXT(""), O->Moves, Me);
	UE_LOG(LogTemp, Display, TEXT("JonF mind: %s can do %d things"), *Me.Who, O->Moves.Num());
	if (!O->Moves.Num()) return nullptr;
	O->Stride = O->Find(TEXT("Walk"));
	O->Home = Me.GetActorLocation();
	O->Dice.Initialize((int32)GetTypeHash(Me.Who) + FMath::Rand());
	O->Left = O->Dice.FRandRange(.5f, 3.f);
	return O;
}
const FJfMove* FJfMind::Find(const FString& Name) const
{
	return Moves.FindByPredicate([&](const FJfMove& M) { return M.Name == Name; });
}
/** Each of them has her own taste for showing off. A clip of the owner called Walk or Strut comes first, see Make. */
void FJfMind::PickStride()
{
	const FJfMove *W = Find(TEXT("Walk")), *R = Find(TEXT("Strut"));
	const float Show = Me->Who == TEXT("Brawler") ? .55f : Me->Who == TEXT("Smith") ? .25f : Me->Who == TEXT("Singer") ? .75f : .40f;
	if (const FJfMove* L = Find(TEXT("Limp")); L && Me->Hurt())
	{
		Stride = L;
		return;
	}
	Stride = !R || !W ? (W ? W : R) : Gait == 1 ? W : Gait == 2 ? R : Dice.FRand() < Show ? R : W;
}
const FString& FJfMind::Doing() const
{
	static const FString Idle = TEXT("Idle");
	return Now ? Now->Name : Walking() && Stride ? Stride->Name : Idle;
}

// ------------------------------------------------------------------------------------------------ the room around her
bool FJfMind::Clear(const FVector& A, const FVector& B, float Radius) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(JfMind), false, Me);
	for (TActorIterator<AJfFighter> It(Me->GetWorld()); It; ++It) Q.AddIgnoredActor(*It); // people move out of the way by themselves, see Step
	if (const APawn* P = JfVisitor(Me)) Q.AddIgnoredActor(P);
	FHitResult H;
	// a little above the floor, so a rug or a doorstep does not stop her
	const FVector Up(0, 0, 12);
	return !Me->GetWorld()->SweepSingleByChannel(H, A + Up, B + Up, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, 82), Q);
}
bool FJfMind::Sees(const AJfFighter& Who) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(JfMind), false, Me);
	for (TActorIterator<AJfFighter> It(Me->GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
	FHitResult H;
	return !Me->GetWorld()->LineTraceSingleByChannel(H, Me->EyesAt(), Who.EyesAt(), ECC_Visibility, Q);
}
bool FJfMind::Room(float Cm) const
{
	const FVector At = Me->GetActorLocation();
	for (int32 i = 0; i < 8; ++i)
		if (const FVector D = FRotator(0, i * 45, 0).Vector() * (Cm - JfBodyRadius); !Clear(At, At + D, JfBodyRadius)) return false;
	for (TActorIterator<AJfFighter> It(Me->GetWorld()); It; ++It)
		if (*It != Me && FVector::Dist2D(It->GetActorLocation(), At) < Cm + 25) return false;
	return true;
}
/** Points in the open that can be reached from each other. Worked out once per level, shared by everyone. */
struct FJfWays
{
	TWeakObjectPtr<UWorld> World;
	TArray<FVector> At;
	TArray<TArray<int32>> Next;
};
static FJfWays JfWays_;
bool FJfMind::Route(const FVector& To)
{
	Path.Reset();
	const FVector From = Me->GetActorLocation();
	FVector Goal = To;
	Goal.Z = From.Z;
	if (Clear(From, Goal, JfBodyRadius))
	{
		Path.Add(Goal);
		return true;
	}
	FJfWays& W = JfWays_;
	if (W.World.Get() != Me->GetWorld())
	{
		W = FJfWays();
		W.World = Me->GetWorld();
		FBox B(ForceInit);
		TArray<FVector> Known;
		for (TActorIterator<AJfSpot> It(Me->GetWorld()); It; ++It) Known.Add(It->GetActorLocation());
		for (TActorIterator<AJfFighter> It(Me->GetWorld()); It; ++It) Known.Add(It->GetActorLocation());
		for (FVector& K : Known)
		{
			K.Z = From.Z;
			B += K;
		}
		B = B.ExpandBy(FVector(60, 60, 0));
		FRandomStream R(7);
		for (int32 i = 0; i < 400 && W.At.Num() < 40; ++i)
		{
			const FVector P(R.FRandRange(B.Min.X, B.Max.X), R.FRandRange(B.Min.Y, B.Max.Y), From.Z);
			bool bFar = Clear(P, P + FVector(0, 0, 1), 30);
			for (const FVector& O : W.At) bFar &= FVector::Dist2D(O, P) > 70;
			if (bFar) W.At.Add(P);
		}
		W.Next.SetNum(W.At.Num());
		for (int32 i = 0; i < W.At.Num(); ++i)
			for (int32 k = 0; k < i; ++k)
				if (FVector::Dist2D(W.At[i], W.At[k]) < 420 && Clear(W.At[i], W.At[k], JfBodyRadius + 3))
				{
					W.Next[i].Add(k);
					W.Next[k].Add(i);
				}
	}
	// the shortest way over those points
	const int32 N = W.At.Num();
	TArray<double> Cost;
	TArray<int32> Came;
	TArray<bool> Done;
	Cost.Init(1e9, N);
	Came.Init(INDEX_NONE, N);
	Done.Init(false, N);
	for (int32 i = 0; i < N; ++i)
		if (const double D = FVector::Dist2D(From, W.At[i]); D < 420 && Clear(From, W.At[i], JfBodyRadius)) Cost[i] = D;
	int32 Best = INDEX_NONE;
	while (true)
	{
		int32 i = INDEX_NONE;
		for (int32 k = 0; k < N; ++k)
			if (!Done[k] && Cost[k] < 1e8 && (i == INDEX_NONE || Cost[k] < Cost[i])) i = k;
		if (i == INDEX_NONE) return false;
		Done[i] = true;
		if (FVector::Dist2D(Goal, W.At[i]) < 420 && Clear(W.At[i], Goal, JfBodyRadius))
		{
			Best = i;
			break;
		}
		for (int32 k : W.Next[i])
			if (const double C = Cost[i] + FVector::Dist2D(W.At[i], W.At[k]); C < Cost[k])
			{
				Cost[k] = C;
				Came[k] = i;
			}
	}
	Path.Add(Goal);
	for (int32 i = Best; i != INDEX_NONE; i = Came[i]) Path.Insert(W.At[i], 0);
	while (Path.Num() > 1 && Clear(From, Path[1], JfBodyRadius)) Path.RemoveAt(0); // cut the first corners
	return true;
}
AJfFighter* FJfMind::Friend(float Cm) const
{
	AJfFighter* Best = nullptr;
	double Far = Cm;
	for (TActorIterator<AJfFighter> It(Me->GetWorld()); It; ++It)
		if (const double D = FVector::Dist2D(It->GetActorLocation(), Me->GetActorLocation()); *It != Me && It->IsAlive() && D < Far)
		{
			Far = D;
			Best = *It;
		}
	return Best;
}

// ------------------------------------------------------------------------------------------------ doing things
void FJfMind::Begin(const FJfMove& M, float InStay)
{
	Now = &M;
	State = EState::Act;
	bSteps = false;
	Stay = M.LoopB > M.LoopA ? InStay : 0;
	Felt = -1;
	Me->Blend(.30f);
	Me->Body->PlayAnimation(Me->MoveClips[M.Clip], false);
	if (Me->Voice && !bSaid) Me->Voice->Doing(M.Name);
	bSaid = false;
	Last.Add(M.Name);
	if (Last.Num() > 4) Last.RemoveAt(0);
}
void FJfMind::End()
{
	Now = nullptr;
	State = EState::Rest;
	bSteps = false;
	Left = FMath::Max(Linger, Dice.FRandRange(JfRestMin, JfRestMax));
	Linger = 0;
	Leave();
	Me->PlayIdle();
}
void FJfMind::Leave()
{
	if (Spot.IsValid() && Spot->User == Me) Spot->User = nullptr;
	Spot = nullptr;
}
void FJfMind::Listen(const FVector& To, float Seconds)
{
	if (State != EState::Rest || !Me->IsAlive() || Me->OnFloor()) return;
	FaceYaw = (To - Me->GetActorLocation()).Rotation().Yaw;
	Next.Reset();
	Linger = Seconds;
	State = EState::Turn;
}
void FJfMind::Hold(float Seconds)
{
	if (State != EState::Rest) Leave();
	Now = nullptr;
	Path.Reset();
	Next.Reset();
	State = EState::Rest;
	bSteps = false;
	Left = Seconds + Dice.FRandRange(JfRestMin, JfRestMax);
}
void FJfMind::StepBack(const FVector& Way, float Cm)
{
	Away = Way.GetSafeNormal2D() * Cm;
}
bool FJfMind::GoTo(const FVector& Where)
{
	const FVector To(Where.X, Where.Y, Me->GetActorLocation().Z);
	Hold(0);
	if (!Clear(To, To + FVector(0, 0, 1), JfBodyRadius) || !Route(To)) return false;
	FaceYaw = (To - Me->GetActorLocation()).Rotation().Yaw;
	Next.Reset();
	State = EState::Walk;
	PickStride();
	Stuck = 0;
	bSteps = true;
	Me->Blend(.25f);
	if (Stride) Me->Body->PlayAnimation(Me->MoveClips[Stride->Clip], true);
	return true;
}
void FJfMind::Reset()
{
	Hold(0);
}
bool FJfMind::Do(const FString& Name, float InStay)
{
	const FJfMove* M = Find(Name);
	if (!M || State == EState::Act || !Me->IsWhole() || Me->Hurt()) return false;
	Path.Reset();
	Begin(*M, InStay);
	return true;
}
bool FJfMind::TurnTo(float Yaw, float Dt)
{
	const float Is = Me->GetActorRotation().Yaw, Off = FMath::FindDeltaAngleDegrees(Is, Yaw);
	Me->SetActorRotation(FRotator(0, Is + FMath::Clamp(Off, -JfTurnSpeed * Dt, JfTurnSpeed * Dt), 0));
	return FMath::Abs(Off) < 1.5f;
}
void FJfMind::Choose()
{
	// somewhere else first, and there something that fits the place
	const bool bHurt = Me->Hurt();
	if (bHurt && Me->Voice && Dice.FRand() < .6f) Me->Voice->Speak(TEXT("hurt"), false, .3f);
	if (Stride && Dice.FRand() < (bHurt ? .45f : JfWander))
	{
		TArray<AJfSpot*> Free;
		for (TActorIterator<AJfSpot> It(Me->GetWorld()); It; ++It)
			if (!It->User.IsValid() && FVector::Dist2D(It->GetActorLocation(), Me->GetActorLocation()) > 80) Free.Add(*It);
		for (int32 Try = 0; Try < 4; ++Try)
		{
			FVector To = Home + FRotator(0, Dice.FRandRange(0, 360), 0).Vector() * Dice.FRandRange(80, 260);
			float Yaw = Dice.FRandRange(0, 360);
			FString What;
			AJfSpot* S = nullptr;
			if (Free.Num() && !bHurt && Dice.FRand() < .8f)
			{
				S = Free[Dice.RandRange(0, Free.Num() - 1)];
				TArray<FString> Names;
				S->Moves.ParseIntoArray(Names, TEXT(","));
				Names.RemoveAll(
					[&](FString& N)
					{
						N.TrimStartAndEndInline();
						return !Find(N) || Find(N)->Likes <= 0;
					});
				if (!Names.Num()) continue;
				What = Names[Dice.RandRange(0, Names.Num() - 1)];
				const FJfMove* M = Find(What);
				To = S->GetActorLocation() + S->GetActorForwardVector() * M->Seat.X; // a seat has to be right behind her
				Yaw = S->GetActorRotation().Yaw;
			}
			To.Z = Me->GetActorLocation().Z;
			if (!Clear(To, To + FVector(0, 0, 1), JfBodyRadius) || !Route(To)) continue;
			if (S)
			{
				S->User = Me;
				Spot = S;
			}
			Next = What;
			FaceYaw = Yaw;
			State = EState::Walk;
			PickStride();
			Stuck = 0;
			bSteps = true;
			Me->Blend(.25f);
			Me->Body->PlayAnimation(Me->MoveClips[Stride->Clip], true);
			return;
		}
	}
	if (bHurt) // she has no mind for anything else
	{
		Left = Dice.FRandRange(2.5f, 7.f);
		return;
	}
	// or something right here
	TArray<const FJfMove*> Can;
	TArray<float> Share;
	float All = 0;
	AJfFighter* F = Friend(320);
	if (Me->Voice && Dice.FRand() < .5f) // a word with somebody in the room, also from a few steps away
		if (AJfFighter* To = Friend(800); To && Sees(*To) && Me->Voice->Ask(*To))
		{
			FaceYaw = (To->GetActorLocation() - Me->GetActorLocation()).Rotation().Yaw;
			To->Notice(Me->EyesAt(), 6);
			Next = TEXT("Chat");
			State = EState::Turn;
			bSaid = true;
			return;
		}
	if (Me->Voice && Dice.FRand() < .4f) bSaid = Me->Voice->Speak(TEXT("bored"), false, .3f);
	for (const FJfMove& M : Moves)
	{
		if (&M == Stride || M.Seat.X > 0 || M.Name == TEXT("WarmHands") || M.Speed > 1) continue; // those need their place
		float W = M.Likes * (Last.Contains(M.Name) ? .08f : 1.f);
		if (M.Name == TEXT("Chat") || M.Name == TEXT("Wave")) W *= F ? 1.6f : .05f;
		if (M.Near > 70 && W > 0 && !Room(M.Near)) W = 0;
		if (W <= 0) continue;
		Can.Add(&M);
		Share.Add(W);
		All += W;
	}
	float R = Dice.FRand() * All;
	for (int32 i = 0; i < Can.Num(); ++i)
		if ((R -= Share[i]) <= 0 || i == Can.Num() - 1)
		{
			const FString& N = Can[i]->Name;
			if (F && (N == TEXT("Chat") || N == TEXT("Wave"))) // she turns to who she talks to, and that one looks back
			{
				FaceYaw = (F->GetActorLocation() - Me->GetActorLocation()).Rotation().Yaw;
				Next = N;
				State = EState::Turn;
				F->Notice(Me->EyesAt(), 5);
				bSaid = N == TEXT("Chat") && Me->Voice && Me->Voice->Ask(*F);
				return;
			}
			Begin(*Can[i], Dice.FRandRange(0, Can[i]->Near > 70 ? 14.f : 5.f));
			return;
		}
	Left = 2;
}
void FJfMind::Step(float Dt)
{
	if (!Path.Num() || !Stride)
	{
		State = EState::Turn;
		return;
	}
	const FVector At = Me->GetActorLocation();
	FVector D = Path[0] - At;
	D.Z = 0;
	const float Far = D.Size();
	if (Far < (Path.Num() > 1 ? 20.f : 4.f))
	{
		Path.RemoveAt(0);
		return;
	}
	const FVector Way = D / Far;
	// somebody in the way: wait a moment, then think again
	auto Blocks = [&](const AActor* A)
	{
		if (!A || A == Me) return false;
		const FVector O = (A->GetActorLocation() - At) * FVector(1, 1, 0);
		return O.Size() < 75 && (O.GetSafeNormal() | Way) > .5 && O.Size() < Far + 30;
	};
	bool bWait = Blocks(JfVisitor(Me));
	for (TActorIterator<AJfFighter> It(Me->GetWorld()); It && !bWait; ++It) bWait = It->IsAlive() && Blocks(*It);
	const float Yaw = Way.Rotation().Yaw, Off = FMath::Abs(FMath::FindDeltaAngleDegrees(Me->GetActorRotation().Yaw, Yaw));
	TurnTo(Yaw, Dt);
	if (bWait)
	{
		Stuck += Dt;
		Me->Body->SetPlayRate(0);
		if (Stuck > 1.2f)
		{
			Hold(0);
			Me->PlayIdle();
		}
		return;
	}
	Stuck = FMath::Max(0.f, Stuck - Dt);
	const float Slow = Path.Num() == 1 ? FMath::Min(1.f, Far / 25 + .35f) : 1.f,
				Go = FMath::Square(FMath::Max(0.f, FMath::Cos(FMath::DegreesToRadians(Off)))) * Slow;
	Me->Body->SetPlayRate(FMath::Max(Go, .55f)); // the feet go as fast as she does, so they do not slide
	FVector To = At + Me->GetActorForwardVector() * FMath::Min(Stride->Speed * Go * Dt, Far);
	To.Z = At.Z;
	if (Clear(At, To, JfBodyRadius - 2))
		Me->SetActorLocation(To);
	else if ((Stuck += Dt * 3) > 1)
	{
		Hold(0);
		Me->PlayIdle();
	}
}
void FJfMind::Act(float Dt)
{
	const float T = Me->Body->GetPosition();
	if (Stay > 0 && T >= Now->LoopB - .02f)
	{
		Stay -= Now->LoopB - Now->LoopA;
		Me->Blend(.35f);
		Me->Body->SetPosition(Now->LoopA, false);
		Felt = -1;
	}
	for (int32 i = Now->Faces.Num() - 1; i >= 0; --i)
		if (T >= Now->Faces[i].At)
		{
			if (i != Felt) Me->Face.Calmly(Now->Faces[i].Mood, (i + 1 < Now->Faces.Num() ? Now->Faces[i + 1].At : Now->Seconds) - T);
			Felt = i;
			break;
		}
	if (T >= Now->Seconds - .25f) End(); // the last quarter second melts into the idle
}
void FJfMind::Tick(float Dt)
{
	if (!Me || !Me->IsAlive() || Me->Body->bPauseAnims || Dt <= 0) return;
	if (!Away.IsNearlyZero(.3))
	{
		const FVector D = Away * FMath::Min(1.f, Dt * 7), At = Me->GetActorLocation();
		Away -= D;
		if (Clear(At, At + D, JfBodyRadius - 2)) Me->SetActorLocation(At + D);
	}
	if (Me->OnFloor()) // she cannot get up
	{
		if ((Left -= Dt) <= 0)
		{
			Left = Dice.FRandRange(6, 15);
			if (Me->Voice) Me->Voice->Speak(TEXT("hurt"), false, .1f);
		}
		return;
	}
	if (!bOn)
	{
		if (State == EState::Walk || State == EState::Turn)
		{
			Hold(0);
			Me->PlayIdle();
		}
		else if (State == EState::Act)
		{
			Stay = 0;
			Act(Dt);
		}
		return;
	}
	Greeted -= Dt;
	if (State == EState::Rest && Greeted <= 0) // you come close: she turns to you and says hello in her own way
		if (const APawn* P = JfVisitor(Me); P && FVector::Dist2D(P->GetActorLocation(), Me->GetActorLocation()) < 230)
		{
			Greeted = Dice.FRandRange(45, 90);
			FaceYaw = (P->GetActorLocation() - Me->GetActorLocation()).Rotation().Yaw;
			const TCHAR* Hello[] = {TEXT("Wave"), TEXT("CrossArms"), TEXT("Chat"), TEXT("Laugh")};
			if (!Me->Hurt()) Next = Hello[Dice.RandRange(0, 3)];
			State = EState::Turn;
			bSaid = Me->Voice && Me->Voice->Speak(Me->Hurt() ? TEXT("hurt") : TEXT("notice"), false, .5f);
			return;
		}
	switch (State)
	{
	case EState::Rest:
		if ((Left -= Dt) <= 0) Choose();
		break;
	case EState::Walk:
		Step(Dt);
		break;
	case EState::Turn:
	{
		// she turns on the spot with small steps
		if (Stride && !bSteps && FMath::Abs(FMath::FindDeltaAngleDegrees(Me->GetActorRotation().Yaw, FaceYaw)) > 20)
		{
			bSteps = true;
			Me->Blend(.2f);
			Me->Body->PlayAnimation(Me->MoveClips[Stride->Clip], true);
		}
		if (bSteps) Me->Body->SetPlayRate(.8f);
		if (!TurnTo(FaceYaw, Dt)) break;
		Me->Body->SetPlayRate(1);
		const FJfMove* M = Next.IsEmpty() ? nullptr : Find(Next);
		Next.Reset();
		if (M)
			Begin(*M, M->Seat.X > 0 ? Dice.FRandRange(6, 30) : Dice.FRandRange(0, 8));
		else
			End();
		break;
	}
	case EState::Act:
		Act(Dt);
		break;
	}
}

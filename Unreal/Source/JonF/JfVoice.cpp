#include "JfVoice.h"
#include "Components/AudioComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "JfFighter.h"
#include "JfPlayer.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

static constexpr float JfHear = 900; // how far away the words still show on the screen, in cm
/** Nobody starts to chat before this moment, in seconds of this level. Shared by everyone, so they do not talk over each other. */
static float JfQuietUntil = 0;
static TWeakObjectPtr<UWorld> JfQuietWorld;

/** Quieter and duller with distance, and muffled behind a wall (SND-1 and SND-2). */
static USoundAttenuation* JfAttenuation(UObject* Outer)
{
	USoundAttenuation* A = NewObject<USoundAttenuation>(Outer);
	FSoundAttenuationSettings& S = A->Attenuation;
	S.bAttenuate = S.bSpatialize = true;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	S.dBAttenuationAtMax = -42;
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(140);
	S.FalloffDistance = 1900;
	S.bAttenuateWithLPF = true;
	S.LPFRadiusMin = 350;
	S.LPFRadiusMax = 1900;
	S.LPFFrequencyAtMin = 20000;
	S.LPFFrequencyAtMax = 2400;
	S.bEnableOcclusion = true;
	S.OcclusionTraceChannel = ECC_Visibility;
	S.OcclusionLowPassFilterFrequency = 900;
	S.OcclusionVolumeAttenuation = .45f;
	S.OcclusionInterpolationTime = .35f;
	return A;
}
TSharedPtr<FJfVoice> FJfVoice::Make(AJfFighter& Me)
{
	FString Text;
	TSharedPtr<FJsonObject> J;
	if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("JonF/Data") / Me.Who + TEXT("_Voice.txt"))) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), J) || !J)
		return nullptr;
	const TArray<TSharedPtr<FJsonValue>>* L = nullptr;
	if (!J->TryGetArrayField(TEXT("lines"), L)) return nullptr;
	TSharedPtr<FJfVoice> O = MakeShared<FJfVoice>();
	O->Me = &Me;
	for (const TSharedPtr<FJsonValue>& V : *L)
	{
		const TSharedPtr<FJsonObject>& C = V->AsObject();
		if (!C) continue;
		FJfLine N;
		N.Id = C->GetStringField(TEXT("id"));
		N.Kind = N.Id;
		int32 Cut = INDEX_NONE;
		if (N.Id.FindLastChar(TEXT('_'), Cut) && N.Id.Mid(Cut + 1).IsNumeric()) N.Kind = N.Id.Left(Cut);
		N.Text = C->GetStringField(TEXT("text"));
		USoundWave* W =
			LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/JonF/Characters/%s/Voice/%s"), *Me.Who, *C->GetStringField(TEXT("sound"))),
								   nullptr, LOAD_Quiet | LOAD_NoWarn);
		if (!W) continue;
		N.Sound = Me.VoiceSounds.Add(W);
		N.Seconds = W->Duration;
		const TArray<TSharedPtr<FJsonValue>>* M = nullptr;
		if (C->TryGetArrayField(TEXT("mouths"), M))
			for (int32 i = 0; i < M->Num(); ++i)
			{
				auto At = [&](int32 k) { return k < M->Num() ? (float)(*M)[k]->AsArray()[0]->AsNumber() : N.Seconds; };
				if (i == 0 && At(0) > 0) N.Mouths.Add({TEXT("Rest"), At(0)});
				N.Mouths.Add({(*M)[i]->AsArray()[1]->AsString(), FMath::Max(.01f, At(i + 1) - At(i))});
			}
		O->Lines.Add(N);
	}
	if (!O->Lines.Num()) return nullptr;
	Me.VoiceOut->AttenuationSettings = JfAttenuation(&Me);
	UE_LOG(LogTemp, Display, TEXT("JonF voice: %s has %d lines"), *Me.Who, O->Lines.Num());
	return O;
}
bool FJfVoice::Has(const FString& Kind) const
{
	return Lines.ContainsByPredicate([&](const FJfLine& L) { return L.Kind == Kind; });
}
static float JfNow(const AJfFighter* Me)
{
	if (JfQuietWorld.Get() != Me->GetWorld()) // another level starts from zero
	{
		JfQuietWorld = Me->GetWorld();
		JfQuietUntil = 0;
	}
	return (float)Me->GetWorld()->GetRealTimeSeconds(); // voices do not slow down with the world
}
bool FJfVoice::Speak(const FString& Kind, bool bMust, float InWait)
{
	if (!Me || Me->Face.bOut) return false;
	const float T = JfNow(Me);
	if (!bMust && (Talking() || Hush > 0 || T < JfQuietUntil)) return false;
	if (const float* R = Rest.Find(Kind); R && *R > 0) return false;
	TArray<int32>& F = Fresh.FindOrAdd(Kind);
	if (!F.Num())
		for (int32 i = 0; i < Lines.Num(); ++i)
			if (Lines[i].Kind == Kind) F.Add(i);
	if (!F.Num()) return false;
	const int32 k = FMath::RandRange(0, F.Num() - 1);
	Stop();
	Next = &Lines[F[k]];
	F.RemoveAt(k);
	Wait_ = FMath::Max(InWait, .001f);
	Rest.Add(Kind, bMust ? 2.5f : 20.f);
	JfQuietUntil = T + InWait + Next->Seconds + FMath::FRandRange(3.f, 9.f);
	return true;
}
void FJfVoice::Start()
{
	if (!Next || Me->Face.bOut) return;
	Me->VoiceOut->SetSound(Me->VoiceSounds[Next->Sound]);
	Me->VoiceOut->Play();
	Me->Face.Lips(Next->Mouths);
	Left = Next->Seconds;
	Hush = Next->Seconds + FMath::FRandRange(4.f, 10.f);
	const APawn* P = UGameplayStatics::GetPlayerPawn(Me, 0);
	if (const AJfPlayer* J = Cast<AJfPlayer>(P); J && !J->bFilm && FVector::Dist(P->GetActorLocation(), Me->GetActorLocation()) < JfHear)
		const_cast<AJfPlayer*>(J)->Hear(Me->Who, Next->Text, Next->Seconds);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(Me, 0);
	UE_LOG(LogTemp, Display, TEXT("JonF says %.3f %s %s %.0f"), JfNow(Me), *Me->Who, *Next->Id,
		   Cam ? FVector::Dist(Cam->GetCameraLocation(), Me->EyesAt()) : 0.);
	Next = nullptr;
}
void FJfVoice::Stop()
{
	if (Left > 0)
	{
		Me->VoiceOut->FadeOut(.05f, 0);
		Me->Face.Lips({});
	}
	Left = Wait_ = 0;
	Next = nullptr;
	Answer = nullptr;
}
void FJfVoice::Tick(float Real)
{
	Hush -= Real;
	for (TPair<FString, float>& R : Rest) R.Value -= Real;
	if (Me->Face.bOut)
	{
		if (Talking()) Stop(); // no head, no words
		return;
	}
	if (!Talking())
	{
		if (Chain.Num())
		{
			const FString K = Chain[0];
			Chain.RemoveAt(0);
			Rest.Remove(K);
			Speak(K, true, .22f);
		}
		else if (Me->Face.bDying)
			Me->Face.bOut = true; // that was the last of it
	}
	if (Wait_ > 0 && (Wait_ -= Real) <= 0)
	{
		Wait_ = 0;
		Start();
	}
	else if (Left > 0 && (Left -= Real) <= 0)
	{
		Left = 0;
		if (AJfFighter* F = Answer.Get(); F && F->Voice && F->IsAlive() && F->Voice->Speak(AnswerKind, true, .35f) && F->Mind)
			F->Mind->Do(TEXT("Chat"));
		Answer = nullptr;
	}
}
void FJfVoice::Forget()
{
	Chain.Reset();
	Stop();
}
void FJfVoice::Die(float Seconds)
{
	Forget();
	Chain = {TEXT("scream")};
	if (Seconds > 1.6f) Chain.Add(TEXT("dying"));
	if (Seconds > 3.4f || (Seconds <= 1.6f && FMath::FRand() < .6f)) Chain.Add(TEXT("last"));
}
void FJfVoice::Maimed()
{
	Forget();
	Chain = {TEXT("scream"), TEXT("hit")};
}
void FJfVoice::React(const FString& Act)
{
	if (bMute || Me->Face.bDying) return;
	if (Act == TEXT("cut"))
	{
		Forget();
		return;
	}
	if (Act == TEXT("swing") && Has(TEXT("fight")) && FMath::FRand() < .45f)
	{
		Speak(TEXT("fight"), false, .15f);
		return;
	}
	// things done to her always get an answer, the rest only sometimes
	static const TSet<FString> Must = {TEXT("clothes"), TEXT("touch"), TEXT("ball"), TEXT("ball_face"), TEXT("friend"), TEXT("back")};
	static const TMap<FString, float> May = {
		{TEXT("notice"), .85f}, {TEXT("swing"), .7f}, {TEXT("close"), .4f}, {TEXT("hop"), .6f}, {TEXT("bored"), .8f}};
	if (Must.Contains(Act))
	{
		const FString Kind = Act == TEXT("ball_face") ? TEXT("ball") : Act;
		if (Kind == TEXT("friend") || Kind == TEXT("back")) // everybody near sees it, one of them speaks
		{
			if (JfNow(Me) >= JfQuietUntil || FMath::FRand() < .25f) Speak(Kind, JfNow(Me) >= JfQuietUntil, .25f);
		}
		else
			Speak(Kind, true, .08f);
	}
	else if (const float* C = May.Find(Act); C && FMath::FRand() < *C)
		Speak(Act, false, Act == TEXT("notice") ? .3f : .1f);
}
void FJfVoice::Doing(const FString& Move)
{
	// seconds until her mouth is free or the punch lands
	static const TMap<FString, float> Late = {{TEXT("Yawn"), .9f},		 {TEXT("Laugh"), .3f},		{TEXT("ShadowBox"), 1.2f},
											  {TEXT("SitStool"), 1.7f},	 {TEXT("WarmHands"), 1.3f}, {TEXT("WipeBrow"), 1.9f},
											  {TEXT("ShadeEyes"), 1.6f}, {TEXT("CheckFloor"), 4.6f}};
	const float* L = Late.Find(Move);
	if (Has(Move) && FMath::FRand() < .75f) Speak(Move, false, L ? *L : .4f);
}
bool FJfVoice::Ask(AJfFighter& Friend)
{
	const FString Kind = TEXT("ask_") + Friend.Who, Back = TEXT("answer_") + Me->Who;
	if (!Friend.Voice || Friend.Voice->Talking() || !Friend.Voice->Has(Back) || !Speak(Kind, false, .35f)) return false;
	Rest.Add(Kind, 75.f);
	Answer = &Friend;
	if (Friend.Mind) Friend.Mind->Listen(Me->GetActorLocation(), Left + 9);
	AnswerKind = Back;
	return true;
}

#pragma once
#include "CoreMinimal.h"
#include "UObject/WeakObjectPtr.h"
class AJfFighter;
class UAudioComponent;
class USoundAttenuation;

/** One recorded sentence. Comes from Content/JonF/Data/<Who>_Voice.txt, written by Tools/audio/voices.py, so new lines need no code. */
struct FJfLine
{
	FString Id;	  // "notice_2"
	FString Kind; // "notice": what it is for. An act from her face list, a clip name, or ask_<Name> and answer_<Name>
	FString Text;
	int32 Sound = INDEX_NONE; // number in AJfFighter::VoiceSounds
	float Seconds = 1;
	TArray<TPair<FString, float>> Mouths; // mouth, and for how long
};

/** What a character says and when. She has one voice, only one person chats at a time, and nobody repeats herself until she has said everything of
 * that kind. Her voice gets quieter and duller with distance and behind walls. */
class FJfVoice
{
public:
	/** Nothing if she has no recorded lines. */
	static TSharedPtr<FJfVoice> Make(AJfFighter& Me);
	/** Says a line of this kind. Must: somebody did something to her, so she interrupts herself and others. Otherwise she waits for a quiet moment
	 * and may keep silent. Wait: seconds until she starts. False if she says nothing. */
	bool Speak(const FString& Kind, bool bMust = false, float Wait = 0);
	/** Something happened to her: the same acts as her face. */
	void React(const FString& Act);
	/** She started to do something by herself, by clip name. */
	void Doing(const FString& Move);
	/** Asks a friend something, and the friend answers. False if they have nothing to say to each other. */
	bool Ask(AJfFighter& Friend);
	void Tick(float Real);
	void Stop();
	/** Her last words: a scream, then what comes after it, as far as the time allows. Seconds: how long she has. */
	void Die(float Seconds);
	/** She lost something, but she lives. */
	void Maimed();
	void Forget();
	bool bMute = false; // somebody else speaks about this one
	bool Talking() const { return Left > 0 || Wait_ > 0; }
	bool Has(const FString& Kind) const;

private:
	AJfFighter* Me = nullptr;
	TArray<FJfLine> Lines;
	TMap<FString, TArray<int32>> Fresh; // by kind: lines she has not said lately
	const FJfLine* Next = nullptr;
	float Left = 0, Wait_ = 0, Hush = 0; // of this line, until the next one, and how long she stays quiet by herself
	TMap<FString, float> Rest;			 // by kind: seconds until she may say that again
	TWeakObjectPtr<AJfFighter> Answer;	 // who answers when she is done
	FString AnswerKind;
	TArray<FString> Chain; // said one after the other, whatever happens
	void Start();
};

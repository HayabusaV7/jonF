#pragma once
#include "CoreMinimal.h"
class FJsonObject;

/** The faces of one character, painted by Tools/shared/expressions.py. A mood is a pair of eyes and a mouth. An act is something that happens to her,
 * with the moods that follow. All of it comes from her parts list, so new moods and reactions need no code. */
struct FJfFaceSet
{
	struct FMood
	{
		FString Name;
		int32 Eyes[3] = {0, 0, 0}; // open, half closed, closed
		int32 Mouth = 0;
	};
	struct FAct
	{
		int32 Mood = 0;
		float Seconds = 1;
	};
	TArray<FMood> Moods;
	TMap<FString, TArray<FAct>> Acts;
	FVector2D Cell = FVector2D(120, 170), Size = FVector2D(24, 34); // one picture in pixels and in cm
	int32 Columns = 17, Lids = 0, Iris = 0;
	float Split = .7f;							 // below this height the mouth picture is used, 0 top to 1 bottom
	FVector2D Eye = FVector2D(3.8, 140);		 // how far each eye is from the middle, and its height at rest, in cm
	FVector2D Reach = FVector2D(1, .6);			 // how far an iris can move, in cm
	TMap<FString, int32> Speech;				 // mouths for talking: Rest A E I O U F L Open. Empty if she has none
	TArray<FString> Lines;						 // what she can say
	int32 PartL = -1, PartR = -1, PartLids = -1; // part numbers
	int32 Find(const FString& Mood) const;		 // 0 if there is no such mood
	static TSharedPtr<FJfFaceSet> Load(const TSharedPtr<FJsonObject>& In);
};

/** Where she looks and how she feels, frame by frame. Knows nothing about actors: AJfFighter tells it what is going on, see LiveFace. */
struct FJfFace
{
	TSharedPtr<FJfFaceSet> Set;
	/** Something happened, such as "ball" or "clothes". Weaker things do not interrupt stronger ones. */
	void Feel(const FString& Act);
	/** Holds one mood for a while, whatever happens. */
	void Show(int32 Mood, float Seconds);
	/** A face that goes with what she is doing. Anything that happens to her comes first. */
	void Calmly(const FString& Mood, float Seconds);
	void Reset();
	/** She is dying: pain, then fear, then nothing. Seconds: until her eyes close. Nothing else reaches her face from now on. */
	void Fade(float Seconds);
	bool bDying = false, bKeep = false; // bKeep: the next cut leaves her head on her shoulders, so face and voice go on
	/** Moves her mouth to a sentence. Seconds: how long the voice line is, or 0 to guess it from the text. */
	void Say(const FString& Text, float Seconds = 0);
	/** The same with the timing of a recorded voice: each mouth, and for how many seconds. Empty closes her mouth. */
	void Lips(const TArray<TPair<FString, float>>& In);
	/** Called for everything she feels, so a voice can go with it. */
	TFunction<void(const FString&)> Heard;
	float Pace = 1; // how much faster lips run than the world, in slow motion
	bool Talking() const { return Mouths.Num() > 0; }
	/** Dir: the way from her eyes to what she looks at, as degrees to her left and up, measured from where her head would point by itself.
	 * Far: how far away it is, in cm. Loose: how much her head may follow, 0 to 1. */
	void Step(float Dt, const FVector2D& Dir, float Far, float Loose);
	/** Cells for the material: skin, lids, iris, mouth. */
	FLinearColor Cells() const;
	/** How far both irises have moved, in cells: her left, then her right. */
	FLinearColor Look() const;
	FVector2D Head = FVector2D::ZeroVector; // how far her head has turned, in degrees to her left and up
	const FString& Mood() const;
	bool Busy() const { return Queue.Num() > 0; }
	bool bOut = false; // eyes closed for good
	float Quiet = 0;   // seconds since anything happened

private:
	TArray<FJfFaceSet::FAct> Queue;
	struct FMouth
	{
		int32 Cell = 0;
		float Seconds = 0;
	};
	TArray<FMouth> Mouths; // the rest of the sentence, next mouth first
	int32 Rank = 0;
	int32 Now() const { return Queue.Num() ? Queue[0].Mood : 0; }
	float Blink = -1, NextBlink = 2, Jump = 0, FarOff = 200;
	bool bTwice = false;
	FVector2D Gaze = FVector2D::ZeroVector, HeadV = FVector2D::ZeroVector, Twitch = FVector2D::ZeroVector;
};

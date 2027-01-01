#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "JfRack.generated.h"
class AJfGarment;
class UMaterialInterface;
class UStaticMeshComponent;

/** A wooden frame with a cloth on hooks, for testing: pull it, tear it, cut it, walk through it. Key R hangs up a new one. */
UCLASS()
class JONF_API AJfRack : public AActor
{
	GENERATED_BODY()
public:
	AJfRack();
	UPROPERTY(VisibleAnywhere, Category = "JonF") TObjectPtr<UStaticMeshComponent> Frame;
	/** Width and height of the cloth in cm, and where its upper edge hangs over the floor. */
	UPROPERTY(EditAnywhere, Category = "JonF") FVector2D Size = FVector2D(130, 165);
	UPROPERTY(EditAnywhere, Category = "JonF") float Top = 196;
	UPROPERTY(EditAnywhere, Category = "JonF") bool bLeather = false;
	UPROPERTY(EditAnywhere, Category = "JonF") TObjectPtr<UMaterialInterface> Look;
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	void Hang();
	/** Returns how many threads were cut. */
	int32 Slash(const FVector& Eye, const FVector& RayA, const FVector& RayB, float Reach);

private:
	UPROPERTY() TObjectPtr<AJfGarment> Cloth;
	void Each(TFunctionRef<void(AJfGarment&)> Do);
};

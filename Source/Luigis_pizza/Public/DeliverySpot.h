// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Pizza.h"
#include "DeliverySpot.generated.h"

class APizzaActor;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnPizzaDelivered, APizzaActor*, pizzaDelivered);

UCLASS()
class LUIGIS_PIZZA_API ADeliverySpot : public AActor
{
	GENERATED_BODY()
	
	
public:
	// Sets default values for this actor's properties
	ADeliverySpot();
	UPROPERTY(BlueprintAssignable, Category = "Delivery")
	FOnPizzaDelivered OnPizzaDelivered;
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category="Identification")
	FName name = TEXT("SIN IDENTIFICAR");
private:
	UPROPERTY(VisibleInstanceOnly, Category = "Delivery")
	bool bIsDeliverySpotActive = true;


protected:
	// Called when the game starts or when spawned
	virtual void BeginPlay() override;

public:
	// Called every frame
	virtual void Tick(float DeltaTime) override;
	UFUNCTION()
	void OnBeginOverlap(AActor* OverlappedActor, AActor* OtherActor);
	UFUNCTION(BlueprintCallable, Category = "DeliverySpot")
	bool IsDeliverySpotActive() const { return bIsDeliverySpotActive; }
	UFUNCTION(BlueprintCallable, Category = "DeliverySpot")
	void SetDeliverySpotActive(bool bIsActive);

};

// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Pizza.h"
#include "PizzaSpawner.generated.h"

class APizzaActor;

UCLASS()
class LUIGIS_PIZZA_API APizzaSpawner : public AActor
{
	GENERATED_BODY()
	
public:	
	// Sets default values for this actor's properties
	APizzaSpawner();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pizza Spawner")
	TSubclassOf<APizzaActor> PizzaActorClass;

	UPROPERTY(EditAnywhere, Category = "Pizza Spawner")
	float SpawnSpacing = 40.f;

protected:
	// Called when the game starts or when spawned
	virtual void BeginPlay() override;

public:	
	// Called every frame
	virtual void Tick(float DeltaTime) override;
	UFUNCTION(BlueprintCallable, Category = "Pizza Spawner")
	void SpawnPizza(UPizza* Pizza, int32 Index = 0);

};

// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Pizza.h"
#include "PizzaActor.generated.h"

class UTextRenderComponent;

UCLASS()
class LUIGIS_PIZZA_API APizzaActor : public AActor
{
	GENERATED_BODY()
	
public:	
	// Sets default values for this actor's properties
	APizzaActor();
	UPROPERTY(VisibleAnywhere, Category="Pizza")
	UPizza* pizza;

	UPROPERTY()
	TObjectPtr<UTextRenderComponent> NameText;

	UFUNCTION(BlueprintCallable, Category = "Pizza")
	void UpdateNameText();


protected:
	// Called when the game starts or when spawned
	virtual void BeginPlay() override;

public:	
	// Called every frame
	virtual void Tick(float DeltaTime) override;
	FName GetPizzaName();

	UFUNCTION()
	void SetPizza(UPizza* NewPizza);


};

// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "Pizza.generated.h"

/**
 * 
 */
UCLASS()
class LUIGIS_PIZZA_API UPizza : public UObject
{
	GENERATED_BODY()
public:
	UPizza();
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pizza")
	FName pizzaName = FName("Pizza");

	FName GetPizzaName();

	void SetPizzaName(const FName& NewPizzaName);
	
};

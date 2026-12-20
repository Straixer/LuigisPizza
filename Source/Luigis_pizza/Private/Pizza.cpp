// Fill out your copyright notice in the Description page of Project Settings.


#include "Pizza.h"
UPizza::UPizza()
{
	pizzaName = "Pizza";
	UE_LOG(LogTemp, Warning, TEXT("Pizza created"));
}
FString UPizza::GetPizzaName()
{
	UE_LOG(LogTemp, Warning, TEXT("Pizza returned: %s"), *pizzaName);
	return pizzaName;
}

void UPizza::SetPizzaName(const FString& NewPizzaName)
{
	pizzaName = NewPizzaName;
}

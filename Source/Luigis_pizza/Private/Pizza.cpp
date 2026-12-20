// Fill out your copyright notice in the Description page of Project Settings.


#include "Pizza.h"
UPizza::UPizza()
{
	pizzaName = FName("Pizza");
	UE_LOG(LogTemp, Warning, TEXT("Pizza created"));
}
FName UPizza::GetPizzaName()
{
	UE_LOG(LogTemp, Warning, TEXT("Pizza returned: %s"), *pizzaName.ToString());
	return pizzaName;
}

void UPizza::SetPizzaName(const FName& NewPizzaName)
{
	pizzaName = NewPizzaName;
}

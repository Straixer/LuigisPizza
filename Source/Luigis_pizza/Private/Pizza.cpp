// Fill out your copyright notice in the Description page of Project Settings.


#include "Pizza.h"
UPizza::UPizza()
{
	pizzaName = "Pizza";
	UE_LOG(LogTemp, Warning, TEXT("Pizza created"));
}
FString UPizza::GetPizzaName()
{
	return pizzaName;
}

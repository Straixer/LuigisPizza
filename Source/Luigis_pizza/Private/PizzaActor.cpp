// Fill out your copyright notice in the Description page of Project Settings.


#include "PizzaActor.h"
//#include "Pizza.h"

// Sets default values
APizzaActor::APizzaActor()
{
 	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = true;
	

}

// Called when the game starts or when spawned
void APizzaActor::BeginPlay()
{
	Super::BeginPlay();
	pizza = NewObject<UPizza>(this);
}

// Called every frame
void APizzaActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	//UE_LOG(LogTemp, Warning, TEXT("PizzaActor Tick"));

}

FString APizzaActor::GetPizzaName()
{
	return pizza ? pizza->GetPizzaName() : FString("No Pizza");
}


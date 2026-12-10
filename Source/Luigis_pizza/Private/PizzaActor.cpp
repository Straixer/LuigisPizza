// Fill out your copyright notice in the Description page of Project Settings.


#include "PizzaActor.h"
//#include "Pizza.h"

// Sets default values
APizzaActor::APizzaActor()
{
 	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = true;
	pizza = NewObject<UPizza>();

}

// Called when the game starts or when spawned
void APizzaActor::BeginPlay()
{
	Super::BeginPlay();
	
}

// Called every frame
void APizzaActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	//UE_LOG(LogTemp, Warning, TEXT("PizzaActor Tick"));

}

FString APizzaActor::GetPizzaName() const
{
	return pizza ? pizza->GetPizzaName() : FString("No Pizza");
}


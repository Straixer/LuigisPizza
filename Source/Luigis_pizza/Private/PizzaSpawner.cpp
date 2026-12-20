// Fill out your copyright notice in the Description page of Project Settings.


#include "PizzaSpawner.h"
#include "Pizza.h"
#include "PizzaActor.h"
#include "OrderManager.h"


// Sets default values
APizzaSpawner::APizzaSpawner()
{
 	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = true;

}

// Called when the game starts or when spawned
void APizzaSpawner::BeginPlay()
{
	Super::BeginPlay();
	UOrderManager* OrderManager = GetWorld()->GetSubsystem<UOrderManager>();
	if (OrderManager) {
		OrderManager->PizzaSpawner = this;
	}
	
}

// Called every frame
void APizzaSpawner::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

}

void APizzaSpawner::SpawnPizza(UPizza* Pizza, int32 Index)
{
	if (!Pizza || !PizzaActorClass)
	{
		UE_LOG(LogTemp, Warning, TEXT("SpawnPizza: missing Pizza or PizzaActorClass"));
		return;
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = this;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	FVector Offset = GetActorRightVector() * (Index * SpawnSpacing);
	APizzaActor* PizzaActor = GetWorld()->SpawnActor<APizzaActor>(PizzaActorClass, GetActorLocation() + Offset, GetActorRotation(), SpawnParams);

	if (PizzaActor && PizzaActor->pizza)
	{
		// BeginPlay ya creó su UPizza, así que le ponemos el nombre del pedido
		PizzaActor->pizza->SetPizzaName(Pizza->GetPizzaName());
		PizzaActor->UpdateNameText();
	}
}


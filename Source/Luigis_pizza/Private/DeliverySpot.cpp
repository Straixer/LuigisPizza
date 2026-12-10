// Fill out your copyright notice in the Description page of Project Settings.


#include "DeliverySpot.h"
#include "PizzaActor.h"

// Sets default values
ADeliverySpot::ADeliverySpot()
{
	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = false;


}

// Called when the game starts or when spawned
void ADeliverySpot::BeginPlay()
{
	Super::BeginPlay();
	this->OnActorBeginOverlap.AddDynamic(this, &ADeliverySpot::OnBeginOverlap);

}

// Called every frame
void ADeliverySpot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	//UE_LOG(LogTemp, Warning, TEXT("NIGGA"));

}

void ADeliverySpot::OnBeginOverlap(AActor* OverlappedActor, AActor* OtherActor)
{
	APizzaActor* Pizza = Cast<APizzaActor>(OtherActor);
	if(Pizza)
	{
		//OnPizzaDelivered.Broadcast(Pizza->GetPizzaName());
		//printf(("Pizza entregada: %s"), *Pizza->GetPizzaName());
		UE_LOG(LogTemp, Warning, TEXT("Es una pizza: %s"), *Pizza->GetPizzaName());
	}
	else
	{
		OnPizzaDelivered.Broadcast("Esto no es una pizza");
		//printf(("No Pizza: %s"), *Pizza->GetPizzaName());
		UE_LOG(LogTemp, Warning, TEXT("No es una pizza"));
	}

	
}

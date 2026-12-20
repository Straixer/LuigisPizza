// Fill out your copyright notice in the Description page of Project Settings.


#include "DeliverySpot.h"
#include "PizzaActor.h"
#include "OrderManager.h"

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
	UOrderManager* OrderManager = GetWorld()->GetSubsystem<UOrderManager>();
	if(OrderManager)
	{
		OrderManager->AddDeliverySpot(this);
	}
	ADeliverySpot::SetDeliverySpotActive(false);

}

// Called every frame
void ADeliverySpot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

}

void ADeliverySpot::OnBeginOverlap(AActor* OverlappedActor, AActor* OtherActor)
{
	APizzaActor* Pizza = Cast<APizzaActor>(OtherActor);
	if(Pizza)
	{
		OnPizzaDelivered.Broadcast(Pizza);
		FName pizzaName = Pizza->GetPizzaName();
		UE_LOG(LogTemp, Warning, TEXT("Es una pizza: %s"), *pizzaName.ToString());
	}
	else
	{
		//OnPizzaDelivered.Broadcast("Esto no es una pizza");
		//printf(("No Pizza: %s"), *Pizza->GetPizzaName());
		UE_LOG(LogTemp, Warning, TEXT("No es una pizza"));
	}

	
}

void ADeliverySpot::SetDeliverySpotActive(bool bIsActive)
{
	bIsDeliverySpotActive = bIsActive;
	SetActorEnableCollision(bIsActive);
	SetActorHiddenInGame(!bIsActive);
}

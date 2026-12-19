// Fill out your copyright notice in the Description page of Project Settings.


#include "OrderManager.h"
#include "../TimeManager.h"

void UOrderManager::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	GetWorld()->GetTimerManager().SetTimer(OrderTimerHandle, this, &UOrderManager::TryGenerateOrder, OrderTimerInterval, true);
}

void UOrderManager::Deinitialize()
{
	GetWorld()->GetTimerManager().ClearTimer(OrderTimerHandle);
	Super::Deinitialize();
}

void UOrderManager::StartManagingOrders()
{
	isManagingOrders = true;
}

void UOrderManager::StopManagingOrders()
{
	isManagingOrders = false;
	DeleteOrders();
}

void UOrderManager::AddDeliverySpot(ADeliverySpot* DeliverySpot)
{
	if (DeliverySpot && !DeliverySpots.Contains(DeliverySpot))
	{
		DeliverySpots.Add(DeliverySpot);
		UE_LOG(LogTemp, Warning, TEXT("Delivery spot added"));
	}
}

UOrder* UOrderManager::GenerateOrder()
{
	UTimeManager* TimeManager = GetWorld()->GetSubsystem<UTimeManager>();
	ADeliverySpot* FreeDeliverySpot = GetRandomFreeDeliverySpot();
	if (TimeManager&&FreeDeliverySpot)
	{
		UOrder* NewOrder = NewObject<UOrder>(this);
		float CurrentTime = TimeManager->Seconds;
		NewOrder->InitializeOrder(FreeDeliverySpot, CurrentTime, TArray<TObjectPtr<UPizza>>());
		FreeDeliverySpot->SetDeliverySpotActive(true);
		UE_LOG(LogTemp, Warning, TEXT("Order generated successfully. Time created: %f"), CurrentTime);
		return NewOrder;
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("Failed to create order: TimeManager or free delivery spot not found"));
		return nullptr;
	}

}

void UOrderManager::TryGenerateOrder()
{
	if(isManagingOrders)
	{
		UE_LOG(LogTemp, Warning, TEXT("Trying to generate order"));
		float RandomValue = FMath::FRand();
		if(Orders.Num()<maxOrders && RandomValue <= OrderSpawnChance)
		{
			UOrder* NewOrder = GenerateOrder();
			if(NewOrder)
			{
					Orders.Add(NewOrder);
			}
		}
	}
}

void UOrderManager::DeleteOrders()
{
	for (UOrder* Order : Orders)
	{
		if(Order)
		{
			Order->DeleteOrder();
		}
	}
	Orders.Empty();
}

void UOrderManager::payOrder(UOrder* Order)
{
}

ADeliverySpot* UOrderManager::GetRandomFreeDeliverySpot() const
{
	TArray<ADeliverySpot*> FreeDeliverySpots;
	for (ADeliverySpot* Spot : DeliverySpots)
	{
		if (Spot && !Spot->IsDeliverySpotActive())
		{
			FreeDeliverySpots.Add(Spot);
		}
	}
	if (FreeDeliverySpots.Num() > 0)
	{
		return FreeDeliverySpots[FMath::RandRange(0, FreeDeliverySpots.Num() - 1)];
	}
	return nullptr;
}

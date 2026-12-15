// Fill out your copyright notice in the Description page of Project Settings.


#include "OrderManager.h"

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

UOrder* UOrderManager::GenerateOrder()
{
	UOrder* NewOrder = NewObject<UOrder>(this);
	return NewOrder;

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

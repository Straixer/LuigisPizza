// Fill out your copyright notice in the Description page of Project Settings.


#include "OrderManager.h"
#include "../TimeManager.h"
#include "UpgradesManagerComponent.h"
#include "InventoryComponent.h"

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

//Only create OrderManager on playing o simulation.
bool UOrderManager::ShouldCreateSubsystem(UObject* Outer) const
{
	UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld();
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
// Generates order with all atributes and random unlocked pizzas
UOrder* UOrderManager::GenerateOrder()
{
	UE_LOG(LogTemp, Warning, TEXT("Generating order..."));
	UTimeManager* TimeManager = GetWorld()->GetSubsystem<UTimeManager>();
	ADeliverySpot* FreeDeliverySpot = GetRandomFreeDeliverySpot();
	if (TimeManager&&FreeDeliverySpot)
	{
		UOrder* NewOrder = NewObject<UOrder>(this);
		float CurrentTime = TimeManager->Seconds;
		TArray<TObjectPtr<UPizza>> OrderPizzas;
		int numberOfPizzas = FMath::RandRange(1, 3); // Randomly choose between 1 and 3 pizzas	
		const UUpgradesManagerComponent* UpgradesManager = GameManager->UpgradesManagerComponent;
		const UInventoryComponent* InventoryComponent = GameManager->InventoryComponent;
		int32 cost = 0;
		for(int i = 0; i < numberOfPizzas; i++)
		{
			TArray<FName> UnlockedPizzas = UpgradesManager->GetUnlockedPizzas();
			if (UnlockedPizzas.IsEmpty())
			{
				UE_LOG(LogTemp, Warning, TEXT("GenerateOrder: no unlocked pizzas"));
				return nullptr;
			}
			UE_LOG(LogTemp, Warning, TEXT("Unlocked pizzas:"));
			for (const FName& PizzaID : UnlockedPizzas)
			{
				UE_LOG(LogTemp, Warning, TEXT("- %s"), *PizzaID.ToString());
			}
			FName RandomPizzaID = UnlockedPizzas[FMath::RandRange(0, UnlockedPizzas.Num() - 1)];
			UPizza* NewPizza = NewObject<UPizza>(this);
			NewPizza->SetPizzaName(RandomPizzaID);

			
			OrderPizzas.Add(NewPizza);
			cost += InventoryComponent->GetItemPrice(RandomPizzaID);
		}
		NewOrder->InitializeOrder(FreeDeliverySpot, CurrentTime, OrderPizzas, cost);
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
					NewOrder->OnOrderCompleted.AddUObject(this, &UOrderManager::HandleOrderCompleted);
					OnOrdersChanged.Broadcast(Orders);
					//SpawnPizzaForOrder(NewOrder);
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
	OnOrdersChanged.Broadcast(Orders);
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

// Handle order completion, calculate payment based on time elapsed, and remove the order from the list
void UOrderManager::HandleOrderCompleted(UOrder* Order, float TimeOrdered, int32 Price)
{
	int32 payment = Order->CalculatePayment();
	float timeElapsed = GetWorld()->GetSubsystem<UTimeManager>()->Seconds - TimeOrdered;
	float multiplier = 0.0f;
	if(timeElapsed < 45.0f)
	{
		multiplier = 2.0f;
	}
	else if(timeElapsed < 75.0f)
	{
		multiplier = 1.5f;
	}
	else if(timeElapsed < 105.0f)
	{
		multiplier = 1.0f;
	}
	else {
		multiplier = 0.5f;
	}
	payment *= multiplier;
	UE_LOG(LogTemp, Warning, TEXT("Order completed. Time elapsed: %f seconds. Payment: %d"), timeElapsed, payment);
	if (GameManager)
	{
		GameManager->AddMoney(payment);
	}

	Order->DeleteOrder();
	Orders.Remove(Order);
	OnOrdersChanged.Broadcast(Orders);
}

void UOrderManager::SpawnPizzaForOrder(UOrder* Order)
{
	int32 Index = 0;
	for (UPizza* Pizza : Order->pizzas)
	{
		if (Pizza) PizzaSpawner->SpawnPizza(Pizza, Index++);
	}
}

void UOrderManager::AcceptOrder(UOrder* Order)
{
	if (Order && !Order->bIsOrderAccepted) {
		if (GameManager->SpendMoney(Order->cost)) {
			SpawnPizzaForOrder(Order);
			Order->bIsOrderAccepted = true;
		}
	}
}

// Fill out your copyright notice in the Description page of Project Settings.

#include "Order.h"
#include "Pizza.h"
#include "PizzaActor.h"

void UOrder::HandlePizzaDelivered(APizzaActor* PizzaActor)
{
	if (!PizzaActor || PizzaActor->IsActorBeingDestroyed()) {
		return;
	}
	for (int32 i = 0; i < pizzas.Num(); ++i)
	{
		if (pizzas[i] && PizzaActor && pizzas[i]->GetPizzaName() == PizzaActor->GetPizzaName())
		{
			pizzas.RemoveAt(i);
			PizzaActor->Destroy();
			if (pizzas.IsEmpty())
			{
				OnOrderCompleted.Broadcast(this, timeOrdered, CalculatePayment());
			}
			return;
		}
	}
}

float UOrder::CalculatePayment() const
{
	float totalPayment = 10.0f;
	for (const UPizza* pizza : pizzas)
	{
		if (pizza)
		{
			totalPayment += 10.0f;
		}
	}
	return totalPayment;
}

void UOrder::DeleteOrder()
{
	pizzas.Empty();
	if(DeliverySpot)
	{
		DeliverySpot->SetDeliverySpotActive(false);
	}
	DeliverySpot = nullptr;
}

void UOrder::InitializeOrder(ADeliverySpot* NewDeliverySpot, float CurrentTime, const TArray<TObjectPtr<UPizza>>& OrderPizzas)
{
	DeliverySpot = NewDeliverySpot;
	timeOrdered = CurrentTime;
	pizzas = OrderPizzas;
	if(DeliverySpot)
	{
		DeliverySpot->OnPizzaDelivered.AddDynamic(this, &UOrder::HandlePizzaDelivered);
	}
	LogOrderDetails();
}

void UOrder::LogOrderDetails() const
{
	UE_LOG(LogTemp, Warning, TEXT("Order Details:"));
	UE_LOG(LogTemp, Warning, TEXT("Time Ordered: %f"), timeOrdered);
	UE_LOG(LogTemp, Warning, TEXT("Base Payment: %f"), basePayment);
	UE_LOG(LogTemp, Warning, TEXT("Pizzas in Order:"));
	for (const UPizza* pizza : pizzas)
	{
		if (pizza)
		{
			// Solución: hacer un cast a UPizza* para llamar a GetPizzaName() no-const
			UE_LOG(LogTemp, Warning, TEXT("- %s"), *const_cast<UPizza*>(pizza)->GetPizzaName().ToString());
		}
	}
}


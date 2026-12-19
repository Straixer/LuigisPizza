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
	// float timeElapsed = GetTime() - timeOrdered;
	// float multiplier = 2f;
	// if (timeElapsed > 30.0f){
	// multiplier = 1.5f;
	// } else if (timeElapsed > 60.0f){
	// multiplier = 1.0f;
	// }else if (timeElapsed > 90.0f){{
	// multiplier = 0.5f;
	// }
	// return basePayment * multiplier;
	float totalPayment = 10.0f;
	/*for (const UPizza* Pizza : pizzas)
	{
		if (Pizza)
		{
			totalPayment += 10.0f;
		}
	}*/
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
}


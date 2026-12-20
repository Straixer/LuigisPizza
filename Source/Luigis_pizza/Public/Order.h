// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "DeliverySpot.h"
#include "Order.generated.h"

/**
 * 
 */
class UPizza;

DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnOrderCompleted, UOrder* /*Order*/, float /*TimeOrdered*/, int32 /*Price*/);
UCLASS(BlueprintType)
class LUIGIS_PIZZA_API UOrder : public UObject
{
	GENERATED_BODY()

private:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Order", meta = (AllowPrivateAccess = "true"))
	ADeliverySpot* DeliverySpot;
	UFUNCTION()
	void HandlePizzaDelivered(APizzaActor* PizzaActor);

public:
	FOnOrderCompleted OnOrderCompleted;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Order")
	TArray<TObjectPtr<UPizza>> pizzas;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Order")
	int32 cost = 100;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Order")
	float timeOrdered = 0.0f;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite, Category="Order")
	bool bIsOrderAccepted=false;


	UFUNCTION(BlueprintCallable, Category = "Order")
	int32 CalculatePayment() const;
	UFUNCTION()
	void DeleteOrder();
	/// <summary>
	///	Initializes the order with the given delivery spot, current time, and order pizzas.
	/// </summary>
	/// <param name="NewDeliverySpot">The delivery spot for the order.</param>
	/// <param name="CurrentTime">The current time.</param>
	/// <param name="OrderPizzas">The list of pizzas in the order.</param>
	void InitializeOrder(ADeliverySpot* NewDeliverySpot, float CurrentTime, const TArray<TObjectPtr<UPizza>>& OrderPizzas, int32 cost);
	void LogOrderDetails() const;

	
};

// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AVehicleBase.generated.h"

UCLASS()
class LUIGIS_PIZZA_API AAVehicleBase : public AActor
{
	GENERATED_BODY()
	
public:	
	// Sets default values for this actor's properties
	AAVehicleBase();


	// Variables de conducción
public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float Throttle = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float Brake = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float SteeringValue = 0.0f;


	// Variables de movimiento

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float CurrentSpeed = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float Acceleration = 200.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float Deceleration = 150.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float MaxForwardSpeed = 400.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float MaxReverseSpeed = 100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float TurnSpeed = 80.0f;

	// Funciones de movimiento

	UFUNCTION(BlueprintCallable)
	void UpdateVehicleMovement(float DeltaTime);

	UFUNCTION(BlueprintCallable)
	void UpdateVehicleRotation(float DeltaTime);

	UFUNCTION(BlueprintCallable)
	void UpdateVehicleTranslation(float DeltaTime);

protected:
	// Called when the game starts or when spawned
	virtual void BeginPlay() override;

public:	
	// Called every frame
	virtual void Tick(float DeltaTime) override;

};

// Fill out your copyright notice in the Description page of Project Settings.


#include "AVehicleBase.h"

// Sets default values
AAVehicleBase::AAVehicleBase()
{
 	// Set this actor to call Tick() every frame.  You can turn this off to improve performance if you don't need it.
	PrimaryActorTick.bCanEverTick = true;

}

// Called when the game starts or when spawned
void AAVehicleBase::BeginPlay()
{
	Super::BeginPlay();
	
}

// Updates the vehicle movement

void AAVehicleBase::UpdateVehicleMovement(float DeltaTime)
{
    if (Throttle > 0.0f || Brake > 0.0f)
    {
        CurrentSpeed += (Throttle - Brake) * Acceleration * DeltaTime;
    }
    else
    {
        CurrentSpeed = FMath::FInterpConstantTo(CurrentSpeed, 0.0f, DeltaTime, Deceleration);
    }

    CurrentSpeed = FMath::Clamp(CurrentSpeed, -MaxReverseSpeed, MaxForwardSpeed);
}


void AAVehicleBase::UpdateVehicleRotation(float DeltaTime)
{
    const float Yaw = SteeringValue * TurnSpeed * DeltaTime;

    AddActorWorldRotation(FRotator(0.0f, Yaw, 0.0f));
}

void AAVehicleBase::UpdateVehicleTranslation(float DeltaTime)
{
    const FVector DeltaLocation = GetActorForwardVector() * CurrentSpeed * DeltaTime;

    AddActorWorldOffset(DeltaLocation, true);
}


// Called every frame
void AAVehicleBase::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

    UpdateVehicleMovement(DeltaTime);
    UpdateVehicleRotation(DeltaTime);
    UpdateVehicleTranslation(DeltaTime);
}


// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "TimeManager.generated.h"

class AGameManager;

UCLASS()
class LUIGIS_PIZZA_API UTimeManager : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UTimeManager();
	virtual void Tick(float DeltaTime) override;

	virtual TStatId GetStatId() const override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Reloj")
	float Seconds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Reloj")
	float SecondsPerDay;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Reloj")
	float NightStartSeconds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Reloj")
	bool IsNight;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Reloj")
	bool IsPaused;

	// Asignar el GameManager de la escena desde el panel Details
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Conexiones")
	AGameManager* GameManager;

	UFUNCTION(BlueprintCallable, Category = "Reloj")
	void StartDay();

	UFUNCTION(BlueprintCallable, Category = "Reloj")
	void EndDay();

	UFUNCTION(BlueprintCallable, Category = "Reloj")
	float GetSeconds() const { return Seconds; }
};
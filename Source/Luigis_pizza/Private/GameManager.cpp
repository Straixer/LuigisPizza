// Fill out your copyright notice in the Description page of Project Settings.


#include "GameManager.h"
#include "../TimeManager.h"
#include "OrderManager.h"

AGameManager::AGameManager()
{
	PrimaryActorTick.bCanEverTick = false;
	Day = 1;
	CurrentState = EGameState::DayShift;
	UpgradesManagerComponent = CreateDefaultSubobject<UUpgradesManagerComponent>(TEXT("UpgradesManagerComponent"));
	InventoryComponent = CreateDefaultSubobject<UInventoryComponent>(TEXT("InventoryComponent"));
}

void AGameManager::BeginPlay()
{
	Super::BeginPlay();
	TimeManager = GetWorld()->GetSubsystem<UTimeManager>();
	if (TimeManager) { TimeManager->GameManager = this; }
	OrderManager = GetWorld()->GetSubsystem<UOrderManager>();
	if (OrderManager) { OrderManager->GameManager = this; }
	StartState(EGameState::DayShift);
}

void AGameManager::ChangeState(EGameState NewState)
{
	if (NewState == CurrentState)
	{
		return;
	}

	EndState(CurrentState);
	CurrentState = NewState;
	StartState(CurrentState);
}

void AGameManager::StartState(EGameState State)
{
	
	switch (State)
	{
	case EGameState::DayShift:
		UE_LOG(LogTemp, Warning, TEXT("Iniciando Turno de Dia. Dia: %d"), Day);
		if (TimeManager != nullptr && (TimeManager->IsNight))
		{
			Day = Day + 1;
			TimeManager->StartDay();
		}
		// TODO: Activar aqu� el OrderManager para que empiecen a entrar pedidos
		if (OrderManager)
		{
			OrderManager->StartManagingOrders();
		}
		break;

	case EGameState::NightShift:
		UE_LOG(LogTemp, Warning, TEXT("Cambio a Turno de Noche"));
		// TODO: Cambiar iluminaci�n a noche y subir dificultad/frecuencia de pedidos
		break;

	case EGameState::EndOfDay:
		UE_LOG(LogTemp, Warning, TEXT("Fin de jornada"));
		// TODO: Cortar nuevos pedidos y mostrar UI de ganancias del d�a
		if (OrderManager)
		{
			OrderManager->StopManagingOrders();
		}
		break;

	case EGameState::Paused: //Redundante tambien, ya que el TimeManager tiene un bool IsPaused, pero lo dejo por si se quiere hacer algo m�s al pausar el juego
		UE_LOG(LogTemp, Warning, TEXT("Juego pausado"));
		if (TimeManager != nullptr)
		{
			TimeManager->IsPaused = true;
		}
		break;
	}
}

void AGameManager::EndState(EGameState State) //Redundante porque el TimeManager tiene un bool IsPaused, pero lo dejo por si se quiere hacer algo m�s al pausar el juego
{
	switch (State)
	{
	case EGameState::Paused:
		if (TimeManager != nullptr)
		{
			TimeManager->IsPaused = false;
		}
		break;

	default:
		break;
	}
}

